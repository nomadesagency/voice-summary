# voice-summary

Hear a short spoken summary at the end of every Claude Code reply.

Long sessions mean long replies, and you aren't always looking at the screen. You might be dictating, on another monitor, or across the room while an agent runs. voice-summary has Claude end each reply with one plain-language line, and reads that line aloud in a voice you pick, so you know what happened and what comes next without reading the whole reply.

## How it works

```
 Claude's reply                                  Stop hook (voice_say.py)                 You
 ──────────────────────────────────────         ─────────────────────────────           ──────────────
 ...the full answer, code, tables...       →     finds the last 🔊 line           →      hear: "I fixed the
 🔊 I fixed the login test and pushed the       applies your pronunciation map           login test and pushed
    branch. Next is the review.                  sends it to ElevenLabs, plays it        the branch. Next is
                                                                                         the review."
```

- **The `🔊` line:** a rule in `CLAUDE.md` asks Claude to end every reply with one line that starts with `🔊`: at most two short sentences in your language, no markdown, links or file paths, numbers written the way they should be heard.
- **`voice_say.py`** (Stop hook): when the turn ends, it reads the session transcript, takes the last `🔊` line Claude wrote since your last message, sends only that line to ElevenLabs text-to-speech and plays the audio. A new summary cuts off one that is still playing. If the key, the network or an audio player is missing, it does nothing and Claude carries on.
- **`voice.json`:** your voice, the model, the speed, and a pronunciation map. When a word is read wrong, you add a row (`"Kubernetes": "koo-ber-net-ees"`) instead of changing code.
- **`voice.`**: a message that is exactly `voice.` turns spoken replies off or on for this machine. While off, Claude still writes the line, so you can still read the summary at a glance.

The API key never enters the project or the chat. It lives in `~/.config/voice-summary/.env` (or the `ELEVENLABS_API_KEY` environment variable), and you type it into your own terminal during setup.

## Install

Claude does the setup. Open Claude Code, then pick one of three ways.

**1. Plugin (recommended):** type this in Claude Code:

```
/plugin install voice-summary --marketplace nomadesagency/voice-summary
```

Start a new session and say **"set up voice-summary"**. On Claude Code older than 2.1.275 it takes two lines:

```
/plugin marketplace add nomadesagency/voice-summary
/plugin install voice-summary@voice-summary
```

The plugin is only needed for setup. The files are copied out of it, so updates or removing the plugin won't touch your voice settings.

**2. Copy and paste:** open [PROMPT.md](PROMPT.md), click the copy icon at the top right, paste it into Claude Code.

**3. One line:** type this in Claude Code:

```
Read and follow the instructions at https://raw.githubusercontent.com/nomadesagency/voice-summary/main/PROMPT.md
```

Read the instructions yourself first. It's a good habit to know what a text from a URL says before you have Claude follow it.

During setup Claude asks whether you want it in every project or only the current one, has you enter your ElevenLabs key in a separate terminal window, lists the voices on your account, and plays a test sentence.

## Codex too

If you also use OpenAI Codex, the same script reads Codex's replies. Codex has no Stop hook; it has one `notify` command in `~/.codex/config.toml` that runs when a turn ends. Setup adds the 🔊 rule to `AGENTS.md` and points `notify` at `voice_say.py --codex`. If another tool already uses `notify`, setup keeps it working with `--chain`:

```toml
notify = ["python3", "/path/to/voice_say.py", "--codex", "--chain", "/path/to/other-tool", "its-argument"]
```

The other tool runs first with the same JSON it always got, then the summary is spoken. The key and the `voice.` switch are shared with Claude Code.

## Day to day

- Every reply ends with something like `🔊 The migration ran on staging with no errors. Next we run it on production.` and you hear it a second or two after the turn ends.
- A word sounds wrong ("JSON" read as letters, a brand name read in the wrong language): tell Claude, it adds a row to `words` in `voice.json`.
- Want quiet: type `voice.` Want it back: type `voice.` again.
- Test a voice or speed by hand: `python3 ~/.claude/voice-summary/voice_say.py --text "Testing one two three"`.

## Pronunciation map

Voices read in the language they guess. A voice speaking Turkish may read an English word with Turkish letters, and an English voice may spell out an abbreviation you'd say as a word. The map rewrites the line before it is sent; the screen keeps the real spelling.

```json
"words": {
  "README": "read me",
  "JSON": "jason",
  "Reels": "rils"
}
```

Whole words only, case-insensitive, longer keys first (so `"Claude Code"` wins over `"Claude"`). The last row is a real example from daily use: a Turkish voice reading an English word, spelled the way a Turkish reader would say it.

