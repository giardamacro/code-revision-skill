# code-revision

A Claude Code skill for going through research code the way a careful colleague
would: one block at a time, testing as you go, inside the file rather than in a
chat window.

It is built for the situation where a script runs fine and produces a number
you don't quite trust — and where the number is usually decided three functions
below the script you're looking at.

## What a session looks like

You say *"walk me through estimate_panel.py"*. Then:

- It opens with what it already knows about this file — when it was last walked,
  what was confirmed, what was left open — and whether the code has changed since.
- It inventories every function **you** wrote that the script reaches, including
  helpers your helpers call, and separates them from library calls it will test
  but never walk into.
- It splits the work into blocks and takes them one at a time. For each: the
  block, an isolated test actually run in your terminal, what the output means,
  and a question. One step per message; nothing advances without you.
- The reasoning is written **on the line it is about** — a comment above it and,
  with the companion extension, the line lit up with the note beside the code.
- When a block hands off to one of your functions, it goes in and walks that
  function too, then comes back with a verdict. A block is not signed off while
  a function it calls is unexamined.
- At the end the markers are stripped and your files are verified byte-identical
  apart from the fixes you approved together, and the reasoning is exported to
  a markdown file you can commit.

## Install

**As a plugin (recommended — updates with one command later):**

```
/plugin marketplace add mariogiarda/code-revision-skill
/plugin install code-revision@giarda-skills
```

(or from a terminal: `claude plugin marketplace add mariogiarda/code-revision-skill`
then `claude plugin install code-revision@giarda-skills`)

**As a plain skill:**

```bash
git clone https://github.com/mariogiarda/code-revision-skill.git
cd code-revision-skill && bash install.sh
```

`install.sh` copies the skill to `~/.claude/skills/`, installs the VS Code
companion extension, and checks that python3, the `code` CLI and git are set up,
printing the fix for anything missing.

**For a team, per project:** copy `skills/code-revision/` into your repo as
`.claude/skills/code-revision/` and commit it. Everyone who clones the repo gets
the skill automatically.

After any install: start a **new** Claude Code session — skills load at session
start.

## The VS Code extension (optional but recommended)

`extension/` builds `walkmark-highlighter`, which paints the walkthrough in the
editor: soft blue on the block under discussion, brighter blue on the line being
commented on with the note in italics beside it, amber for findings, green for
lines that call your own functions. Without it everything still works — the
notes are ordinary comments — you just don't get the colour.

```bash
code --install-extension skills/code-revision/assets/walkmark-highlighter-0.2.0.vsix
```

Then reload the window (Cmd+Shift+P → "Developer: Reload Window").

## Requirements

- Claude Code
- python3 — the bundled scripts use the standard library only, nothing to install
- git (optional) — lets the skill tell you later which confirmed blocks have
  since changed
- VS Code with the `code` command on PATH (optional) — lets it jump your cursor
  to the line under discussion

## What it leaves behind

Nothing you didn't approve. The `#~` markers are ephemeral comments, stripped at
the end and verified against a pristine backup. The session record lives in
`~/.walkmark/ledger.json` on your own machine; the exported `notes.md` is the
artefact meant to travel with the code.

## Languages

Python gets the most support — the function inventory is AST-based. The
walkthrough itself is language-agnostic and works with R, Julia, Stata, MATLAB,
SQL, JS/TS and shell; for those, functions are classified by reading imports
rather than parsing.

## License

MIT.
