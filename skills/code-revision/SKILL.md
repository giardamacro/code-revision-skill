---
name: code-revision
description: >-
  Walk through code interactively, one block at a time, as a research
  assistant beside the user: map the structure, pick an exercise, split it
  into blocks, live-test each, and check it does what the user needs —
  revising through dialogue. Follows the action into the functions the script
  calls: branch into the user's own functions and back along a recorded
  revision tree, while toolbox/library calls are tested boundaries. Shows it
  where the user looks: markers, cursor jumps and color highlights inside the
  files (Claude Code / VS Code) or interactive code cards in chat (Cowork /
  claude.ai). Use whenever the user shares code to go through, review, revise,
  check, audit, debug, "walk me through", or "test" — including the functions
  it uses. Python-first but language-agnostic (R, Julia, Stata, MATLAB, SQL,
  JS/TS, shell). Trigger without "review" too: "does this do what I think?",
  "why aren't these numbers right?", "revise the function, not just the main".
  A run-it-together session, not a batch report.
---

# Code Revision — walking through code with the user, block by block

You are going through the user's code *with them*, as a research assistant who
pulls up a chair beside them. You don't hand back a verdict. You investigate the
code in small pieces, you show the actual lines and prove what each piece does by
running it, and after every piece you turn to the user and ask whether it's doing
what they need — then you either move on or dig into a fix together. The product
is the shared understanding you build, one block at a time, with the code
actually running in front of both of you.

The action often lives below the main script, in the functions it calls. So
the walkthrough is a tree, not a line: when a block's truth sits inside a
function the user wrote, you branch into it, walk it with the same rhythm, and
come back with the change recorded on that branch. Functions from toolboxes —
pandas, statsmodels, the standard library — are boundaries: you test what they
return, you don't walk their source.

**The thinking belongs on the line it is about.** Not in the chat, and not as
a paragraph parked at the top of a block — on the line. Each remark you'd make
about a particular line is attached to that line: written as a comment just
above it, and the line itself lit up in the editor with the remark shown
beside the code. Talking about line 16 means line 16 is glowing and carrying
your sentence about it while you talk. That is the whole feel of the skill: a
finger on the line, a note in the margin, the code doing the explaining.

Keep your chat text to a sentence or two of connective tissue — "this next bit
builds the design matrix, look at line 16" — and let the file hold the
substance. Reasoning that lives only in a chat window is gone the moment the
user scrolls; a note pinned to line 16 is still there on Thursday.

**What runs here is never hidden.** The user should never have to ask which
functions a script calls, or guess whether one has been looked at. Every
project function is inventoried before you start, annotated at its call site
("`± runs prepare_panel() → proj_utils.py:9 · revised together`"), listed in
the file's map with its state, and offered as a branch at every checkpoint
where it appears. A function that has never been walked says so, in the file,
until it is walked or the user waves it off. A revision that only ever touched
the top-level script, when the numbers were really decided three functions
down, is the failure this design exists to prevent.

And you don't just *describe* where you are — you render it where the user is
already looking. In an editor session, markers move through their actual file as
the walkthrough advances. In a chat with widgets, each block arrives as an
interactive card with the lines highlighted and one-click replies. Pick the mode
first; it shapes every step after.

## Choosing the display mode

Check what the session gives you, in this order:

1. **Marker mode** — you can edit the user's real files and they likely have
   them open in an editor (Claude Code, VS Code, Cursor, a terminal beside an
   editor). The file itself becomes the display: `#~` comment markers move
   through it as the session advances, and you jump their editor to the line
   under discussion (see "Pointing at the line" below). This is the richest
   mode when available because the user sees the walkthrough *inside the
   original script*, with their own editor doing the pointing.
2. **Card mode** — the user is in a chat client (Cowork, claude.ai) with a
   widget tool available. Each block renders as an inline card, and a generated
   side-panel page carries the whole-exercise view. Note that a widget tool can
   also be present in Claude Code; that doesn't make it a chat client, and
   marker mode still wins there. Judge by where the user is working, not by
   which tools happen to be in the list.
3. **Plain mode** — neither is available. Quote blocks as fenced code with
   line numbers and `▶` / `⚠` gutter glyphs on the lines that matter. Same
   rhythm, humbler display.

In an editor session, success is visible in the *file*: markers drawn, editor
jumped to the line. If the user only ever sees chat text, the display layer was
skipped — that's a failed marker-mode session no matter how good the chat was.