## Files

| File | Goes to | What it is |
|---|---|---|
| `voice/voice_say.py` | `~/.claude/voice-summary/` (or `.claude/voice-summary/` in one project) | The Stop hook, the session-start key check, and the `--toggle` / `--status` / `--text` / `--voices` commands |
| `voice/voice.json` | same folder | Voice, model, speed, marker, pronunciation map, spending limits |
| `template/CLAUDE-section.md` | appended to `CLAUDE.md` | The rules Claude follows |
| `template/AGENTS-section.md` | appended to `AGENTS.md` (Codex only) | The same rules for Codex |
| `PROMPT.md` | (not copied) | The setup instructions Claude follows |

Outside the project: `~/.config/voice-summary/` (or the `state_dir` you set in `voice.json`, so several projects can share one key and one switch) holds the key (`.env`, mode 600), the on/off switch (`voice.off`), the spending brake (`voice.brake` once it has tripped, the counter `voice_rate.json` and its lock), the player's PID and an error log (`voice.log`).

## Requirements

- macOS, or Linux with `mpg123`, `ffplay` or `mpv` (native Windows isn't supported yet)
- `python3`, standard library only
- An ElevenLabs account and API key
- Claude Code (terminal, VS Code extension, or the desktop app's Code tab)

## Where it has been tested

| Setup | Status |
|---|---|
| macOS + VS Code, three machines, Turkish with a cloned voice on `eleven_multilingual_v2` | In daily use since November 2026 |
| `voice_say.py` on macOS | Hook mode end to end (ElevenLabs call, audio file handed to the player), tool calls between messages, older `🔊` lines ignored, subagent lines ignored, no `🔊` line, switch off, missing key, key in quotes, placeholder voice id, no audio player, broken hook input, `--voices`, `--toggle`, `--status`: all pass. On 48 real session transcripts it picks the same line as the version in daily use |
| Spending brake on macOS (network blocked) | 10 different lines: 6 calls, then the brake trips; 200 processes at once: at most 6 calls; the same line twice: the second is skipped; a 50-turn Codex `notify` loop: 6 calls, then none; Claude Code and Codex share one counter; limits from `voice.json`, a broken value falls back to the default; `--toggle` clears the brake: all pass |
| Linux players, the one-project setup on other machines | Same code paths, not tested live |

## Good to know

- **Cost:** each spoken line uses ElevenLabs characters, usually 100 to 250 per reply. At 200 a reply, 100 replies use about 20,000 characters: compare that with your plan's monthly allowance, and check your usage on the ElevenLabs dashboard in the first week.
- **Spending brake:** a loop that keeps firing (a hook, or a Codex `notify` that runs again and again) could otherwise read thousands of lines in a few minutes and use up a monthly allowance. The script counts every reading. Past 6 in a minute or 90 in an hour, it turns spoken replies off and makes no more ElevenLabs calls, `--text` included. The next session start prints a note. Find what kept firing, then type `voice.` to turn spoken replies back on; that also clears the brake. The same line isn't read twice within 2 minutes (`--text` is exempt, so you can retest a setting). Change the limits in `voice.json` under `brake`. Projects that share a `state_dir` share the counter, so together they stay under the limit.
- **Free plan:** voices added from the ElevenLabs Voice Library return `402 paid_plan_required` through the API, even when they play on the website. Your own voices, or a paid plan, work.
- **Privacy:** only the `🔊` line is sent to ElevenLabs, never the rest of the reply. Still, don't let Claude put secrets in it; the rule asks for a plain summary, not data.
- **Several machines:** the key and the on/off switch are per machine. Create the key file on each one.
- **Several projects on one machine:** set the same `state_dir` in each project's `voice.json`; one key, one `voice.` switch for all of them.
- **Subagents:** their messages aren't read aloud. Only the main conversation's last `🔊` line is.

## Uninstall

Remove the two `voice_say.py` hooks from `settings.json` (and, if you set up Codex, restore `~/.codex/config.toml` from the `.bak-voice-summary` copy and remove the section from `AGENTS.md`), delete the `voice-summary` folder, remove the "Voice Summary" section from `CLAUDE.md`, and delete `~/.config/voice-summary/`. To remove the plugin as well: `/plugin uninstall voice-summary`.

## Read first

- Provided "as is", without warranty.
- An independent project. Not affiliated with, endorsed or supported by Anthropic or ElevenLabs. "Claude" and "Claude Code" are trademarks of Anthropic, PBC. "ElevenLabs" is a trademark of its owner.

## License

[MIT](LICENSE)

## Contact

Issues are closed. [nomadesagency.com](https://nomadesagency.com)
