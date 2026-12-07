---
name: brain-health
description: Check the health of the product brain, run the citation check, rebuild brain/waiting.md (what's waiting on whom) or show one person what's waiting on them. Use for the weekly review, after an approval, or when someone says "how healthy is the brain", "run brain health" or "what's waiting on me".
---

# Brain health

## Which run

| When | Run | What it does |
|---|---|---|
| Weekly, the backstop | `python scripts/brain_health.py`, then `python scripts/brain_health.py --waiting` | The full report below, then the waiting file rebuilt for everyone |
| After an approval (the `approve` skill runs it) | `python scripts/brain_health.py --citations --waiting` | Lists every file still citing a replaced or stopped entry, with its owner, and puts each on that owner's list |
| "What's waiting on me?" | `python scripts/brain_health.py --me` | Prints the person's own section (from `git config user.name`). The session-start hook runs the same |

Run from the repo root. If Python is not available, do the checks by hand from the front matter, and read `brain/waiting.md` for the lists.

## The six checks in the full report

1. Open questions and how long each has waited.
2. Entries with no confirmer or owner.
3. Approved entries past `review_by` (or, with no `review_by`, confirmed more than 90 days ago).
4. Replaced or stopped entries still cited elsewhere in the repo. Left out: `sources/`, because sources are never edited, and the README files and skills, which use IDs only as examples.
5. Inbox proposals older than 14 days.
6. Entries scoped to "all".

Print a short report: one line per check with the count, then the IDs behind any non-zero count and one suggested action each.

## What's waiting on whom

`brain/waiting.md` groups everything by person:

- **Proposals to approve**, by approver: the owners list in `AGENTS.md`, by scope.
- **Files to update**, by owner: the `owner:` line in the feature's brief, or the entry's approver for files in `brain/`.
- **Open questions**, by the owner named on each.
- **Entries past review**, by approver.

Anything with no owner goes under "No owner found". Suggest adding a row to the owners list or an `owner:` line to the brief.

## Suggested actions

- Open questions: assign an owner and a date.
- No confirmer or owner: the area's approver confirms it or stops it.
- Past review: the approver re-confirms, replaces or stops it.
- Cited but replaced or stopped: it's on the file owner's list. In their next session, draft the changed lines for them to approve.
- Old proposals: the approver approves, changes or rejects them.
- Scoped to "all": narrow the scope, unless it truly applies everywhere.

## Do not

- Fix anything. Do not approve, move or delete entries, or edit the flagged files. A person decides. The only file these runs write is `brain/waiting.md`.