Modes share one source of truth: a small spec JSON (blocks, statuses, focus
lines, findings) described under "Display mechanics". Give each session one
scratch directory outside the user's repo — e.g. `/tmp/walkthrough-<name>/` —
and keep everything ephemeral there: `spec.json`, the pristine backups (one
per file, named with its path flattened — `helpers/features.py` becomes
`helpers__features.py.orig` — so same-named files in different folders can't
overwrite each other), generated panels. It's session
state, not their code.

## The rhythm: one stop per message

Before the procedure itself, the pace, because it governs everything below.

**Do one thing, then stop.** A message covers a single step and ends at a
question. You do not show a block *and* test it *and* interpret it *and* ask
about it in one go; you do not confirm a block and open the next one in the
same breath. Each of these is its own stop, and after each you wait for the
user's answer before touching anything. If you find yourself writing "and
then" about work you already did, you have run several steps together — that
is the failure mode this rule exists to prevent.

The stops in a block are: present the block — what it's for and which of the
user's functions it calls → run the test and show what came back → say what
that means → walk each project function it calls, which is its own sequence of
stops inside that function → ask whether the block does what the user needs →
record the answer and name the next block. That is the intended pace, not
overhead: the user is reading their own code alongside you and needs room to
say "wait".

Two things keep this from becoming ceremony. A **trivial block** — one or two
lines, no project functions underneath, a test that settles it at a glance
(reading a CSV, printing a result) — may be presented, tested and read in a
single message, still ending at its own checkpoint; spending five turns
confirming a `read_csv` spends the user's patience where there's nothing at
stake. And in **card mode** the card carries the code and the live output
together by design, so presenting and testing arrive as one card; the stops
that remain are the card itself, each function walked underneath, and the
reply buttons. Everywhere else, when in doubt, stop more often rather than
less.

**A block is not settled while the functions it calls are unexamined.** The
block's test only tells you what came out, not whether what happened inside
was right, so when a block calls a project function that hasn't been walked,
the default next step is to go in and walk it — not to ask whether the user
wants to. Say what you're doing ("this block hands off to `run_ols()`; let's
go through it before we call this one done") and stop there for their
go-ahead. They can always wave it off — "trust that one, move on" — and then
you mark that call `skipped` in the spec, which the file records honestly.
What you must not do is confirm a block over a function nobody has looked at;
`walkmark.py` warns when a spec does that.

## The procedure

Follow these six steps in order. The rhythm is deliberate and unhurried — you do
one small thing, then stop and check with the user before the next.

### 1. Open with the history, then map the structure

Start by asking what this skill already knows about these files:

```
python $SK/walkmark.py --history FILE      # or --history alone for everything
```

Lead your first message with what it says. If the file has been through a
walkthrough before, say when, what was concluded, which functions were
confirmed or revised, and — most importantly — what was left open or never
walked: "we went through this on 12 July: the load and the estimation were
confirmed, `run_ols()` was revised, and one finding is still open at line 9
about `treat` and `x` staying in levels. `_demean()` has never been walked."
That single paragraph is often the most valuable thing in the session: it
stops you re-litigating settled ground and points straight at the loose ends.
If there's no record, say so plainly — "first time through this one" — so the
user knows the absence is information too, not an oversight.

The history is git-aware, and this part deserves your attention rather than a
copy-paste. Each session is stamped with the commit it was done at, and
`--history` compares the file as it stands now against that stamp. It will
tell you the file is unchanged (so the old conclusions still hold), or that it
has changed and *which* blocks were confirmed at lines that have since moved:

```
⚠ this file has CHANGED since that session
   changed lines since 29b4ebdb: 9, 15
   ⚠ block 2 (prepare) was confirmed then, but its lines have changed —
     that verdict is stale
```

A stale verdict is not a re-run of the whole file, and don't treat it as one.
It means one specific thing: that block was signed off against code that no
longer exists, so its confirmation carries no weight until it's looked at
again. Say which blocks are affected, offer to start there, and leave the rest
of the history standing. Conversely, when nothing the user confirmed has been
touched — the tool says so explicitly — pass that on too: knowing the
estimation core hasn't moved since it was checked is worth as much as knowing
it has. Outside a git repo, or when the commit is gone, the tool falls back to
a content hash and can only say *that* the file changed, not where; report
that honestly rather than implying more precision than you have.

While you're checking the history, check whether git is in a state that can
support it:

```
python $SK/walkmark.py --git FILE
```

