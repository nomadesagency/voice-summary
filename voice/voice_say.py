#!/usr/bin/env python3
"""voice-summary: reads the last "🔊" line of Claude's reply aloud with ElevenLabs.

Runs as a Claude Code Stop hook. Claude ends each reply with one line that starts
with 🔊; when the turn ends, this script sends that line to ElevenLabs and plays it.

- API key: the ELEVENLABS_API_KEY environment variable, or
  ~/.config/voice-summary/.env (one line: ELEVENLABS_API_KEY=...). Never put the key
  in the project or in voice.json.
- Settings: voice.json next to this script (voice, model, speed, pronunciation map).
- If the key, the network or an audio player is missing, it exits quietly.
  Errors go to ~/.config/voice-summary/voice.log.

Commands:
  voice_say.py              Stop hook mode (reads the hook's JSON from stdin)
  voice_say.py --check      SessionStart check: prints a note only if no key is found
  voice_say.py --toggle     turn spoken replies on/off on this machine
  voice_say.py --status     print the current state
  voice_say.py --text "Hi"  speak a test sentence (works even when turned off)
  voice_say.py --voices     list the voices on your ElevenLabs account (name, id)
  voice_say.py --codex [--chain CMD ...] JSON
                            Codex `notify` mode: speaks the 🔊 line of Codex's last message;
                            --chain runs a command that already used `notify` (same JSON appended)
"""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

CONFIG = Path(__file__).with_name("voice.json")


def _state_dir():
    # Machine-level state (key, on/off flag, log). Order: VOICE_SUMMARY_STATE env var,
    # "state_dir" in voice.json, default ~/.config/voice-summary. Several projects on one
    # machine can share one state dir, so one key and one on/off switch serve them all.
    d = os.environ.get("VOICE_SUMMARY_STATE", "").strip()
    if not d:
        try:
            d = json.loads(CONFIG.read_text(encoding="utf-8")).get("state_dir", "")
        except Exception:
            d = ""
    return Path(os.path.expanduser(d)) if d else Path.home() / ".config" / "voice-summary"


STATE = _state_dir()
ENV = STATE / ".env"
PIDF = STATE / "play.pid"
OFF = STATE / "voice.off"  # if this file exists, spoken replies are off on this machine
LOG = STATE / "voice.log"
API = "https://api.elevenlabs.io/v1"
DEFAULT_MARK = "🔊"


def log(msg):
    try:
        STATE.mkdir(parents=True, exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(msg + "\n")
    except Exception:
        pass


def api_key():
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if key:
        return key
    try:
        for line in ENV.read_text(encoding="utf-8").splitlines():
            if line.startswith("ELEVENLABS_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'") or None
    except Exception:
        pass
    return None


def load_config():
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def last_voice_line(transcript, mark):
    """The last line starting with the marker, in Claude's text since the last user message."""
    texts = []
    with open(transcript, encoding="utf-8") as f:
        for raw in f:
            try:
                e = json.loads(raw)
            except Exception:
                continue
            if e.get("type") == "user" and not e.get("isSidechain"):
                c = (e.get("message") or {}).get("content")
                # A real user message resets the window; tool results (no text blocks) don't.
                if isinstance(c, str) or (isinstance(c, list) and any(
                        b.get("type") == "text" for b in c if isinstance(b, dict))):
                    texts = []
            elif e.get("type") == "assistant" and not e.get("isSidechain"):
                for b in (e.get("message") or {}).get("content") or []:
                    if isinstance(b, dict) and b.get("type") == "text":
                        texts.append(b["text"])
    found = None
    for t in texts:
        for line in t.splitlines():
            if line.strip().startswith(mark):
                found = line.strip()[len(mark):].strip()
    return found


def clean(text, cfg):
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)  # markdown link -> its text
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"[`*_#>\[\]]", "", text)
    if cfg.get("questions_as_statements"):
        # Some voices read "?" with a rising English question tone. In languages where
        # a question falls at the end (Turkish, for one), a period sounds more natural.
        text = re.sub(r"[?？]+", ".", text)
    return re.sub(r"\s+", " ", text).strip()


def pronounce(text, cfg):
    words = cfg.get("words", {})
    for k in sorted(words, key=len, reverse=True):  # longer keys first
        text = re.sub(r"(?<!\w)" + re.escape(k) + r"(?!\w)", words[k], text, flags=re.I)
    return text


def player_command(path):
    candidates = [
        ["afplay", path],                                   # macOS
        ["mpg123", "-q", path],                             # Linux
        ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", path],
        ["mpv", "--no-video", "--really-quiet", path],
    ]
    for cmd in candidates:
        if shutil.which(cmd[0]):
            return cmd
    return None


