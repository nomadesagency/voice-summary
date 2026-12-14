# 🔊 voice-summary: hear a short spoken summary at the end of every Claude reply

This is a setup instruction. Claude, follow the steps below in order. Where a step says "stop", stop and ask me. Don't guess.

## What is being set up?
I want to hear your replies, not only read them. After setup:
- **You end every reply with one line** that starts with `🔊`: a one or two sentence spoken summary of what you did and what comes next.
- **A Stop hook** (`voice_say.py`) takes that line when the turn ends, sends it to ElevenLabs text-to-speech and plays it. Only that line leaves my machine, not the rest of the reply.
- **`voice.json`** holds the voice, the model, the speed and a pronunciation map (written form → how it should sound).
- **A message that is exactly `voice.`** turns spoken replies on or off on this machine.
- **The API key stays on this machine**, in `~/.config/voice-summary/.env` or the `ELEVENLABS_API_KEY` environment variable. Never in the project, never in this chat.

## Step 1 · Check the environment
- **Claude Code (terminal, VS Code extension, the desktop app's Code tab):** continue.
- **The desktop app's Chat tab:** it can't run commands or hooks. Stop and tell me: "This setup doesn't work in the Chat tab. Give the prompt again in the Code tab or in VS Code."
- **Windows (outside WSL):** stop and tell me "Windows isn't supported yet." macOS and Linux are supported.
- Run `python3 --version`. If it's missing or the macOS Command Line Tools installer pops up, stop and suggest `xcode-select --install`. Don't install without approval.
- Audio player: on macOS `afplay` is built in. On Linux, check for one of `mpg123`, `ffplay`, `mpv` (`command -v mpg123 ffplay mpv`). If none is there, tell me which package to install and wait. Don't install without approval.

## Step 2 · Every project, or only this one?
Ask me: **"Should spoken summaries work in every project, or only in this one?"**
- **Every project (recommended):** folder `~/.claude/voice-summary/`, rules in `~/.claude/CLAUDE.md`, hooks in `~/.claude/settings.json`.
- **Only this project:** folder `.claude/voice-summary/` in the project, rules in the project's `CLAUDE.md`, hooks in the project's `.claude/settings.json`.

Below, `[DIR]`, `[CLAUDE.md]` and `[settings.json]` mean the places from my answer. If `[DIR]` already exists, stop and show me what's in it. Don't overwrite it.

## Step 3 · Download the files and read them
```bash
mkdir -p "[DIR]"
base="https://raw.githubusercontent.com/nomadesagency/voice-summary/main"
curl -fsSL "$base/voice/voice_say.py" -o "[DIR]/voice_say.py"
curl -fsSL "$base/voice/voice.json" -o "[DIR]/voice.json"
curl -fsSL "$base/template/CLAUDE-section.md" -o "[DIR]/CLAUDE-section.md"
```
If you opened these instructions through the `voice-summary` plugin, don't download: copy the same three files from the plugin root (`voice/voice_say.py`, `voice/voice.json`, `template/CLAUDE-section.md`) to the same places.

Read all three and tell me in one sentence what each does. If you see anything unexpected (deleting files, network requests to anywhere but `api.elevenlabs.io`, writing outside `[DIR]`, `~/.config/voice-summary/` (or the `state_dir` set in `voice.json`) and the temp folder), stop.

If I already use voice-summary in another project on this machine, ask me whether to share its key and on/off switch: then set `state_dir` in `voice.json` to that folder and skip Step 4.

## Step 4 · The API key (I enter it, you don't see it)
Don't ask me to paste the key into this chat. Tell me:
1. Get a key at elevenlabs.io → Developers → API Keys. It needs Text to Speech, and read access to Voices for the voice list.
2. Open a separate terminal window (not this chat) and run:
```bash
mkdir -p ~/.config/voice-summary && chmod 700 ~/.config/voice-summary
printf 'ElevenLabs API key: '; read -rs k; echo; printf 'ELEVENLABS_API_KEY=%s\n' "$k" > ~/.config/voice-summary/.env; unset k; chmod 600 ~/.config/voice-summary/.env
```
3. Say "done".

Then run `python3 "[DIR]/voice_say.py" --check`. It prints nothing when the key is found. If it prints a note, the file is missing or empty: tell me and wait. Never print the key or the contents of `.env`.

## Step 5 · Pick the voice
Run `python3 "[DIR]/voice_say.py" --voices` and show me the list (name and category). Ask me which voice I want, or whether I'd rather pick or design one on elevenlabs.io first and come back.

Write the chosen `voice_id` into `[DIR]/voice.json`. Leave `model_id` as `eleven_multilingual_v2` unless I ask for another model.

Ask me which language I talk to you in. If it's a language where a question doesn't rise at the end (Turkish, for example), tell me that some voices read "?" with an English question tone, and that `"questions_as_statements": true` makes them read it as a statement. Set it only if I say so.

Replace the example rows in `words` with an empty map `{}`, unless I want to keep them.

## Step 6 · Add the rules to CLAUDE.md
In `[DIR]/CLAUDE-section.md`, replace `{{SCRIPT}}` with the full path of `[DIR]/voice_say.py` and `{{CONFIG}}` with the full path of `[DIR]/voice.json`. For the every-project setup, write them with `~` (`~/.claude/voice-summary/voice_say.py`).

Append it to `[CLAUDE.md]` (create the file if there is none; if it already has a "Voice Summary" section, stop and show it to me). Then delete `[DIR]/CLAUDE-section.md`.

If `[CLAUDE.md]` already has a rule about what the last line of a reply must be, tell me. The `🔊` line has to be the very last line, so the two rules need to agree.

## Step 7 · Add the hooks
Add two hooks to `[settings.json]`. Use `"$HOME/.claude/voice-summary/voice_say.py"` as the path for the every-project setup, `"$CLAUDE_PROJECT_DIR/.claude/voice-summary/voice_say.py"` for the one-project setup:

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"[PATH]\" 2>/dev/null || true",
            "timeout": 30
          }
        ]
      }
    ],
    "SessionStart": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"[PATH]\" --check 2>&1 || true",
            "timeout": 5
          }
        ]
      }
    ]
  }
}
```
If the file exists, don't touch the existing settings or hooks; add these two to the `Stop` and `SessionStart` lists. Then check it's valid JSON (`python3 -m json.tool "[settings.json]"`).

## Step 7b · Codex too? (skip if I don't use Codex)
Ask me: **"Do you also use OpenAI Codex (CLI, app or IDE extension) on this machine?"** If not, skip to Step 8.

Codex has no Stop hook. It has one `notify` command in `~/.codex/config.toml` that runs when a turn ends, with a JSON argument that carries the last message. `voice_say.py --codex` reads the `🔊` line from it.

1. Copy `template/AGENTS-section.md` (download it like Step 3, or copy it from the plugin root) and replace `{{SCRIPT}}` with the full path of `[DIR]/voice_say.py`. Append it to `~/.codex/AGENTS.md` (every project) or the project's `AGENTS.md` (this project only), matching my Step 2 answer. If a "Voice Summary (Codex)" section is already there, stop and show it to me.
2. Show me the current `notify` line of `~/.codex/config.toml` (if any). Back the file up first: `cp ~/.codex/config.toml ~/.codex/config.toml.bak-voice-summary`.
   - **No `notify` line:** add `notify = ["python3", "[DIR]/voice_say.py", "--codex"]` as a top-level key (above the first `[section]`).
   - **A `notify` line already exists** (another tool uses it): don't replace it. Keep it running through the chain: `notify = ["python3", "[DIR]/voice_say.py", "--codex", "--chain", <the existing command and its arguments, as they were>]`. Show me the new line and wait for my yes before writing it.
3. Tell me to restart Codex. A Codex reply that ends with a `🔊` line will then be read aloud.

`~/.codex/` is per machine: on another computer, repeat this step there.

## Step 8 · Test it
Run `python3 "[DIR]/voice_say.py" --text "This is a test of the spoken summary."` (in my language) and ask me: **"Did you hear it? Is the speed right?"**
- Nothing heard: read `~/.config/voice-summary/voice.log`. A `402` with `paid_plan_required` means this voice can't be used through the API on my ElevenLabs plan (see Notes). A `401` means the key is wrong or lacks Text to Speech access. Tell me what you found.
- Too fast or slow: change `voice_settings.speed` in `voice.json` (ElevenLabs accepts 0.7 to 1.2) and test again.

## Step 9 · Tell me
> ✅ voice-summary is set up. Scope: [every project / this project] · Voice: [name] · Rules: [CLAUDE.md] → Voice Summary · Hooks: [settings.json] (Stop + SessionStart).
> Start a new session so the hooks load. From then on every reply ends with a 🔊 line and you'll hear it. Type `voice.` to turn it off or on.

End this reply with a `🔊` line yourself.

## Notes (show me)
- Every spoken line uses ElevenLabs characters from my plan: usually 100 to 250 per reply. Turn it off with `voice.` when I don't need it.
- On the free plan, voices added from the ElevenLabs Voice Library return `402 paid_plan_required` through the API, even if they work on the website. My own voices or a paid plan fix it.
- The switch and the key are per machine. On another computer: create the key file again (Step 4) and, for the every-project setup, copy `~/.claude/voice-summary/` and the hooks too.
- If a word keeps being read wrong, tell Claude. It adds a row to `words` in `voice.json`.