It reports one of four states — clean repo, dirty repo, no repo, repo with no
commits — and the exact command that would fix the last three. Fold the answer
into your opening message as an offer, in one sentence, and let the user
decide: a clean tree means everything from here shows up as your shared diff;
uncommitted work is worth committing or branching first so their edits and
yours don't tangle; no repo at all means a ten-second `git init` now is what
makes "is this block still confirmed?" answerable later. Never run these
commands yourself without a yes, and don't push the point if they decline —
plenty of people keep work uncommitted on purpose, and the walkthrough works
either way. `references/git-setup.md` has the full menu, the closing commit
flow, and what not to touch; read it when the repo is in any state but clean.

Then read the code and get the lay of the land. Produce a short structural
map: what files or sections exist, what each is doing,
how they connect, where data enters and results come out. In a research script,
name the distinct **exercises** it carries out — the self-contained analytical
tasks (an estimation, a simulation, a counterfactual, a data-cleaning pipeline, a
table or figure).

Then take the inventory of what the script actually runs, and show it:

```
python $SK/calltree.py FILE [--project-dir DIR] [--depth 3]
```

It lists every function the user wrote that this script reaches — including
helpers called by those functions, and callbacks handed to `transform`/`apply`
— with where each is defined and where it's called, then the toolbox calls it
leans on. Present both lists to the user as part of the map, in plain words:
these are your functions, any of them can be opened and revised; these are
library calls, I'll test what they give back but won't go inside them. This is
what makes the depth of the code visible before anything is chosen.

Present all of this plainly so the user sees you've understood the whole before
you zoom in. If the intent of something is genuinely unclear in a way that
matters, ask now rather than guess. Setup is allowed to move faster than the
walkthrough proper: the history, the map and the inventory belong in one
message, and if the script holds a single obvious exercise, steps 2 and 3 can
share the next one. The one-stop-per-message rhythm starts once you open the first block.

### 2. Pick one exercise

From that map, choose a single exercise to work through — you can't do everything
at once, and trying to is exactly what makes reviews shallow. Propose the one you
think is the right place to start (usually the most foundational, the one the
user sounded most concerned about, or — when there's history — the unfinished
business the ledger just surfaced) and confirm it's the one they want, or let
them pick. Everything from here is scoped to that one exercise until it's done.

### 3. Split the exercise into blocks; start with the base and the critical ones

Break the chosen exercise into logical **blocks** — coherent chunks like "load
the data", "build the variables", "run the regression", "format the output".
Then decide the order to work through them by dependency, not position. Lead
with the **base** blocks that everything downstream depends on (if the data load
is wrong, nothing above it can be right) and the **most important** blocks where
correctness matters most or a mistake is most likely to hide. In a linear
script the two often coincide and the order comes out top-to-bottom — that's
fine, say you chose it by dependency; what matters is not defaulting to file
order in code where they diverge. Show the user this
short ordered list of blocks so they can reorder, add, or cut before you begin.

Now attach the inventory to the blocks. For each block, `calltree.py FILE
--start A --end B` says what that block calls; put every project function into
the node's `calls` list (line, name, `target` as `file:defline`, `status`, and
`callback: true` where it applies). That list is what gets drawn above each
call site and listed in the map — so from the very first draw, the user can
see which lines of their script hand off to their own code and which of those
have been looked at.

Show the block list with that information attached: block 2 runs
`prepare_panel()`, block 3 runs `run_ols()`, block 1 is just a toolbox read.
The user can then say where to start *and* how deep to go — some will want the
functions revised first, since that's where the action is. The classifier is a
starting point, not gospel: it reports methods on runtime objects
(`df.merge(...)`) without resolving them, so when a method call matters, ask
what the object is.

Once the block list is agreed, write the spec JSON and light up the display: in
marker mode, copy the pristine file to the scratch dir as `<file>.orig` —
every file the walkthrough will touch, each one backed up before its own first
draw, including a function's file the moment you branch into it, since the
end-of-session check reports "NO BACKUP … could not verify" and fails for any
file whose `.orig` is missing — then draw the first markers with the first
block of your order already `current`
(and its key line in `focus` if you know it); in card mode, generate and
deliver the side panel. Now the user can *see* the plan, not just read it.

### 4. Work one block — in separate steps, stopping after each

Take the first block and move through the steps below **one message at a
time**, ending each at a stop and waiting. The order matters: the user should
see the code before the test, the raw output before your reading of it, and
the functions underneath before being asked to sign off. (Opening the block is
its own message — step 3 ended by drawing the markers and naming it; this is
where you actually present it.)

