#!/usr/bin/env python3
"""walkmark.py — draw, move, and remove walkthrough markers; walk a revision tree.

Markers are WHOLE comment lines tagged with `<comment-leader>~` (e.g. `#~`,
`//~`, `--~`). Idempotent: every run strips existing marker lines, then
re-inserts fresh ones from the spec. It never edits a non-marker line, so
stripping always restores the pre-walkthrough file(s) byte-for-byte.

FLAT spec (single file), unchanged from earlier versions:
{
  "file": "ar1.py", "exercise": "...", "comment": "#",
  "blocks": [{"n":1,"name":"load","start":5,"end":7,"status":"confirmed"}, ...],
  "focus": [{"line":10,"note":"..."}], "findings": [{"line":12,"note":"..."}]
}

TREE spec (branch into the functions the script calls):
{
  "exercise": "...", "comment": "#",
  "path": ["main", "run_ols"],              <- where the walkthrough is now
  "toolboxes": [{"name":"pandas.read_csv","status":"trusted"}],
  "journal": [                              <- session trail, shown in the map
    {"node":"main","block":2,"name":"prepare","verdict":"revised",
     "note":"treat/x were left in levels; now demeaned with y"}
  ],
  "tree": {
    "id": "main", "name": "main_study.py", "file": "main_study.py",
    "status": "current", "blocks": [...], "focus": [...], "findings": [...],
    "calls": [                              <- from calltree.py's inventory:
      {"line": 9, "name": "prepare_panel",  //  annotated at the call site AND
       "target": "proj_utils.py:9",         //  listed in the map, so the user
       "status": "pending"}                 //  always sees what runs and what
    ],                                      //  has been revised
    "reasoning": [                          <- the thinking, drawn at the block
      {"block": 3, "kind": "why",  "text": "everything rests on this call"},
      {"block": 3, "kind": "test", "text": "ran it on the 18-row panel vs pinv"},
      {"block": 3, "kind": "saw",  "text": "beta [-0.4, 0.3, 0.1], agrees 1e-8"},
      {"block": 3, "kind": "read", "text": "estimator is sound; suspect inputs"},
      {"block": 3, "kind": "ask",  "text": "should treat be demeaned too?"}
    ],                        kinds: why · test · saw · read · ask · fix · conclude

    "children": [
      {"id": "run_ols", "name": "run_ols()", "file": "proj_utils.py",
       "kind": "project", "called_from": {"line": 12},
       "status": "current", "blocks": [...], "focus": [...], "findings": [...],
       "children": []}
    ]
  }
}

The ACTIVE node (tail of "path") gets full markers + the tree map in ITS file;
each ancestor file gets a `▸ branched into ...` stub at the call line; every
other file in the tree is stripped clean. Line numbers always refer to the
original, marker-free file they belong to.

Usage:
  python walkmark.py --spec spec.json              # tree spec: (re)draw all files
  python walkmark.py FILE --spec spec.json         # flat spec: (re)draw FILE
  python walkmark.py FILE --strip [--check ORIG]   # strip one file
  python walkmark.py --strip --spec spec.json [--check-dir DIR]
                                                   # strip every file in the tree;
                                                   #   verify each against DIR/<name>.orig
Each --spec redraw also jumps the user's editor to the focus line
(`code -g FILE:LINE`, marker-shift corrected; --no-goto / --editor to adjust)
and publishes highlight ranges to ~/.walkmark/state.json for the companion
VS Code extension. Statuses: pending | current | confirmed | finding | revised.
"""
import argparse
import json
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

GLYPH = {"confirmed": "✓", "current": "●", "pending": "·", "finding": "⚠",
         "revised": "±", "skipped": "–", "trusted": "✓"}
TRAIL_KINDS = ("why", "test", "saw", "read", "ask", "fix", "conclude")
CALL_STATE = {"pending": "not walked yet — branch in to revise it",
              "current": "you are inside it now",
              "confirmed": "checked together",
              "revised": "revised together",
              "finding": "open finding inside",
              "skipped": "skipped by choice"}
WIDTH = 68


def load(path):
    raw = Path(path).read_bytes()
    n_crlf = raw.count(b"\r\n")
    eol = "\r\n" if n_crlf and n_crlf == raw.count(b"\n") else "\n"
    text = raw.decode("utf-8")
    return text.splitlines(), eol, text.endswith("\n")


