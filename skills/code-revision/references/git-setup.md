# Git and the walkthrough

Read this when `walkmark.py --git` reports something other than a clean repo,
or when the user asks what git buys them here. Everything below is optional —
the walkthrough runs fine without git — so present it as an offer, never a
prerequisite, and never run these commands without the user saying yes.

## What git actually buys

Three concrete things, worth naming when you make the offer:

1. **Stale-verdict detection.** Sessions are stamped with the commit they were
   done at. Weeks later `--history` diffs the file against that stamp and can
   say "block 2 was confirmed then, but its lines have changed since — that
   verdict is stale." Without a commit to compare against, the history can only
   report that the file changed *somewhere*.
2. **A clean diff of the fixes.** Starting from a clean tree means every change
   afterwards is one you two made together, so the user can review the whole
   session with `git diff` and revert any part of it.
3. **An undo.** A revision session edits real files. A commit beforehand is the
   difference between "let's put that back" being a one-liner and being a
   reconstruction.

## The four states, and what to offer in each

`python walkmark.py --git FILE` prints which one you're in and the exact
command; relay it in your own words rather than pasting the block verbatim.

**Clean repo.** Nothing to do. Say so — "your tree is clean, so everything from
here will show up as our diff" — and start.

**Dirty repo.** The user has uncommitted work. Two reasonable offers: commit it
first (`git add -A && git commit -m "wip before code revision"`) so the session
stands apart, or leave it and accept that their edits and yours will be mixed
in the same diff. Some people deliberately keep work uncommitted; ask, don't
assume. A third option worth naming when the session might touch a lot:
`git switch -c revision/2026-07-28` to keep it off their main line.

**No repo.** Offer `git init && git add -A && git commit -m "before revision"`
and be honest that it's a ten-second setup that only pays off later, when
someone wants to know whether a confirmed block still stands. If they decline,
proceed and don't raise it again.

**Repo with no commits.** Same as no repo — there's nothing to anchor to until
one commit exists.

## Closing the session

When the walkthrough ends and fixes were made, offer to commit them, with a
message built from the journal rather than a generic one:

```
git add -A && git commit -m "revise panel estimation

- prepare: demean treat/x with y, not y alone
- run_ols: add the constant column explicitly
- open: 30-day grid is not calendar months (see notes.md)"
```

Two things worth mentioning as you do it. The exported notes file travels with
the code and the ledger does not — `~/.walkmark/ledger.json` is local to this
machine — so if a coauthor should see what was checked, commit `notes.md`
alongside the fixes. And if the user works in pull requests, the notes file
pastes into a PR description almost unchanged; that is usually a better home
for it than a file in the repo root.

## Things not to do

Don't commit on the user's behalf without asking, don't amend or rebase
anything, don't touch other branches, and never run `git checkout`/`restore`
over uncommitted work to "clean up" — that destroys work the user may not have
meant to lose. If a fix goes wrong mid-session, the walkthrough's own backup
(`<file>.orig` in the scratch dir) is the safer way back.