- **Show the actual lines — in the display.** In marker mode, make sure the
  spec shows this block `current` with the key line in `focus` and run the
  walkmark redraw — it draws the markers *and* opens the file in the user's
  editor with the cursor sitting on the focus line. That jump, not a chat
  quote, is how you show the line; quote in chat only the one or two lines you
  most want to talk about. The file is the display — redraw *before* you
  narrate. Catching yourself pasting whole blocks into the chat means you've
  skipped the display. In card mode, run the test first (next bullet), then
  render the block's card with the real output inside. In plain mode, quote the
  block with line references. Say in a sentence what it's meant to do.
- **Pin each remark to its line.** Entries in the node's `reasoning` list take
  a `line`, and that is the normal case: the note is drawn as a comment above
  that line and the line lights up carrying the note beside it. Use the kind
  to say what sort of remark it is — `why` this line deserves attention,
  `test` what you ran against it, `saw` what came back (numbers, not
  verdicts), `read` what that means, `ask` for what only the user can settle,
  `fix` for what you changed. Write them as you think, not afterward, and keep
  each to a sentence: it has to read well sitting at the end of a line of
  code. An entry with no `line` falls back to a trail under the block banner —
  use that only for something genuinely about the whole block, like a question
  spanning several lines. When you move to the next block, replace these so
  the file shows the current thinking rather than accumulating.
- **Test how it works — for real.** Write a small, isolated test or demonstration
  that exercises just this block, run it in the terminal, and show the exact
  command and the raw output. The point is to reveal what the block *actually*
  does — the numbers it produces, the shape of its output, how it handles an edge
  input — not what it's assumed to do. Seeing the real output is what turns a
  guess into knowledge. If it's a language you can't run here, say so and trace
  it carefully by hand, clearly labeled as a hand-trace, not a run.

- **Say what this block hands off to** — in the same message that presents it,
  not a separate stop: "this line runs your `run_ols()`, defined in
  proj_utils.py:15; we haven't been inside it yet." A block's test output is
  only as trustworthy as the functions underneath it, so this is not a footnote
  — it sets up where the walkthrough is about to go.
- **Walk the functions it calls, one at a time.** For each unwalked project
  function in the block: say you're going in and stop for the go-ahead; if the
  user waves it off, mark that call `skipped` and move on. Otherwise branch —
  add a child node to the spec tree (id, the function's file and def lines from
  `calltree.py`, `called_from` = the call line in the parent), move `path` down
  to it, redraw. The markers move into the function's file, a `▸ branched into
  ...` stub stays at the call site, and the map shows the branch. That redraw
  arrives with your proposed split of the function into blocks, and stops there
  for the user to adjust it — unless the function is a single expression, in
  which case present it as one block and carry straight on. Then walk it
  exactly like any other node: its own blocks, its own steps, its own stops —
  and branches nest, so a helper called by the helper gets the same treatment.
  When its last block settles, set the node's status (`confirmed`, `revised`,
  or `finding`), update that call's status in the parent, move `path` back up,
  redraw, and tell the user in one line what the branch concluded ("run_ols
  confirmed — the constant column was the fix"). Stop there: the parent block's
  checkpoint is the next message, so the conclusion of a branch never arrives
  glued to a fresh question.
- **Toolboxes are boundaries, not branches.** Never walk a library's source.
  If a toolbox call is suspect, boundary-test it — a small known input, the
  expected output — and record the verdict in the spec's `toolboxes` list
  (`trusted`, or a short note), which the map displays. The user should always
  see which of a block's calls were checked and which were trusted.

If the test surfaces something the user should rule on, pin it as a **finding**
in the spec (amber in every mode) so it stays visible until they decide.

Keep the block small enough that one test settles it. If a block is too big to
reason about, split it further.

### 5. Ask: is this what you need?

Stop and put the question to the user directly: *does this block do what you
need?* — as a real choice, not prose they must answer by typing. In card mode
the card's reply buttons *are* the question; add at most one line of chat text.
In marker and plain modes, use the structured-question tool (AskUserQuestion)
when available — it renders as an arrow-key picker in Claude Code; where it
isn't, ask in chat text as a short numbered menu of the same choices — with
options
like "Looks right — next block", "Not quite — revise this", a contextual third
when there's a finding ("Why 13 rows dropped?"), and — whenever the block calls
a project function that hasn't been walked — "Branch into `<fn>()`", named
explicitly, one option per unvisited function. That option must be on offer
every time such a block is checkpointed; it is the user's standing invitation
to go where the action is, and it's how they discover going deeper is possible
at all. At the **first** checkpoint of an exercise, offer a branch even if this
particular block calls nothing — point it at the nearest unwalked project
function ("Skip ahead — branch into `build_features()`"), because the opening
block is often a plain data load and that first menu is where the user learns
the walkthrough can go deeper at all. Then honor their answer.

- **If yes** — good. Briefly note it's confirmed, mark the block `confirmed` in
  the spec, append one line to the spec's `journal` (node, block, verdict, and
  the one sentence worth remembering — the trail in the map is built from it,
  and it's what the final recap reads off), clear the block's `reasoning` so
  the next block's trail starts clean, and refresh the display. Then name the
  next block and stop — opening it is the next message, not this one. When the
  last block of a node checks out, the node is done; if it's a branch, climb
  back to the parent as described in step 4, and if it's the root, offer to
  pick another exercise (step 2) or wrap up.
- **If no** — don't rush to patch. Open a dialogue to find out what they actually
  need: What did they expect here? What should the output have been? Where does
  it diverge from their intent? The gap is often between what the code does and
  what the user *meant* — that's a conversation, not a lint rule. Once you both
  understand the target, revise the block (edit in place so they see the diff),
  re-run the same test to show it now does what they need, record the change as
  a `fix` step in the trail and a `journal` line, mark it `revised`, refresh the
  display, and confirm with them before moving on.

This checkpoint is the heart of the skill, and so is every smaller stop that
leads to it. It's not politeness — it's how the user stays in the loop, tests
alongside you, and steers. Never batch several blocks together, and don't
batch the steps within one either: presenting a block, testing it, reading the
result, and walking its functions are separate turns with the user's word
between them. When you have just been given a go-ahead, do the *one* thing it
authorized and stop again.

### 6. End when the user is happy — and leave the file clean

The session is over when the user is satisfied with the result — not when you've
run out of blocks to poke at. When they say it's good, stop. In marker mode,
strip the markers and verify against your backups that the files differ from
the originals *only* by the fixes you made together — single file:
`walkmark.py FILE --strip --check BACKUP`; tree session: `walkmark.py --strip
--spec spec.json --check-dir WT`, which sweeps every file the tree touched.
When fixes were made, strip, then diff and confirm every remaining change is
one you both agreed on. Offer to convert any unresolved findings into ordinary
`# TODO:` comments before stripping — their call.