def save(path, lines, eol, ends_nl):
    Path(path).write_bytes((eol.join(lines) + (eol if ends_nl else "")).encode("utf-8"))


def strip_lines(lines, t):
    return [l for l in lines if not l.lstrip().startswith(t)]


def backup_name(file):
    """Flattened backup filename, so pkg_a/util.py and pkg_b/util.py never collide."""
    p = Path(file)
    try:
        rel = p.resolve().relative_to(Path.cwd())
    except ValueError:
        rel = Path(p.name)
    return str(rel).replace("/", "__").replace("\\", "__") + ".orig"


def find_backup(file, dirname):
    """Prefer the flattened name; accept a plain <basename>.orig only if unique."""
    d = Path(dirname)
    flat = d / backup_name(file)
    if flat.exists():
        return flat, None
    plain = d / (Path(file).name + ".orig")
    if plain.exists():
        others = [q for q in d.glob("*.orig")
                  if q.name.endswith(Path(file).name + ".orig") and q != plain]
        if others:
            return None, "ambiguous backup name (same filename in two directories)"
        return plain, None
    return None, f"no backup at {flat}"


def banner(t, body, fill="─"):
    s = f"{t} {body} "
    return s + fill * max(WIDTH - len(s), 2)


def note_lines(t, prefix, note, indent=2):
    first = f"{t} {prefix} {note}"
    if len(first) <= 78:
        return [first]
    body = textwrap.wrap(note, width=WIDTH)
    pad = " " * indent
    return [f"{t} {prefix} {body[0]}"] + [f"{t} {pad}{c}" for c in body[1:]]


def unsafe_lines(path, lines):
    """Original line numbers a marker must NOT be inserted above.

    Inserting a comment line before line N puts it between N-1 and N. That is
    corrupting when both sit inside the same multi-line string (the comment
    becomes part of the string — silent, no SyntaxError) and a syntax error
    between a decorator and its def. Python only; other languages fall back to
    the post-draw parse check.
    """
    if not str(path).endswith(".py"):
        return set()
    import ast as _ast
    try:
        tree = _ast.parse("\n".join(lines))
    except SyntaxError:
        return set()
    bad = set()
    for n in _ast.walk(tree):
        if isinstance(n, _ast.Constant) and isinstance(n.value, str) and n.end_lineno:
            bad.update(range(n.lineno + 1, n.end_lineno + 1))
        for d in getattr(n, "decorator_list", []) or []:
            bad.update(range(d.lineno, (n.lineno or d.lineno) + 1))
    return bad


def trail_lines(t, kind, text):
    """One reasoning step, gutter-aligned and wrapped.

    #~ │ why     the whole result rests on this call; if the design
    #~ │         matrix is wrong, every number downstream is wrong
    """
    head, cont = f"{t} │ {kind:<7} ", f"{t} │         "
    wrapped = textwrap.wrap(text, width=max(WIDTH - 4, 20)) or [""]
    return [head + wrapped[0]] + [cont + w for w in wrapped[1:]]


LEDGER = Path.home() / ".walkmark" / "ledger.json"


def git(args, cwd):
    try:
        r = subprocess.run(["git", "-C", str(cwd)] + args, capture_output=True,
                           text=True, timeout=10)
        return r.stdout.strip() if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def git_info(path):
    """Commit, branch and dirty-state for the file's repo, if it is in one."""
    d = Path(path).resolve().parent
    commit = git(["rev-parse", "HEAD"], d)
    if not commit:
        return {}
    return {"commit": commit,
            "short": commit[:9],
            "branch": git(["rev-parse", "--abbrev-ref", "HEAD"], d) or "",
            "dirty": bool(git(["status", "--porcelain", "--", str(path)], d)),
            "repo": git(["rev-parse", "--show-toplevel"], d) or ""}


