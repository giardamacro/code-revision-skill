# Walkthrough card template (chat-widget mode)

Read this before rendering the first card of a session. The card is the
conversational unit of the walkthrough when a chat widget tool
(`mcp__visualize__show_widget` or similar) is available: one card per block,
rendered inline in the chat, carrying everything the user needs to rule on the
block without scrolling away.

## What a card contains, top to bottom

1. **Progress chips** — every block of the exercise: past blocks ✓ in green,
   the current block as a filled accent pill, future blocks muted outline. Plus
   a right-aligned "block k of N". When the walkthrough is inside a branch,
   prefix the row with a small muted breadcrumb — "main ▸ run_ols()" — so the
   card says which node of the revision tree it belongs to.
2. **Card header** — block name left; `file · lines a–b` right.
3. **Code window** — the block plus 2–3 dimmed context lines above and below.
   Keep the window ≤ ~12 lines total; if the block is bigger, the block is too
   big — split it (see step 4 of the procedure). Line numbers in a muted
   gutter. Two highlight styles, used sparingly:
   - accent background + accent left bar = the line under discussion right now
   - warning background + warning left bar = a finding the user hasn't ruled on
4. **Runs-this line** — when the block calls project functions, one muted row
   under the code naming them and their state: `ƒ runs run_ols() →
   proj_utils.py:15 · not walked yet`. The user should see what a block hands
   off to without asking.
5. **Live test strip** — the command's real output, trimmed to ≤ 6 lines. This
   must be output you actually executed this session — never typed from memory.
   Tint the punchline (the number that matters) with `var(--text-warning)` or
   `var(--text-success)`. Above it put the `why` line and below it the `read`
   line from the block's reasoning trail — one sentence each, muted 12px — so
   the card carries the thinking (why this test, what the output means) and not
   just the evidence. The same sentences go in the spec's `reasoning`, so a
   session that later moves to an editor still has the trail.
6. **Reply buttons** — 2–4 buttons wired to `sendPrompt(...)`. Always the pair
   "Looks right — next block ↗" and "Not quite — revise ↗", plus, when there is
   a finding or an obvious question, one contextual button that asks it (e.g.
   "Why 13 rows dropped? ↗"). When the block calls project functions, add a
   branch button — "Branch into run_ols() ↗" — whose prompt names the function.
   Write each prompt as a full sentence naming the block, so the reply is
   unambiguous when it lands in the conversation.

Why this shape: the card is a keyhole, not a mirror of the file. Constant size
(~1–1.5k output tokens) no matter how large the script is — the side panel and
the file itself carry the wider context.

## Rules that keep cards rendering correctly

- All colors via CSS variables (`--bg-accent`, `--bg-warning`, `--text-muted`,
  `--surface-1/2`, `--border`) so light and dark mode both work. Never hardcode
  text colors.
- HTML-escape the code (`<`, `>`, `&`). Preserve indentation with
  `white-space:pre`.
- Round every number that reaches the screen.
- Icons: Tabler outline webfont only (`<i class="ti ti-check">`), no emoji.
- Explanatory prose goes in your chat text, not inside the widget.
- One card per block, rendered at the moment you present that block. Don't
  re-render a card to tweak it; the next card supersedes it.

## Skeleton

Replace the `{{...}}` placeholders; delete what a given block doesn't need
(e.g. the finding line, the contextual button).