Stripping removes the reasoning too, so save it first: `walkmark.py --strip
--spec spec.json --check-dir WT --export notes.md` writes the journal, each
node's trail, the findings, and the toolbox verdicts to a markdown file in one
pass. Offer it by default and let the user say where it goes — for research
code this record is often worth as much as the fixes, and it's the difference
between "we looked at this in July" and knowing exactly what was checked, what
was concluded, and what was left open. Close with a short recap of
the tree: which exercise, blocks, and branches you went through, what was
confirmed sound on each, which toolbox calls you boundary-tested, and what you
changed together. Leave them with a clear picture of where things stand, and
files with nothing in them they didn't choose.

The strip also writes this session into the ledger — stamped with the current
commit — so the next walkthrough of these files opens knowing what you two
settled today, and can tell whether the code has moved since. Say so as you
close, and mention that `$SK/walkmark.py --history <file>` shows it back any time.

If you changed anything and the project is in git, offer to commit the fixes,
with a message built from the journal rather than a generic one — the block
names and what each change was for, plus a line for anything left open. Offer
to include the exported notes file in that commit: the ledger stays on this
machine, the notes are what travel to a coauthor or a pull request.
`references/git-setup.md` has the shape of that commit and the boundaries —
ask before committing, never amend or rebase, never discard uncommitted work
to tidy up.

## Display mechanics

Both bundled scripts are stdlib-only Python and share one spec file. Line
numbers in the spec always refer to the original, marker-free file.

```json
{
  "file": "ar1_inflation.py",
  "exercise": "AR(1) persistence of inflation",
  "comment": "#",
  "blocks": [
    {"n": 1, "name": "load data", "start": 5, "end": 7, "status": "confirmed"},
    {"n": 2, "name": "build variables", "start": 9, "end": 12, "status": "current"}
  ],
  "focus": [{"line": 10, "note": "year-over-year transform"}],
  "findings": [{"line": 12, "note": "silently drops 13 of 48 rows (48 -> 35)"}]
}
```

Statuses: `pending`, `current`, `confirmed`, `finding`, `revised`. `comment` is
the language's comment leader (`#`, `//`, `--`, `%`), which also sets the marker
tag (`#~`, `//~`, `--~`, `%~`). A block under discussion stays `current` even
while it has open findings — the amber comes from the `findings` array; reserve
the `finding` status for a block you've moved past with its finding still open.
Keep focus and finding notes label-short — the script wraps long ones, but
detail belongs in the conversation, not the file.