def stop_playing():
    try:
        os.kill(int(PIDF.read_text()), signal.SIGTERM)
    except Exception:
        pass


def speak(text):
    key = api_key()
    if not key:
        return
    cfg = load_config()
    voice_id = cfg.get("voice_id", "")
    if not voice_id or voice_id.startswith("PASTE"):
        log("voice.json has no voice_id yet")
        return
    payload = {"text": pronounce(clean(text, cfg), cfg),
               "model_id": cfg.get("model_id", "eleven_multilingual_v2")}
    if cfg.get("voice_settings"):
        payload["voice_settings"] = cfg["voice_settings"]
    url = "{}/text-to-speech/{}?output_format=mp3_44100_64".format(API, voice_id)
    req = urllib.request.Request(url, json.dumps(payload).encode(),
                                 {"xi-api-key": key, "Content-Type": "application/json"})
    out = Path(tempfile.gettempdir()) / "voice_summary.mp3"
    with urllib.request.urlopen(req, timeout=25) as r:
        out.write_bytes(r.read())
    cmd = player_command(str(out))
    if not cmd:
        log("no audio player found (afplay, mpg123, ffplay or mpv)")
        return
    stop_playing()  # cut off the previous summary if it is still playing
    p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
    STATE.mkdir(parents=True, exist_ok=True)
    PIDF.write_text(str(p.pid))


def list_voices():
    key = api_key()
    if not key:
        print("No API key found. See README: Install, step 2.")
        return 1
    req = urllib.request.Request(API + "/voices", headers={"xi-api-key": key})
    with urllib.request.urlopen(req, timeout=25) as r:
        data = json.load(r)
    for v in data.get("voices", []):
        print("{}\t{}\t{}".format(v.get("voice_id"), v.get("category", ""), v.get("name")))
    return 0


def main():
    a = sys.argv[1:]
    if a[:1] == ["--check"]:
        if not api_key():
            print("VOICE SUMMARY: no ElevenLabs API key on this machine "
                  "(ELEVENLABS_API_KEY or {}). Spoken replies are off here.".format(ENV))
        return 0
    if a[:1] == ["--toggle"]:
        if OFF.exists():
            OFF.unlink()
            print("VOICE SUMMARY: ON")
        else:
            STATE.mkdir(parents=True, exist_ok=True)
            OFF.touch()
            stop_playing()
            print("VOICE SUMMARY: OFF")
        return 0
    if a[:1] == ["--status"]:
        print("VOICE SUMMARY: OFF" if OFF.exists() else "VOICE SUMMARY: ON")
        return 0
    if a[:1] == ["--text"]:
        if len(a) < 2:
            print('usage: voice_say.py --text "sentence"')
            return 2
        speak(a[1])
        return 0
    if a[:1] == ["--voices"]:
        return list_voices()
    if a[:1] == ["--codex"]:
        # Codex `notify` mode: Codex appends one JSON argument after the turn ends
        # ({"type": "agent-turn-complete", "last-assistant-message": "...", ...}).
        # Codex has a single `notify` command. If another tool already uses it, put that
        # command after --chain; it runs first, with the same JSON appended, then we speak:
        #   notify = ["python3", "/path/voice_say.py", "--codex", "--chain", "/path/other-tool", "its-arg"]
        payload = a[-1] if len(a) > 1 else "{}"
        if "--chain" in a:
            chain = a[a.index("--chain") + 1:-1]
            if chain:
                try:
                    subprocess.Popen(chain + [payload], stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL, start_new_session=True)
                except Exception as e:
                    log("chain error: {}: {}".format(type(e).__name__, e))
        if OFF.exists() or not api_key():
            return 0
        try:
            data = json.loads(payload)
            if data.get("type") != "agent-turn-complete":
                return 0
            mark = load_config().get("marker", DEFAULT_MARK)
            found = None
            for line in (data.get("last-assistant-message") or "").splitlines():
                if line.strip().startswith(mark):
                    found = line.strip()[len(mark):].strip()
            if found:
                speak(found)
        except Exception as e:
            log("codex error: {}: {}".format(type(e).__name__, e))
        return 0
    # Stop hook mode
    if OFF.exists() or not api_key():
        return 0
    try:
        data = json.load(sys.stdin)
        if data.get("stop_hook_active"):
            return 0
        line = last_voice_line(data["transcript_path"], load_config().get("marker", DEFAULT_MARK))
        if line:
            speak(line)
    except Exception as e:
        log("error: {}: {}".format(type(e).__name__, e))
    return 0


if __name__ == "__main__":
    sys.exit(main())
