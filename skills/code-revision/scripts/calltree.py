#!/usr/bin/env python3
"""calltree.py — see which functions a script actually runs.

Two modes.

INVENTORY (default) — the full picture, to show the user before choosing what
to revise. Scans the file, resolves every call, and follows the user's own
functions into their definitions (recursively, `--depth` levels) so nested
helpers show up too:

  python calltree.py FILE [--project-dir DIR] [--depth 3] [--json]

  ƒ prepare_panel()   proj_utils.py:9    called at main_study.py:9
      ƒ _demean()     proj_utils.py:5    called at proj_utils.py:11 (callback)
  ƒ run_ols()         proj_utils.py:15   called at main_study.py:12
  ∘ pandas.read_csv   toolbox            called at main_study.py:6
  ∘ numpy.column_stack toolbox           called at proj_utils.py:16

BLOCK — classify just the calls one block makes (unchanged, for the spec):

  python calltree.py FILE --start N --end N [--project-dir DIR]

Kinds:
  project  — defined in the user's own code (this file or a module under the
             project dir). BRANCHABLE: the walkthrough can descend into it.
             Includes functions handed to another call as a callback
             (`transform(_demean)`), which is often where the action hides.
  toolbox  — an imported library outside the project dir (pandas, numpy, ...).
             A boundary: test what it returns, don't walk its source.
  builtin  — print, len, range, ...
  method   — an attribute call on a runtime object (`df.merge(...)`); not
             resolvable statically, so ask what the object is when it matters.

Python-only (AST). For other languages, classify by reading the imports:
files in the project folder = project, installed packages = toolbox.
"""
import argparse
import ast
import builtins
import json
import sys
from pathlib import Path

MARKER_TAGS = ("#~", "//~", "--~", "%~")


def dotted(node):
    """(name, resolvable). resolvable is False when the receiver is a subscript
    or another call (`df[v].to_numpy()`) — the head can't be matched to imports."""
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts)), True
    if parts:
        return ".".join(reversed(parts)), False
    return None, False


class Project:
    """Parses project files once and resolves names against them."""

    def __init__(self, roots):
        self.roots = [Path(r).resolve() for r in roots]
        self.cache = {}

    def info(self, path):
        path = Path(path).resolve()
        if path in self.cache:
            return self.cache[path]
        try:
            src = "\n".join(l for l in path.read_text(encoding="utf-8").splitlines()
                            if not l.lstrip().startswith(MARKER_TAGS))
            tree = ast.parse(src)
        except (OSError, SyntaxError):
            info = {"tree": None, "defs": {}, "imports": {}, "from_imports": {}}
            self.cache[path] = info
            return info
        defs, imports, from_imports = {}, {}, {}
        for n in ast.walk(tree):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                defs[n.name] = n
            elif isinstance(n, ast.Import):
                for al in n.names:
                    imports[al.asname or al.name.split(".")[0]] = al.name
            elif isinstance(n, ast.ImportFrom):
                for al in n.names:
                    from_imports[al.asname or al.name] = (n.module or "", al.name)
        info = {"tree": tree, "defs": defs, "imports": imports, "from_imports": from_imports}
        self.cache[path] = info
        return info

    def module_file(self, mod):
        parts = [p for p in (mod or "").split(".") if p]
        if not parts:
            return None
        for root in self.roots:
            for cand in (root.joinpath(*parts).with_suffix(".py"),
                         root.joinpath(*parts, "__init__.py")):
                if cand.exists():
                    return cand
        return None

    def resolve(self, name, resolvable, in_file):
        """Classify a called name as seen from in_file."""
        if not resolvable:
            return {"kind": "method", "note": "receiver is a subscript or call result"}
        info = self.info(in_file)
        head, _, rest = name.partition(".")
        if name in info["defs"]:
            fn = info["defs"][name]
            return {"kind": "project", "def_file": str(Path(in_file).resolve()),
                    "def_start": fn.lineno, "def_end": fn.end_lineno}
        if head in info["from_imports"]:
            mod, orig = info["from_imports"][head]
            mf = self.module_file(mod)
            if mf:
                fn = self.info(mf)["defs"].get(orig)
                out = {"kind": "project", "def_file": str(mf)}
                if fn:
                    out.update(def_start=fn.lineno, def_end=fn.end_lineno)
                return out
            return {"kind": "toolbox", "module": mod or orig}
        if head in info["imports"]:
            mf = self.module_file(info["imports"][head])
            if mf:
                fn = self.info(mf)["defs"].get(rest.split(".")[0]) if rest else None
                out = {"kind": "project", "def_file": str(mf)}
                if fn:
                    out.update(def_start=fn.lineno, def_end=fn.end_lineno)
                return out
            return {"kind": "toolbox", "module": info["imports"][head]}
        if head in dir(builtins) and not rest:
            return {"kind": "builtin"}
        return {"kind": "method"}


def calls_in(node, proj, in_file, lo=1, hi=10**9):
    """Every call (and project-function callback) inside an AST node."""
    found = []
    for n in ast.walk(node):
        if not (isinstance(n, ast.Call) and lo <= (n.lineno or 0) <= hi):
            continue
        defs = proj.info(in_file)["defs"]
        for arg in list(n.args) + [k.value for k in n.keywords]:
            if isinstance(arg, ast.Name) and arg.id in defs:
                fn = defs[arg.id]
                found.append({"name": arg.id, "call_line": n.lineno, "kind": "project",
                              "callback_to": dotted(n.func)[0],
                              "def_file": str(Path(in_file).resolve()),
                              "def_start": fn.lineno, "def_end": fn.end_lineno})
        name, resolvable = dotted(n.func)
        if not name:
            continue
        found.append({"name": name, "call_line": n.lineno,
                      **proj.resolve(name, resolvable, in_file)})
    return found