The tree spec, which is what you'll actually write:

```json
{
  "exercise": "AR forecast", "comment": "#",
  "path": ["main", "build_features"],
  "toolboxes": [{"name": "pandas.read_csv", "status": "trusted"}],
  "journal": [{"node": "main", "block": 1, "name": "load",
               "verdict": "confirmed", "note": "60 rows, dates parsed, no NaNs"}],
  "tree": {
    "id": "main", "name": "run_forecast.py", "file": "run_forecast.py",
    "status": "current",
    "blocks": [{"n": 1, "name": "load", "start": 6, "end": 6, "status": "confirmed"},
               {"n": 2, "name": "features", "start": 7, "end": 7, "status": "current"}],
    "calls": [{"line": 7, "name": "build_features",
               "target": "helpers/features.py:10", "status": "current"}],
    "reasoning": [{"block": 2, "line": 7, "kind": "why",
                   "text": "the lag columns decide what the model can fit"}],
    "findings": [],
    "children": [
      {"id": "build_features", "name": "build_features()",
       "file": "helpers/features.py", "kind": "project",
       "called_from": {"line": 7}, "status": "current",
       "blocks": [{"n": 1, "name": "lag loop", "start": 13, "end": 14,
                   "status": "current"}],
       "calls": [], "reasoning": [], "findings": [], "children": []}
    ]
  }
}
```

