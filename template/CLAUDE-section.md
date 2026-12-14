## Voice Summary

I listen to your replies as well as read them. A Stop hook (`{{SCRIPT}}`) reads one line of each reply aloud with ElevenLabs.

- **The line (never skip):** end every reply with one line that starts with `🔊`, after everything else, as the very last line: `🔊 [a spoken summary of the reply]`.
  - At most two short sentences, in the language we're speaking, in plain spoken words. Say what was done and what comes next.
  - No markdown, links, file paths, code or emoji inside it. Write numbers and symbols the way they should be heard.
  - A reply that is a single line doesn't need it.
- **Pronunciation:** if a word is read wrong, add a row to `words` in `{{CONFIG}}` (written form → how it should sound). Don't change the script for it.
- **On/off:** when my message is exactly `voice.` (lowercase, with the period, nothing else), run `python3 "{{SCRIPT}}" --toggle` and report the state it prints in one line. Only that exact message. The switch is per machine. While it's off, keep writing the `🔊` line; the hook just doesn't read it.