def inventory(entry, proj, depth):
    """Recursive walk: what the file runs, and what those functions run."""
    projects, toolboxes, others = [], {}, []
    seen = set()

    def visit(file, node, lo, hi, level, parent=None):
        for c in calls_in(node, proj, file, lo, hi):
            k = c["kind"]
            if k == "project":
                key = f"{c.get('def_file')}::{c['name']}"
                site = {"file": str(Path(file).resolve()), "line": c["call_line"],
                        "callback": bool(c.get("callback_to"))}
                hit = next((p for p in projects if p["id"] == key), None)
                if hit:
                    if site not in hit["call_sites"]:
                        hit["call_sites"].append(site)
                    if level < hit["level"]:
                        hit["level"], hit["parent"] = level, parent
                    continue
                rec = {"id": key, "parent": parent, "name": c["name"], "kind": "project",
                       "level": level, "def_file": c.get("def_file"),
                       "def_start": c.get("def_start"), "def_end": c.get("def_end"),
                       "call_sites": [site]}
                projects.append(rec)
                if key in seen or level >= depth or not c.get("def_file"):
                    continue
                seen.add(key)
                sub = proj.info(c["def_file"])["defs"].get(c["name"].split(".")[-1])
                if sub is not None:
                    visit(c["def_file"], sub, sub.lineno, sub.end_lineno or 10**9,
                          level + 1, key)
            elif k == "toolbox":
                t = toolboxes.setdefault(c["name"], {"name": c["name"], "kind": "toolbox",
                                                     "module": c.get("module"), "call_sites": []})
                t["call_sites"].append({"file": str(Path(file).resolve()), "line": c["call_line"]})
            elif k == "method":
                others.append(c)

    info = proj.info(entry)
    if info["tree"] is None:
        sys.exit(f"could not parse {entry}")
    visit(str(entry), info["tree"], 1, 10**9, 0)
    # depth-first, so a helper prints under the function that actually calls it
    kids = {}
    for p in projects:
        kids.setdefault(p["parent"], []).append(p)
    ordered = []

    def emit(par):
        for p in sorted(kids.get(par, []), key=lambda x: x["call_sites"][0]["line"]):
            if p in ordered:
                continue
            ordered.append(p)
            emit(p["id"])

    emit(None)
    for p in projects:            # anything unreachable from a root (cycles)
        if p not in ordered:
            ordered.append(p)
    projects = ordered
    return {"entry": str(Path(entry).resolve()), "project_functions": projects,
            "toolboxes": sorted(toolboxes.values(), key=lambda t: t["name"]),
            "unresolved_methods": others}


def rel(p, base):
    try:
        return str(Path(p).resolve().relative_to(base))
    except (ValueError, TypeError):
        return str(p)


def render(inv, base):
    lines = []
    projs = inv["project_functions"]
    lines.append(f"project functions this script runs ({len(projs)}) — branchable:"
                 if projs else "project functions this script runs: none")
    for p in projs:
        where = f"{rel(p['def_file'], base)}:{p['def_start']}" if p.get("def_start") \
            else rel(p.get("def_file") or "?", base)
        sites = ", ".join(
            f"{rel(s['file'], base)}:{s['line']}" + (" (callback)" if s["callback"] else "")
            for s in p["call_sites"])
        lines.append(f"  {'  ' * p['level']}ƒ {p['name']}()  defined {where}  ← called at {sites}")
    tb = inv["toolboxes"]
    if tb:
        lines.append(f"toolbox calls ({len(tb)}) — boundaries, tested not walked:")
        for t in tb:
            lines.append(f"  ∘ {t['name']}  ({t.get('module') or 'library'})  "
                         f"×{len(t['call_sites'])}")
    um = {c["name"] for c in inv["unresolved_methods"]}
    if um:
        lines.append(f"object methods ({len(um)}) — ask what the object is if one matters: "
                     + ", ".join(sorted(um)[:12]) + (" …" if len(um) > 12 else ""))
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--start", type=int, default=None, help="block mode: first line")
    ap.add_argument("--end", type=int, default=None, help="block mode: last line")
    ap.add_argument("--project-dir", default=None)
    ap.add_argument("--depth", type=int, default=3,
                    help="inventory: how many levels of project functions to follow")
    ap.add_argument("--json", action="store_true", help="inventory: raw JSON instead of a table")
    a = ap.parse_args()

    fp = Path(a.file)
    if fp.suffix != ".py":
        print(json.dumps({"calls": [], "note":
                          "AST classification is Python-only — classify by reading the "
                          "imports: project folder = project, installed = toolbox"}))
        return
    base = Path(a.project_dir).resolve() if a.project_dir else fp.resolve().parent
    proj = Project([base, fp.resolve().parent])

    if a.start is not None or a.end is not None:
        info = proj.info(fp)
        if info["tree"] is None:
            sys.exit(f"could not parse {a.file}")
        calls, seen = [], set()
        for c in calls_in(info["tree"], proj, str(fp), a.start or 1, a.end or 10**9):
            if c["name"] in seen:
                continue
            seen.add(c["name"])
            calls.append(c)
        order = {"project": 0, "toolbox": 1, "method": 2, "builtin": 3}
        calls.sort(key=lambda c: (order.get(c["kind"], 9), c["call_line"]))
        print(json.dumps({"calls": calls}, indent=1))
        return

    inv = inventory(fp, proj, a.depth)
    print(json.dumps(inv, indent=1) if a.json else render(inv, base))


if __name__ == "__main__":
    main()