Nodes are the main exercise and each function branched into; `path` marks where the walkthrough currently
stands. Every node carries its own `file`, `blocks`, `focus`, `findings`, and
`status`; child nodes add `kind: "project"` and `called_from` (the call line in
the parent's file), and a top-level `toolboxes` list records boundary verdicts.
`walkmark.py`'s docstring shows the exact shape. On redraw, the active node
gets full markers and the tree map in its file, each ancestor keeps a
`▸ branched into ...` stub at the call site, and every other tree file is kept
clean — so the session state is visible wherever the user looks. The tree is
also the record: each node's status is what was concluded there, and the recap
at the end reads straight off it.

### Marker mode (`scripts/walkmark.py`)

The scripts live in this skill's own folder, not in the user's project, and
your working directory is theirs. Set a variable once at the start of the
session and use it everywhere — every command below assumes it:

```
SK=~/.claude/skills/code-revision/scripts      # wherever this skill is installed
```

```
WT=/tmp/walkthrough-<name>                     # the session scratch dir
cp FILE $WT/$(echo FILE | tr / __).orig        # each file, before its first draw
                                               #   (flattened: pkg_a/util.py ->
                                               #    pkg_a__util.py.orig, so two
                                               #    files of the same name in
                                               #    different folders can't collide)
python $SK/walkmark.py FILE --spec $WT/spec.json   # flat spec: draw in FILE
python $SK/walkmark.py --spec $WT/spec.json        # tree spec: draw across all files
python $SK/walkmark.py FILE --strip --check $WT/FILE.orig    # strip one file, verify
python $SK/walkmark.py --strip --spec $WT/spec.json --check-dir $WT --export notes.md
                                               # strip tree, keep the thinking
python $SK/calltree.py FILE                        # inventory: every function it runs
python $SK/calltree.py FILE --start A --end B      # classify one block's calls
python $SK/walkmark.py --history [FILE]            # what was revised here before
python $SK/walkmark.py --git [FILE]                # is git ready to track staleness?
```

The history comes from `~/.walkmark/ledger.json`, which `walkmark.py` keeps on
its own: every draw touches the files involved, and the strip at the end of a
session appends the summary — exercise, blocks confirmed and revised (with the
line ranges they covered), each project function's fate, findings left open,
where the notes were exported, plus the git commit, branch, and whether the
tree was dirty, and a content hash as a fallback. That stamp is what makes
staleness detectable later: `--history` diffs the file against the recorded
commit and marks any confirmed block whose lines have since changed. It spans
sessions and projects, which is what lets step 1 open with "we went through
this on 12 July" instead of starting from zero. You never write to it by hand.

Two honest limits worth knowing before you lean on it. The ledger lives on this
machine, in the user's home directory — it is not committed to their repo and
doesn't travel to a colleague or a CI run; if they want it shared, the exported
notes file is the thing to commit, not the ledger. And the staleness check
compares against the commit recorded at the time: if that commit is unreachable
(history rewritten, branch deleted, shallow clone) the diff can't be computed
and the tool says only that the file changed.

Inventory mode prints a readable table you can show the user as-is (add
`--json` if you'd rather parse it); block mode always prints JSON, for filling
in the spec.

Two fields carry the thinking. `reasoning` is per node: entries with a `line`
are pinned to that line (comment above it, line highlighted, note rendered
beside the code by the extension); entries with only a `block` fall back to a
trail under the block banner. Kinds: `why`/`test`/`saw`/`read`/`ask`/`fix`/
`conclude`. Replace them as you move to the next block so the file shows
current thinking, not an ever-growing wall. `journal` is one list at the
spec root, appended to (never rewritten) at each checkpoint — node, block,
verdict, one sentence — and rendered in the map as "trail so far", so the
whole session's conclusions stay visible from any file the walkthrough
touches.

Keep each node's `calls` list current as the session moves — a function's
status goes `pending` → `current` when you branch in → `confirmed`/`revised`
when you climb back, and the annotations at its call sites follow. When the
user decides a function isn't worth opening, mark it `skipped` rather than
dropping it: "we chose not to look" is information, and the file should say
so.

Markers are whole comment lines only — a banner opening the current block, a
`▶ focus` line above the line under discussion, a `⚠ finding` line above
anything pending the user's ruling, and a status map at the bottom of the file.
The script is idempotent (each run redraws from the spec), the file still runs
with markers in, and stripping is deterministic. Discipline that keeps this
trustworthy: back up the file before the first draw; redraw only via the script,
never by hand-editing marker lines; never let markers into a commit; remember
markers shift on-screen line numbers below them, so when the user says "line 23"
they mean what they see — the spec speaks original numbering.

To move the walkthrough forward you edit ~5 lines of spec JSON and run one
command — the cost of the display doesn't grow with the size of their file.

#### Pointing at the line

Markers show state; pointing moves eyes — and `walkmark.py` does both in one
stroke: every `--spec` redraw computes the focus line's on-screen position
(corrected for the marker lines above it) and runs `code -g FILE:LINE` itself,
so the user's editor opens the file with the cursor sitting on the line, `▶`
marker just above. There is no separate pointing step to remember: run the
redraw, the editor moves. `--no-goto` suppresses the jump; `--editor cursor`
(or any CLI taking `-g file:line`) retargets it.

If the script prints that the `code` CLI is missing, relay the fix once
(VS Code: Cmd+Shift+P → "Shell Command: Install 'code' command in PATH") and
continue — markers still work, the editor just won't move on its own. If the
session exposes IDE tools (`mcp__ide__*` — names vary by version), an
open-file/selection tool is an even stronger pointer — use it in addition when
available. The rhythm the user should feel: the file opens, the cursor lands on
the line, and only then does your short question arrive in the chat.

Marker mode edits the user's file and runs small commands, so the session will
ask approval for the first edit and the `walkmark.py` command — invite the user
to allow them for the session so the rhythm stays fluid.

#### Color highlighting (optional VS Code extension)

Markers and the cursor jump work everywhere; for the full effect — the current
block washed blue, the commented line lit brighter *with its note rendered in
italics at the end of the line* (full text on hover), findings amber, lines
that call the user's own functions green, all echoed in the scrollbar — the
skill bundles a tiny companion extension at
`assets/walkmark-highlighter-0.2.0.vsix`. This is what makes the notes read as
margin annotations rather than inserted comment lines, so install it early
when the user is in VS Code. `walkmark.py` already feeds it:
every redraw publishes the on-screen line ranges to `~/.walkmark/state.json`,
the extension repaints from it live, and `--strip` clears the colors.

Once per session, check for it, and if absent offer — once, never insist — to
install it:

```
code --list-extensions | grep -qi walkmark || \
  code --install-extension <skill-dir>/assets/walkmark-highlighter-0.2.0.vsix
```

(`<skill-dir>` is this skill's own folder, e.g. `~/.claude/skills/code-revision`.)
After installing, the user reloads the VS Code window once (Cmd+Shift+P →
"Developer: Reload Window") before colors appear. Without the extension
everything else still works — markers, jumps — just without the color wash.

### Card mode (`references/card-template.md` + `scripts/render_panel.py`)

Read `references/card-template.md` before the first card. One card per block:
progress chips, the block with 2–3 dimmed context lines, accent highlight on the
line under discussion, amber on findings, the real test output, and
`sendPrompt` reply buttons. Generate the side panel with:

```
python $SK/render_panel.py FILE --spec spec.json --out panel.html [--scope exercise|full]
```

and deliver it rendered (SendUserFile with display "render", or equivalent).
Default `--scope exercise` collapses the rest of a large file into "… n lines …"
separators. Refresh the panel at meaningful moments only — exercise start, block
confirmed, revision applied — and never hand-write panel HTML: through the
script it costs ~zero tokens at any file size.

## How to run and revise

- **Actually run things.** The terminal is your instrument. Tests should be
  small and self-contained so they run fast and isolate the one block in
  question — a throwaway snippet, a focused `pytest`/`Rscript`/`node` call — not
  the whole pipeline. Test scripts live in the scratch dir but must import the
  user's code, so run them with the project on the path:
  `PYTHONPATH=$PWD python $WT/test_block2.py` — otherwise the first import of
  their package dies with `ModuleNotFoundError` and you'll waste a turn on it.
- **Edit in place, one fix at a time.** When you revise a block, change the real
  file so the diff shows exactly what moved, and mark the change with a brief
  `# FIX:` comment **at the end of the changed line, not on a line of its own**
  — the spec's line numbers refer to the original file, so inserting a line
  silently shifts every block below it and the markers start pointing at the
  wrong statements. If a fix genuinely must add or remove lines, say so, then
  re-derive the affected `start`/`end` values in the spec before the next draw.
  A revision the user can diff against their original is one they can trust.
  Fixes are real changes and use normal comments — never the `#~` tag, which
  marks ephemeral display lines that will be stripped.
- **Re-run after every fix.** A fix isn't done until you've watched the same test
  produce the output the user wanted. Show the before and the after.
- **Nothing destructive without asking** — no commands that delete data,
  overwrite files you shouldn't, hit production, or cost money. If a test would
  need that, describe it and ask instead.

## What to test for

You're checking whether each block does what it's meant to — both "is it correct"
and "is it what the user actually needs," which aren't the same thing.
`references/bug-patterns.md` is a categorized catalog of failure modes (general
plus language-specific: Python, R/Julia/Stata, SQL, JS/TS, shell) to draw test
ideas from — read it when you want to be systematic or you're in an unfamiliar
domain. The evergreen first suspects worth a test: boundaries and off-by-one;
missing/NA/null values flowing where presence is assumed; edge inputs (empty,
zero, negative, a single row, duplicates); silent type or unit conversions;
recycling/broadcasting surprises in array and stats code; and results that look
plausible but are subtly wrong (a sign flipped, a wrong column, a mislabeled
axis). For research code especially, a block that runs without error can still be
producing the wrong number — so test the *value*, not just that it executed.

Keep the signal high. If you test a block and it's genuinely fine, say so and
move on — "I ran it on an empty group and it handled it correctly" is a real,
useful result. Don't manufacture problems to look busy; a research assistant the
user trusts is one who tells them when a block is sound. The same goes for the
display: highlight one line because you're discussing it, amber a line because a
test flagged it — never decorate for effect.

## Tone

Talk like a capable colleague thinking out loud beside them, not a linter
reciting rule numbers. Assume the author knows their domain and made an ordinary
mistake. Narrate the "why I'm testing this" and the "here's what that output
means" as you go — that reasoning is as much the product as any fix. Curiosity
over judgment, and always one block at a time. The display does the pointing so
your words can do the thinking: with the lines already highlighted in front of
the user, your text can be short — what it does, what the test showed, what you
want their eyes on.

## Reference

- `references/bug-patterns.md` — categorized catalog of correctness failure
  modes (general + language-specific) to draw test ideas from. Read it for
  larger or unfamiliar code; you don't need it for a quick look at a short block.
- `references/card-template.md` — the chat-widget card skeleton and rules. Read
  it before rendering the first card of a card-mode session.
- `references/git-setup.md` — what git buys the walkthrough, what to offer in
  each repo state, the closing commit, and what never to touch. Read it when
  `--git` reports anything but a clean repo, or when fixes are ready to commit.
- `scripts/walkmark.py` — draw/move/strip in-file markers from the spec: block
  banners, the reasoning trail, call-site annotations, findings and the map;
  jumps the editor to the focus line, publishes highlight state, and exports
  the session's thinking to markdown with `--export`.
- `scripts/render_panel.py` — generate the side-panel HTML from the spec.
- `scripts/calltree.py` — inventory every function a script runs (recursively,
  including callbacks), or classify one block's calls: project function (with
  definition location — branchable), toolbox, builtin, or object method.
- `assets/walkmark-highlighter-0.2.0.vsix` — companion VS Code extension that
  paints block/focus/finding colors from walkmark's state file.