def git_ready(target=None):
    """Report whether git is in a state where the walkthrough can lean on it."""
    p = Path(target).resolve() if target else Path.cwd()
    d = p.parent if p.is_file() else p
    if not shutil.which("git"):
        print("git is not installed — the walkthrough works fine without it, but the\n"
              "history can only say *that* a file changed later, never which lines.")
        return
    root = git(["rev-parse", "--show-toplevel"], d)
    if not root:
        print(f"not a git repository: {d}\n"
              "  The walkthrough works without it. What you lose is the ability, weeks\n"
              "  from now, to be told which confirmed blocks have since been edited —\n"
              "  the history falls back to 'this file changed somewhere'.\n"
              "  → to enable that:  git init && git add -A && git commit -m 'before revision'")
        return
    head = git(["rev-parse", "--short", "HEAD"], d)
    if not head:
        print(f"repo {root} has no commits yet\n"
              "  → make one first:  git add -A && git commit -m 'before revision'\n"
              "    Sessions are anchored to a commit; without one there is nothing to\n"
              "    compare against later.")
        return
    subject = git(["log", "-1", "--pretty=%s"], d) or ""
    branch = git(["rev-parse", "--abbrev-ref", "HEAD"], d) or "?"
    dirty = git(["status", "--porcelain"], d) or ""
    NOISE = ("__pycache__", ".DS_Store", ".ipynb_checkpoints", ".pytest_cache", "notes.md")
    files = [l[2:].strip().split(" -> ")[-1] for l in dirty.splitlines() if l.strip()]
    files = [f for f in files if not any(n in f for n in NOISE)]
    print(f"repo {root}\n  branch {branch} · HEAD {head} \"{subject}\"")
    if not files:
        print("  working tree clean — good starting point: every change from here is\n"
              "  ours, and the session anchors cleanly to this commit.")
    else:
        shown = ", ".join(files[:5]) + (" …" if len(files) > 5 else "")
        print(f"  {len(files)} file(s) with uncommitted changes: {shown}\n"
              "  → committing or stashing these keeps a walkthrough's fixes in their own\n"
              "    clean diff, separate from work already in progress:\n"
              "      git add -A && git commit -m 'wip before code revision'\n"
              "    or keep the session off the main line:\n"
              f"      git switch -c revision/$(date +%F)\n"
              "    (build artefacts and notes.md are already filtered out of this list)")


def digest(path):
    import hashlib
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]
    except OSError:
        return None


