## Voice Summary (Codex)

I listen to your replies as well as read them. Codex's `notify` hook runs `{{SCRIPT}} --codex` when a turn ends and reads one line of your last message aloud with ElevenLabs.

- **The line (never skip):** end every final message with one line that starts with `🔊`, as the very last line: `🔊 [a spoken summary of the reply]`.
  - At most two short sentences, in the language we're speaking, in plain spoken words. Say what was done and what comes next.
  - No markdown, links, file paths, code or emoji inside it. Write numbers and symbols the way they should be heard.
  - A reply that is a single line doesn't need it.
- **On/off:** when my message is exactly `voice.`, run `python3 "{{SCRIPT}}" --toggle` and report the state it prints in one line. The switch is per machine and shared with Claude Code.
