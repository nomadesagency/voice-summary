---
name: setup
description: Sets up voice-summary. Claude ends every reply with a one-line spoken summary (🔊) and a Stop hook reads it aloud with ElevenLabs text-to-speech. Installs the hook script, a voice and pronunciation config, the CLAUDE.md rules and an on/off switch. Use when the user says "set up voice-summary", "install voice-summary", or asks to hear Claude's replies read aloud.
---

# voice-summary setup

The setup steps are in `PROMPT.md` at the plugin root. Plugin root: `${CLAUDE_PLUGIN_ROOT}`. If that expression has not been replaced with a real path, the plugin root is two folders above this skill's folder (`skills/setup/` → root).

1. Read `PROMPT.md` at the plugin root.
2. Follow its steps in order, completely. Where it says "stop", stop and ask the user.
3. In Step 3, don't download anything: copy the three files from the plugin root (`voice/voice_say.py`, `voice/voice.json`, `template/CLAUDE-section.md`) to the places Step 3 names. Then continue with the rest of Step 3 (reading the files). In Step 7b (Codex), copy `template/AGENTS-section.md` from the plugin root the same way.

The files are copied out of the plugin so that `voice.json` (the user's voice and pronunciation map) survives plugin updates, and so the hooks keep working if the plugin is removed.