def changed_ranges(path, since):
    """Line ranges in the current file that differ from commit `since`."""
    p = Path(path).resolve()
    out = git(["diff", "--unified=0", since, "--", str(p)], p.parent)
    if not out:
        return []
    import re as _re
    spans = []
    for m in _re.finditer(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", out, _re.M):
        start, count = int(m.group(1)), int(m.group(2) or 1)
        if count:
            spans.append((start, start + count - 1))
    return spans


def ledger_read():
    try:
        return json.loads(LEDGER.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"files": {}}


def ledger_write(data):
    try:
        LEDGER.parent.mkdir(parents=True, exist_ok=True)
        LEDGER.write_text(json.dumps(data, indent=1), encoding="utf-8")
    except OSError:
        pass


def ledger_record(spec, files, final=False, notes=None):
    """Remember which files this skill has walked, and what came of it.

    Touched on every draw so an interrupted session still leaves a trace;
    a full session summary is appended when the markers are stripped.
    """
    from datetime import datetime
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    root, _ = normalize(spec, None)
    data = ledger_read()

    per_file = {}

    def walk(n):
        f = n.get("file")
        if f:
            rec = per_file.setdefault(str(Path(f).resolve()),
                                      {"blocks": [], "detail": [],
                                       "functions": [], "findings": []})
            rec["blocks"] += [b.get("status", "pending") for b in n.get("blocks", [])]
            rec["detail"] += [{"n": b.get("n"), "name": b.get("name"),
                               "status": b.get("status", "pending"),
                               "start": b.get("start"), "end": b.get("end"),
                               "node": n.get("name", n.get("id", ""))}
                              for b in n.get("blocks", [])]
            rec["findings"] += [{"line": x["line"], "note": x["note"]}
                                for x in n.get("findings", [])]
            rec["functions"] += [{"name": c["name"], "status": c.get("status", "pending")}
                                 for c in n.get("calls", [])
                                 if c.get("kind", "project") == "project"]
        for c in n.get("children", []):
            walk(c)

    walk(root)
    for path, info in per_file.items():
        e = data["files"].setdefault(path, {"first_seen": now, "sessions": []})
        e["last_touched"] = now
        e["last_exercise"] = spec.get("exercise", "")
        if not final:
            continue
        blocks = info["blocks"]
        e["sessions"].append({
            "ended": now,
            "exercise": spec.get("exercise", ""),
            "blocks": {"total": len(blocks),
                       "confirmed": blocks.count("confirmed"),
                       "revised": blocks.count("revised"),
                       "open_question": blocks.count("finding"),
                       "unfinished": sum(1 for b in blocks if b in ("pending", "current"))},
            "block_detail": info["detail"],
            "functions": info["functions"],
            "open_findings": info["findings"],
            "journal": spec.get("journal", []),
            "notes": notes,
            "git": git_info(path),
            "digest": digest(path),
        })
    ledger_write(data)


def ledger_report(target=None):
    data = ledger_read()
    items = data.get("files", {})
    if target:
        t = str(Path(target).resolve())
        items = {k: v for k, v in items.items() if k == t}
        if not items:
            print(f"no revision history on record for {target} — first time through")
            return
    if not items:
        print("no revision history on record yet")
        return
    for path, e in sorted(items.items(), key=lambda kv: kv[1].get("last_touched", ""),
                          reverse=True):
        print(f"{path}")
        print(f"  first seen {e.get('first_seen', '?')} · last touched "
              f"{e.get('last_touched', '?')} · {len(e.get('sessions', []))} completed session(s)")
        for s in e.get("sessions", [])[-3:]:
            b = s.get("blocks", {})
            g = s.get("git") or {}
            stamp = (f" @ {g['short']}" + (f" ({g['branch']})" if g.get("branch") else "")
                     + (" +uncommitted" if g.get("dirty") else "")) if g.get("short") else ""
            print(f"  · {s.get('ended', '?')}{stamp} — {s.get('exercise', '')}: "
                  f"{b.get('confirmed', 0)} confirmed, {b.get('revised', 0)} revised"
                  + (f", {b['open_question']} left with an open question"
                     if b.get("open_question") else "")
                  + (f", {b['unfinished']} never walked" if b.get("unfinished") else ""))
            for fn in s.get("functions", []):
                print(f"      ƒ {fn['name']}() — {fn['status']}")
            for f in s.get("open_findings", []):
                print(f"      ⚠ still open, line {f['line']}: {f['note']}")
            if s.get("notes"):
                print(f"      notes: {s['notes']}")
        # has the file moved on since we last looked at it?
        last = (e.get("sessions") or [None])[-1]
        if not last:
            continue
        now_digest = digest(path)
        if last.get("digest") and now_digest and last["digest"] == now_digest:
            print("  file is unchanged since that session — those conclusions still hold")
            continue
        if not last.get("digest") or not now_digest:
            continue
        print("  ⚠ this file has CHANGED since that session")
        commit = (last.get("git") or {}).get("commit")
        spans = changed_ranges(path, commit) if commit else []
        if not spans:
            print("     (no git diff available — re-check anything you rely on)")
            continue
        pretty = ", ".join(f"{a}" if a == b2 else f"{a}-{b2}" for a, b2 in spans[:6])
        print(f"     changed lines since {(last.get('git') or {}).get('short')}: {pretty}"
              + (" …" if len(spans) > 6 else ""))
        stale = [d for d in last.get("block_detail", [])
                 if d.get("status") in ("confirmed", "revised") and d.get("start")
                 and any(not (b2 < d["start"] or a > d["end"]) for a, b2 in spans)]
        for d in stale:
            print(f"     ⚠ block {d['n']} ({d['name']}) was {d['status']} then, but its "
                  f"lines have changed — that verdict is stale")
        if not stale:
            print("     none of the confirmed blocks were touched")


def write_state(file, ranges):
    sp = Path.home() / ".walkmark" / "state.json"
    try:
        sp.parent.mkdir(parents=True, exist_ok=True)
        sp.write_text(json.dumps({"file": str(Path(file).resolve()), "ranges": ranges}),
                      encoding="utf-8")
    except OSError:
        pass


def normalize(spec, cli_file):
    """Return (root, chain) where chain follows spec['path'] from the root."""
    if "tree" in spec:
        root = spec["tree"]
    else:
        root = {"id": "main", "file": spec.get("file") or cli_file,
                "name": spec.get("exercise", "main"), "status": "current",
                "blocks": spec.get("blocks", []), "focus": spec.get("focus", []),
                "findings": spec.get("findings", []), "children": []}
    path = spec.get("path") or [root.get("id", "main")]
    chain, node = [root], root
    for pid in path[1:]:
        node = next((c for c in node.get("children", []) if c.get("id") == pid), None)
        if node is None:
            sys.exit(f"walkmark: path id '{pid}' not found in tree")
        chain.append(node)
    return root, chain


def all_files(root):
    files = []

    def walk(n):
        f = n.get("file")
        if f and f not in files:
            files.append(f)
        for c in n.get("children", []):
            walk(c)
    walk(root)
    return files


def map_lines(t, spec, root, chain):
    active = chain[-1]
    out = [t, banner(t, f"═══ walkthrough map · {spec.get('exercise', '')}", "═")]
    if len(chain) > 1:
        crumb = " ▸ ".join(n.get("name", n.get("id", "?")) for n in chain)
        out.append(f"{t}  you are here: {crumb}")
    blocks = active.get("blocks", [])
    if blocks:
        out.append(t + "  " + "   ".join(
            f"{GLYPH.get(b.get('status', 'pending'), '·')} {b['n']} {b['name']}" for b in blocks))
    calls = active.get("calls", [])
    projs = [c for c in calls if c.get("kind", "project") == "project"]
    if projs:
        out.append(f"{t}  functions this file runs:")
        for c in projs:
            st = c.get("status", "pending")
            tgt = f" → {c['target']}" if c.get("target") else ""
            out.append(f"{t}   {GLYPH.get(st, '·')} {c['name']}(){tgt} · {CALL_STATE.get(st, st)}"
                       + (" [callback]" if c.get("callback") else ""))
    multi = bool(root.get("children"))
    if multi:
        out.append(f"{t}  tree:")

        def walk(n, depth):
            here = "  ← here" if n is active else ""
            g = GLYPH.get(n.get("status", "pending"), "·")
            f = f" · {n['file']}" if n.get("file") and n["file"] != root.get("file") else ""
            k = f" [{n['kind']}]" if n.get("kind") and n is not root else ""
            out.append(f"{t}   {'  ' * depth}{g} {n.get('name', n.get('id', '?'))}{f}{k}{here}")
            for c in n.get("children", []):
                walk(c, depth + 1)
        walk(root, 0)
    tb = spec.get("toolboxes", [])
    if tb:
        out.extend(note_lines(t, " toolboxes:", " · ".join(
            f"{x['name']} ({x.get('status', 'trusted')})" for x in tb)))
    journal = spec.get("journal", [])
    if journal:
        out.append(f"{t}  trail so far:")
        for j in journal:
            where = j.get("node", "")
            blk = f"/{j['block']}" if j.get("block") is not None else ""
            g = GLYPH.get(j.get("verdict", "confirmed"), "·")
            out.extend(note_lines(
                t, f"   {g} {where}{blk} {j.get('name', '')} —", j.get("note", ""), indent=5))
    for f in active.get("findings", []):
        out.extend(note_lines(t, f" ⚠ line {f['line']}:", f["note"]))
    # open findings parked on ancestors stay visible while you're down a branch
    for anc in chain[:-1]:
        for f in anc.get("findings", []):
            out.extend(note_lines(
                t, f" ⚠ open in {anc.get('name', anc.get('id', '?'))} "
                   f"({anc.get('file', '?')}:{f['line']}):", f["note"]))
    out.append(banner(t, "", "═"))
    return out


def draw(spec, t, cli_file):
    root, chain = normalize(spec, cli_file)
    active = chain[-1]
    if not active.get("file"):
        sys.exit("walkmark: active node has no 'file'")

    inserts = {f: {} for f in all_files(root)}   # file -> {orig_idx: [lines]}

    def add(f, i, s):
        inserts[f].setdefault(i, []).extend(s if isinstance(s, list) else [s])

    # branch stubs in each ancestor, at the call line of the next node in chain
    for parent, child in zip(chain[:-1], chain[1:]):
        cf = (child.get("called_from") or {}).get("line")
        if parent.get("file") and cf:
            add(parent["file"], cf - 1,
                banner(t, f"▸ branched into {child.get('name', child.get('id'))} — "
                          f"{child.get('file', '?')} · revision continues there"))

    # full markers in the active file
    af = active["file"]
    blocks = active.get("blocks", [])
    cur = next((b for b in blocks if b.get("status") == "current"), None)

    def unwalked(b):
        """Project functions this block calls that haven't been settled yet."""
        return [c for c in active.get("calls", [])
                if c.get("kind", "project") == "project"
                and c.get("line") and b["start"] <= c["line"] <= b["end"]
                and c.get("status", "pending") in ("pending", "current")]

    # a block isn't settled while the functions it calls are unexamined —
    # say so in the file rather than letting it slip past
    for b in blocks:
        if b.get("status") in ("confirmed", "revised"):
            left = [c["name"] for c in unwalked(b) if c.get("status") == "pending"]
            if left:
                print(f"  !! block {b['n']} ({b['name']}) is marked {b['status']} but "
                      f"{', '.join(n + '()' for n in left)} was never walked — branch in, "
                      f"or mark it skipped if the user waved it off", file=sys.stderr)
    if cur:
        add(af, cur["start"] - 1,
            banner(t, f"● block {cur['n']} · {cur['name']} ── discussing now"))
        # the reasoning trail: why this block, what was run, what it showed,
        # what it means, what's still open — written where the code is
        steps = [r for r in active.get("reasoning", [])
                 if r.get("block") in (None, cur["n"]) and r.get("text")
                 and not r.get("line")]
        for r in steps:
            add(af, cur["start"] - 1,
                trail_lines(t, r.get("kind", "note"), r["text"]))
        pend = [c["name"] for c in unwalked(cur) if c.get("status") == "pending"]
        tail = (f"── end block {cur['n']} · next: walk "
                + ", ".join(n + "()" for n in pend)) if pend else \
               f"── end block {cur['n']} · is this what you need?"
        add(af, cur["end"], banner(t, tail))
    # every project-function call in the active file is annotated where it is
    # called, so the user can always see what runs there and whether it's been
    # revised — the inventory lives at the call site, not just in the map
    branched = {c.get("id") or c.get("name") for c in active.get("children", [])}
    for c in active.get("calls", []):
        if c.get("kind", "project") != "project" or not c.get("line"):
            continue
        st = c.get("status", "pending")
        tgt = f" → {c['target']}" if c.get("target") else ""
        add(af, c["line"] - 1, note_lines(
            t, f"{GLYPH.get(st, '·')} runs {c['name']}(){tgt} ·", CALL_STATE.get(st, st)))
    # a note pinned to a line: the comment sits above the line it is about and
    # the line itself lights up — pointing at code while talking about it
    line_notes = [r for r in active.get("reasoning", []) if r.get("line") and r.get("text")]
    for r in line_notes:
        add(af, r["line"] - 1, note_lines(t, f"▸ {r.get('kind', 'note')} ↓", r["text"]))
    focus_list = active.get("focus", [])
    for f in focus_list:
        add(af, f["line"] - 1, note_lines(t, "▶ focus ↓", f["note"]))
    for f in active.get("findings", []):
        add(af, f["line"] - 1, note_lines(t, "⚠ finding ↓", f["note"]))

    target = focus_list[0]["line"] if focus_list else (cur["start"] if cur else None)
    goto, newmap, refused = None, {}, set()

    for file, ins in inserts.items():
        try:
            lines, eol, ends_nl = load(file)
        except OSError as e:
            sys.exit(f"walkmark: cannot read {file}: {e}")
        lines = strip_lines(lines, t)
        # never insert where it would corrupt the file (inside a multi-line
        # string, or between a decorator and its def)
        bad = unsafe_lines(file, lines)
        for i in sorted(ins):
            if (i + 1) in bad:
                print(f"  !! refused to mark {file}:{i + 1} — that line sits inside a "
                      f"multi-line string or decorator; fix the block bounds in the spec",
                      file=sys.stderr)
                ins.pop(i)
                refused.add(i + 1)
        out = []
        fmap = {}
        for i, l in enumerate(lines):
            out.extend(ins.pop(i, []))
            out.append(l)
            fmap[i + 1] = len(out)
        for i in sorted(ins):
            out.extend(ins[i])
        if file == af:
            out.extend(map_lines(t, spec, root, chain))
            newmap = fmap
        n = sum(1 for l in out if l.lstrip().startswith(t))
        save(file, out, eol, ends_nl)
        print(f"drew {n} marker line{'s' if n != 1 else ''} in {file} (tag '{t}')")
        # markers are inserted at column 0; if a start/end landed inside a string
        # literal or between a decorator and its def, the file would stop parsing
        if file.endswith(".py"):
            import ast as _ast
            try:
                _ast.parse("\n".join(out))
            except SyntaxError as e:
                print(f"  !! {file} no longer parses after drawing (line {e.lineno}): {e.msg}\n"
                      f"  !! a marker landed somewhere it must not — strip, fix the block "
                      f"bounds in the spec, and redraw", file=sys.stderr)

    if target:
        goto = newmap.get(target)

    ranges = []
    # never light up a line whose marker was refused — the note isn't there
    newmap = {k: v for k, v in newmap.items() if k not in refused}
    if cur and cur["start"] in newmap:
        ranges.append({"kind": "block", "start": newmap[cur["start"]],
                       "end": newmap.get(cur["end"], newmap[cur["start"]])})
    # several remarks can sit on one line; the editor has room for one inline
    # note, so merge them — first one beside the code, all of them on hover
    by_line = {}
    for r in line_notes:
        if r["line"] in newmap:
            by_line.setdefault(newmap[r["line"]], []).append(r)
    for on, rs in by_line.items():
        ranges.append({"kind": "note", "start": on, "end": on,
                       "label": rs[0].get("kind", "note"), "note": rs[0]["text"],
                       "more": [{"label": x.get("kind", "note"), "text": x["text"]}
                                for x in rs[1:]]})
    for f in focus_list:
        if f["line"] in newmap:
            ranges.append({"kind": "focus", "start": newmap[f["line"]], "end": newmap[f["line"]],
                           "note": f.get("note", "")})
    for f in active.get("findings", []):
        if f["line"] in newmap:
            ranges.append({"kind": "finding", "start": newmap[f["line"]], "end": newmap[f["line"]],
                           "note": f.get("note", "")})
    for c in active.get("calls", []):
        if c.get("kind", "project") == "project" and c.get("line") in newmap:
            ranges.append({"kind": "call", "start": newmap[c["line"]], "end": newmap[c["line"]],
                           "label": c.get("status", "pending"),
                           "note": f"runs {c['name']}() → {c.get('target', '?')}"})
    write_state(af, ranges)
    print(f"highlight state -> ~/.walkmark/state.json ({len(ranges)} ranges, {af})")
    return af, goto


def export_notes(spec, out_path):
    """Write the session's thinking to markdown, so it survives the strip."""
    from datetime import datetime
    root, _ = normalize(spec, None)
    files = all_files(root)
    gi = git_info(files[0]) if files else {}
    stamp = datetime.now().strftime("%Y-%m-%d")
    L = [f"# Code revision — {spec.get('exercise', 'session')}", "",
         f"_{stamp}"
         + (f" · {gi['short']} ({gi['branch']})" if gi.get("short") else "")
         + f" · files: {', '.join(files)}_", ""]
    if spec.get("journal"):
        L += ["## What we concluded", ""]
        for j in spec["journal"]:
            blk = f" · block {j['block']}" if j.get("block") is not None else ""
            L.append(f"- **{j.get('node', '')}{blk} {j.get('name', '')}** "
                     f"({j.get('verdict', 'confirmed')}) — {j.get('note', '')}")
        L.append("")

    def node(n, depth):
        L.append(f"{'  ' * depth}- **{n.get('name', n.get('id', '?'))}**"
                 f" (`{n.get('file', '?')}`) — {n.get('status', 'pending')}")
        for r in n.get("reasoning", []):
            at = f" (line {r['line']})" if r.get("line") else ""
            L.append(f"{'  ' * (depth + 1)}- _{r.get('kind', 'note')}_{at}: {r.get('text', '')}")
        for f in n.get("findings", []):
            L.append(f"{'  ' * (depth + 1)}- ⚠ line {f['line']}: {f['note']}")
        for c in n.get("calls", []):
            L.append(f"{'  ' * (depth + 1)}- ƒ {c['name']}() → {c.get('target', '?')} "
                     f"· {c.get('status', 'pending')}")
        for ch in n.get("children", []):
            node(ch, depth + 1)

    L += ["## The revision tree", ""]
    node(root, 0)
    if spec.get("toolboxes"):
        L += ["", "## Toolbox calls (boundaries, not walked)", ""]
        for tb in spec["toolboxes"]:
            L.append(f"- `{tb['name']}` — {tb.get('status', 'trusted')}")
    Path(out_path).write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote session notes to {out_path}")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", nargs="?", help="target file (flat specs / single-file strip)")
    ap.add_argument("--spec", help="JSON spec; strips old markers and draws fresh ones")
    ap.add_argument("--strip", action="store_true", help="remove every marker line")
    ap.add_argument("--check", metavar="ORIGINAL",
                    help="with --strip FILE: verify byte-identical to ORIGINAL")
    ap.add_argument("--check-dir", metavar="DIR",
                    help="with --strip --spec: verify each file against DIR/<name>.orig")
    ap.add_argument("--comment", default=None,
                    help="comment leader override: '#', '//', '--', '%%', 'REM'")
    ap.add_argument("--no-goto", action="store_true",
                    help="don't open the editor at the focus line after drawing")
    ap.add_argument("--editor", default=None,
                    help="editor CLI for the jump (default 'code'; e.g. 'cursor')")
    ap.add_argument("--export", metavar="NOTES.md",
                    help="write the session's reasoning and journal to markdown")
    ap.add_argument("--history", nargs="?", const="", metavar="FILE",
                    help="show what this skill has revised before (a file, or everything)")
    ap.add_argument("--git", nargs="?", const="", metavar="FILE",
                    help="check whether git is set up for staleness tracking")
    ap.add_argument("--forget", metavar="PATH",
                    help="drop a file (or a whole directory prefix) from the ledger")
    a = ap.parse_args()

    if a.forget:
        data = ledger_read()
        pre = Path(a.forget).resolve()
        gone = [k for k in data.get("files", {})
                if k == str(pre) or k.startswith(str(pre) + "/")]
        for k in gone:
            del data["files"][k]
        ledger_write(data)
        print(f"forgot {len(gone)} file(s) from the ledger"
              + (":\n  " + "\n  ".join(gone) if gone else ""))
        return

    if a.git is not None:
        git_ready(a.git or a.file or None)
        return
    if a.history is not None:
        ledger_report(a.history or a.file or None)
        return

    spec = json.loads(Path(a.spec).read_text(encoding="utf-8")) if a.spec else {}
    t = (a.comment or spec.get("comment") or "#") + "~"

    if a.export:
        if not a.spec:
            ap.error("--export needs --spec")
        export_notes(spec, a.export)
        if not a.strip:
            return

    if a.strip:
        if a.spec and "tree" in spec:
            root, _ = normalize(spec, a.file)
            files = all_files(root)
        elif a.file:
            files = [a.file]
        else:
            ap.error("--strip needs FILE or a tree --spec")
        # which files were deliberately changed this session?
        expected = {}
        if a.spec:
            def tally(n):
                f = n.get("file")
                if f:
                    k = str(Path(f).resolve())
                    expected[k] = expected.get(k, 0) + \
                        sum(1 for b in n.get("blocks", []) if b.get("status") == "revised") + \
                        (1 if n.get("status") == "revised" else 0)
                for c in n.get("children", []):
                    tally(c)
            try:
                tally(normalize(spec, a.file)[0])
            except SystemExit:
                pass
        failed = False
        for f in files:
            lines, eol, ends_nl = load(f)
            save(f, strip_lines(lines, t), eol, ends_nl)
            msg = f"stripped all '{t}' markers from {f}"
            ref, why = (Path(a.check), None) if (a.check and len(files) == 1) else (
                find_backup(f, a.check_dir) if a.check_dir else (None, None))
            if a.check or a.check_dir:
                if ref is None or not Path(ref).exists():
                    msg += f" — CANNOT VERIFY: {why or 'backup missing'}"
                    failed = True
                elif Path(f).read_bytes() == Path(ref).read_bytes():
                    msg += " — byte-identical to original"
                else:
                    # a session that fixed something is *supposed* to differ;
                    # only an unexplained diff is a problem
                    n = expected.get(str(Path(f).resolve()), 0)
                    if n:
                        msg += (f" — differs by the {n} revision(s) you made together "
                                f"(expected); check `git diff` before committing")
                    else:
                        msg += " — DIFFERS from original, but nothing was marked revised!"
                        failed = True
            print(msg)
        write_state(files[0], [])
        if a.spec:
            ledger_record(spec, files, final=True, notes=a.export)
            print("recorded this session in ~/.walkmark/ledger.json")
        print("highlights cleared")
        sys.exit(1 if failed else 0)

    if not a.spec:
        ap.error("need --spec or --strip")
    af, goto = draw(spec, t, a.file)
    ledger_record(spec, [af])
    if goto and not a.no_goto:
        ed = a.editor or spec.get("editor") or "code"
        if shutil.which(ed):
            subprocess.run([ed, "-g", f"{af}:{goto}"], check=False)
            print(f"opened {af}:{goto} in the editor ('{ed} -g')")
        else:
            print(f"editor CLI '{ed}' not found — skipped the editor jump. "
                  'VS Code: Cmd+Shift+P -> "Shell Command: Install \'code\' command in PATH"')


if __name__ == "__main__":
    main()
