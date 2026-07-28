#!/usr/bin/env python3
"""render_panel.py — generate the side-panel walkthrough HTML from source + spec.

Reads the source file (marker lines are ignored automatically) and the same
spec.json used by walkmark.py, and writes a self-contained HTML page: block
navigation chips, the code with the current block highlighted, findings pinned
in amber, and a legend. Token cost for the calling model is ~zero regardless of
file size — only this command line passes through the conversation.

Usage:
  python render_panel.py FILE --spec spec.json --out panel.html [--scope exercise|full]

Scope 'exercise' (default) renders the spec's blocks plus 3 context lines and
collapses everything else into "… n lines …" separators; 'full' renders the
whole file.
"""
import argparse
import html
import json
from pathlib import Path

CSS = """
:root{--bg:#faf9f5;--card:#fff;--fg:#1a1a17;--muted:#8a897f;--sec:#5f5e5a;
--line:#e5e3da;--acc:#185fa5;--accbg:#e6f1fb;--warn:#854f0b;--warnbg:#faeeda;
--ok:#3b6d11;--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
@media (prefers-color-scheme:dark){:root{--bg:#1f1e1b;--card:#262521;--fg:#f1efe8;
--muted:#84837b;--sec:#b4b2a9;--line:#3a3934;--acc:#85b7eb;--accbg:#0c447c33;
--warn:#fac775;--warnbg:#63380633;--ok:#97c459}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.6 system-ui,sans-serif;padding:28px 20px}
main{max-width:840px;margin:0 auto}
h1{font-size:17px;font-weight:600;margin:0}
h1 code{font-family:var(--mono)}
.sub{color:var(--sec);font-size:13px;margin:4px 0 18px}
.nav{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 16px}
.nav button{font:500 13px/1 system-ui,sans-serif;padding:8px 14px;border-radius:999px;
border:1px solid var(--line);background:var(--card);color:var(--sec);cursor:pointer}
.nav button:hover{border-color:var(--muted)}
.nav button.on{background:var(--accbg);border-color:var(--acc);color:var(--acc)}
.codebox{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 0;overflow-x:auto}
.cl{display:flex;font-family:var(--mono);font-size:13px;line-height:1.75;white-space:pre;
border-left:3px solid transparent;padding:0 16px 0 10px}
.cl .g{width:4ch;text-align:right;margin-right:16px;color:var(--muted);flex:none;user-select:none}
.cl.hl{background:var(--accbg);border-left-color:var(--acc)}
.cl.warn{background:var(--warnbg);border-left-color:var(--warn)}
.cl .cm{color:var(--muted)}
.gap{color:var(--muted);font-size:12px;padding:4px 16px 4px 10px;font-family:var(--mono)}
.legend{display:flex;gap:18px;flex-wrap:wrap;color:var(--sec);font-size:12.5px;margin:14px 2px 0}
.sw{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px;vertical-align:-1px}
"""

JS = """
const btns=[...document.querySelectorAll('.nav button')];
function setB(n){
  document.querySelectorAll('.cl').forEach(l=>l.classList.toggle('hl',l.dataset.b==String(n)));
  btns.forEach(b=>b.classList.toggle('on',b.dataset.b==String(n)));
}
btns.forEach(b=>b.addEventListener('click',()=>setB(+b.dataset.b)));
"""

GLYPH = {"confirmed": "✓", "current": "●", "pending": "", "finding": "⚠", "revised": "±"}


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--scope", choices=["exercise", "full"], default="exercise")
    ap.add_argument("--context", type=int, default=3)
    a = ap.parse_args()

    spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    crumb = None
    if "tree" in spec:
        node = spec["tree"]
        names = [node.get("name", node.get("id", "main"))]
        for pid in spec.get("path", [])[1:]:
            node = next(c for c in node.get("children", []) if c.get("id") == pid)
            names.append(node.get("name", pid))
        crumb = " ▸ ".join(names)
        spec = {**spec, "file": node.get("file", spec.get("file")),
                "blocks": node.get("blocks", []), "focus": node.get("focus", []),
                "findings": node.get("findings", [])}
    tag = (spec.get("comment") or "#") + "~"
    comment = spec.get("comment") or "#"
    raw = Path(a.file).read_text(encoding="utf-8").splitlines()
    lines = [l for l in raw if not l.lstrip().startswith(tag)]

    blocks = spec.get("blocks", [])
    findings = {f["line"]: f["note"] for f in spec.get("findings", [])}
    cur = next((b for b in blocks if b.get("status") == "current"), None)

    def block_of(n):
        for b in blocks:
            if b["start"] <= n <= b["end"]:
                return b["n"]
        return 0

    if a.scope == "exercise" and blocks:
        lo = max(1, min(b["start"] for b in blocks) - a.context)
        hi = min(len(lines), max(b["end"] for b in blocks) + a.context)
    else:
        lo, hi = 1, len(lines)

    rows = []
    if lo > 1:
        rows.append(f'<div class="gap">… {lo - 1} lines above this exercise …</div>')
    for n in range(lo, hi + 1):
        code = html.escape(lines[n - 1]) or " "
        cls = "cl warn" if n in findings else "cl"
        if lines[n - 1].lstrip().startswith(comment):
            code = f'<span class="cm">{code}</span>'
        rows.append(f'<div class="{cls}" data-b="{block_of(n)}">'
                    f'<span class="g">{n}</span><span>{code}</span></div>')
    if hi < len(lines):
        rows.append(f'<div class="gap">… {len(lines) - hi} lines below this exercise …</div>')

    nav = []
    for b in blocks:
        g = GLYPH.get(b.get("status", "pending"), "")
        g = f'<span style="margin-right:6px;color:var(--{ "ok" if g == "✓" else "warn" if g == "⚠" else "acc"})">{g}</span>' if g else ""
        nav.append(f'<button data-b="{b["n"]}">{g}{b["n"]} · {html.escape(b["name"])}</button>')

    counts = {}
    for b in blocks:
        counts[b.get("status", "pending")] = counts.get(b.get("status", "pending"), 0) + 1
    sub = " · ".join(x for x in (
        html.escape(crumb) if crumb else "",
        html.escape(spec.get("exercise", "")),
        f"block {cur['n']} of {len(blocks)}" if cur else f"{len(blocks)} blocks",
        f"{counts.get('confirmed', 0)} confirmed",
        f"{len(findings)} finding{'s' if len(findings) != 1 else ''}" if findings else "") if x)

    legend = ['<span><span class="sw" style="background:var(--accbg);border-left:3px solid var(--acc)"></span>current block</span>']
    for ln, note in sorted(findings.items()):
        legend.append(f'<span><span class="sw" style="background:var(--warnbg);border-left:3px solid var(--warn)"></span>'
                      f'line {ln}: {html.escape(note)}</span>')

    doc = ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
           "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
           f"<title>{html.escape(spec.get('file', a.file))} — walkthrough</title>"
           f"<style>{CSS}</style></head><body><main>"
           f"<h1><code>{html.escape(spec.get('file', a.file))}</code> — code walkthrough</h1>"
           f'<p class="sub">{sub}</p>'
           f'<div class="nav" aria-label="Blocks">{"".join(nav)}</div>'
           f'<div class="codebox">{"".join(rows)}</div>'
           f'<div class="legend">{"".join(legend)}</div>'
           f"</main><script>{JS}setB({cur['n'] if cur else 0});</script></body></html>")
    Path(a.out).write_text(doc, encoding="utf-8")
    print(f"wrote {a.out}: lines {lo}-{hi} of {len(lines)}, {len(blocks)} blocks")


if __name__ == "__main__":
    main()
