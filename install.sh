#!/bin/bash
# Installs the code-revision skill for Claude Code, plus its VS Code companion
# extension. Safe to re-run: it overwrites the skill and upgrades the extension.

set -u
SKILL_ZIP="${1:-$HOME/Downloads/code-revision-new.skill}"
SKILLS_DIR="$HOME/.claude/skills"
SKILL_DIR="$SKILLS_DIR/code-revision"
ok=0; warn=0

say()  { printf '%s\n' "$*"; }
good() { printf '  ✅ %s\n' "$*"; ok=$((ok+1)); }
bad()  { printf '  ⚠️  %s\n' "$*"; warn=$((warn+1)); }

say ""
say "Installing code-revision"
say "────────────────────────"

# 1. the skill itself ────────────────────────────────────────────────
if [ ! -f "$SKILL_ZIP" ]; then
  bad "can't find the skill file at: $SKILL_ZIP"
  say ""
  say "Download it from the chat, then run this script again — or pass the path:"
  say "    bash $0 ~/Downloads/whatever-it-was-called.skill"
  exit 1
fi

mkdir -p "$SKILLS_DIR"
if unzip -o -q "$SKILL_ZIP" -d "$SKILLS_DIR"; then
  good "skill unpacked to $SKILL_DIR"
else
  bad "unzip failed — is $SKILL_ZIP a complete download?"
  exit 1
fi

for f in SKILL.md scripts/walkmark.py scripts/calltree.py scripts/render_panel.py; do
  [ -f "$SKILL_DIR/$f" ] || bad "missing after install: $f"
done
[ -f "$SKILL_DIR/scripts/walkmark.py" ] && good "scripts present (walkmark, calltree, render_panel)"

# 2. python ──────────────────────────────────────────────────────────
if command -v python3 >/dev/null 2>&1; then
  if python3 "$SKILL_DIR/scripts/walkmark.py" --help >/dev/null 2>&1; then
    good "python3 runs the scripts ($(python3 --version 2>&1))"
  else
    bad "python3 found but the scripts wouldn't run — try: python3 $SKILL_DIR/scripts/walkmark.py --help"
  fi
else
  bad "python3 not found — the skill needs it (stdlib only, no packages)"
fi

# 3. the `code` CLI ──────────────────────────────────────────────────
if command -v code >/dev/null 2>&1; then
  good "VS Code 'code' command available — the editor will jump to the line under discussion"

  # 4. the highlighter extension ─────────────────────────────────────
  VSIX=$(ls -1 "$SKILL_DIR"/assets/walkmark-highlighter-*.vsix 2>/dev/null | tail -1)
  if [ -n "${VSIX:-}" ]; then
    if code --install-extension "$VSIX" --force >/dev/null 2>&1; then
      good "highlighter extension installed ($(basename "$VSIX"))"
      say "     → reload VS Code once: Cmd+Shift+P → \"Developer: Reload Window\""
    else
      bad "extension install failed — try manually: code --install-extension $VSIX"
    fi
  else
    bad "no .vsix found in $SKILL_DIR/assets (skill will still work, without colour)"
  fi
else
  bad "the 'code' command isn't on your PATH"
  say "     → in VS Code: Cmd+Shift+P → \"Shell Command: Install 'code' command in PATH\""
  say "       then open a NEW terminal and re-run this script to add the colour highlighting."
fi

# 5. git ─────────────────────────────────────────────────────────────
if command -v git >/dev/null 2>&1; then
  good "git available — past verdicts can be checked against later commits"
else
  bad "git not found — the walkthrough works, but it can't tell you later which confirmed blocks changed"
fi

say ""
say "────────────────────────"
if [ "$warn" -eq 0 ]; then
  say "All set ($ok checks passed)."
else
  say "Installed, with $warn thing(s) worth a look above ($ok checks passed)."
fi
say ""
say "Next: quit your current Claude Code session and start a new one —"
say "skills load at session start — then say:"
say ""
say "    walk me through <your-script>.py"
say ""
