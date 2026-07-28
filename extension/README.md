# Walkmark Highlighter

Companion extension for the `code-revision` Claude skill. While a walkthrough
is running, `walkmark.py` writes the current state to `~/.walkmark/state.json`;
this extension watches that file and paints it directly in the editor:

- **soft blue** — the block under discussion
- **stronger blue with the comment beside the line** — the line being talked
  about right now; the note appears as italic text at the end of the line, with
  the full text on hover
- **amber** — a finding waiting for your ruling
- **green** — a line that calls one of your own functions, labelled with where
  it's defined and whether it's been walked

Highlights and their notes move as the session advances and disappear when the
walkthrough markers are stripped. No commands, no settings, no telemetry.