```html
<style>
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
.ln{display:flex;font-family:var(--font-mono);font-size:13px;line-height:1.7;white-space:pre;border-left:2px solid transparent;padding:0 14px 0 8px}
.ln>span:first-child{width:3ch;text-align:right;margin-right:14px;color:var(--text-muted);flex:none}
.dim{color:var(--text-muted)}
.chip{padding:3px 10px;border-radius:999px;font-size:12px}
</style>
<h2 class="sr-only">Walkthrough card for block {{K}}, {{BLOCK_NAME}}: lines {{A}} to {{B}} of {{FILE}}, {{ONE_SENTENCE_SUMMARY}}.</h2>
<div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:0 0 12px">
<span class="chip" style="color:var(--text-success)"><i class="ti ti-check" style="font-size:14px" aria-hidden="true"></i> {{DONE_BLOCK}}</span>
<span class="chip" style="background:var(--bg-accent);color:var(--text-accent);font-weight:500">{{CURRENT_BLOCK}}</span>
<span class="chip" style="border:0.5px solid var(--border);color:var(--text-muted)">{{FUTURE_BLOCK}}</span>
<span style="margin-left:auto;font-size:12px;color:var(--text-muted)">block {{K}} of {{N}}</span>
</div>
<div style="background:var(--surface-2);border:0.5px solid var(--border);border-radius:12px;overflow:hidden">
<div style="display:flex;justify-content:space-between;align-items:center;padding:10px 16px;border-bottom:0.5px solid var(--border)">
<span style="font-weight:500;font-size:14px"><i class="ti ti-code" style="font-size:16px;vertical-align:-2px;margin-right:6px" aria-hidden="true"></i>{{BLOCK_NAME}}</span>
<span style="font-size:12px;color:var(--text-secondary)">{{FILE}} · lines {{A}}–{{B}}</span>
</div>
<div style="padding:10px 0 8px">
<div class="ln dim"><span>{{n}}</span><span>{{context line}}</span></div>
<div class="ln"><span>{{n}}</span><span>{{block line}}</span></div>
<div class="ln" style="background:var(--bg-accent);border-left-color:var(--fill-accent)"><span>{{n}}</span><span>{{line under discussion}}</span></div>
<div class="ln" style="background:var(--bg-warning);border-left-color:var(--fill-warning)"><span>{{n}}</span><span>{{finding line}}</span></div>
<div class="ln dim"><span>{{n}}</span><span>{{context line}}</span></div>
</div>
<div style="padding:0 16px 8px;font-size:12px;color:var(--text-secondary)"><i class="ti ti-arrow-ramp-right" style="font-size:14px;vertical-align:-2px;margin-right:4px" aria-hidden="true"></i>runs {{FN_NAME}}() → {{FN_FILE}}:{{FN_LINE}} · {{FN_STATE}}</div>
<div style="margin:4px 16px 14px;background:var(--surface-1);border-radius:8px;padding:10px 14px">
<div style="font-size:12px;color:var(--text-secondary);margin-bottom:6px"><i class="ti ti-player-play" style="font-size:14px;vertical-align:-2px;margin-right:4px" aria-hidden="true"></i>live test — {{WHAT_WAS_ISOLATED_AND_RUN}}</div>
<pre style="margin:0;font-family:var(--font-mono);font-size:12px;line-height:1.6;overflow-x:auto">{{REAL_OUTPUT_TRIMMED}}
<span style="color:var(--text-warning)">{{PUNCHLINE_LINE}}</span></pre>
</div>
<div style="display:flex;gap:8px;padding:0 16px 14px;flex-wrap:wrap">
<button onclick="sendPrompt('Block {{K}} ({{BLOCK_NAME}}) looks right — take me to the next block')">Looks right — next block ↗</button>
<button onclick="sendPrompt('Block {{K}} is not doing what I need — I want to revise it with you')">Not quite — revise ↗</button>
<button onclick="sendPrompt('Branch into {{FN_NAME}}() in {{FN_FILE}} — walk that function with me before we settle this block')">Branch into {{FN_NAME}}() ↗</button>
<button onclick="sendPrompt('{{CONTEXTUAL_QUESTION_FULL_SENTENCE}}')">{{CONTEXTUAL_LABEL}} ↗</button>
</div>
</div>
```

## The side panel that accompanies cards

Generate it with `scripts/render_panel.py` (never hand-write that HTML — a
1,000-line file would cost ~30k tokens per refresh by hand, ~zero via the
script). Deliver with the file-delivery tool set to render inline if supported.
Refresh only at meaningful moments: exercise start, a block confirmed, a
revision applied — not every message.
