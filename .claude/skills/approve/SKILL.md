---
name: approve
description: Approve a proposal in brain/inbox/ when its named approver asks, for example "approve K-0001". Sets it approved, moves it into the brain, marks the entry it replaces as replaced, updates brain/INDEX.md, then runs the citation check and rebuilds brain/waiting.md. Use only when the approver for that scope asks in their own session. Never on your own initiative.
---

# Approve

The second step of the change path in `AGENTS.md`. Only the approver for an entry's scope approves it, and only when they ask.

## Before you change anything

1. **Who is asking.** Read `git config user.name`. If it is empty, ask the person for their name as it appears on the owners list.
2. **Which proposal.** The person names it ("approve K-0001"), or asks for theirs ("approve mine"): then list their proposals and have them name each one. Open the file in `brain/inbox/`.
3. **Who approves it.** Find the approver on the owners list in `AGENTS.md` (the most specific row that matches the proposal's scope). The owners list wins if the proposal's `approver` field says otherwise.
4. **Refuse if it isn't theirs.** If the person asking isn't that approver, change nothing. Say who approves it, for example: "K-0001 is in payments refunds, so Nadia Brooks approves it. It stays in the inbox."
5. **Show it.** Show the proposal: the entry, the quoted words, the source, who decided it and where, and what it would replace (`supersedes`). Ask the approver to fix the wording, scope or review date if needed.
6. **Someone outside.** If `decided_by` is someone outside the brain (finance, legal), ask whether they checked with that person. Record it in `confirmed_by` as "<approver>, with <who they checked with>".
7. Wait for a clear yes.

## Approve

1. In the proposal, set `status: approved`, `confirmed_by` (the approver's name, plus who they checked with) and `confirmed_on` (today). Keep `proposed_on`, `source`, `decided_by` and `decided_where`.
2. Move the file out of the inbox to its folder: `brain/decisions/`, `brain/rules/`, `brain/clarifications/` or `brain/code-notes/`.
3. If it has `supersedes`, open that entry and set `status: replaced` and `replaced_by: <new id>`. Keep the old file. Nothing is deleted.
4. Update `brain/INDEX.md`: add a row for the new entry, and set the old entry's status to `replaced`.
5. Run `python scripts/brain_health.py --citations --waiting`. The citation check lists every file still citing a replaced or stopped entry, with its owner. The waiting file, `brain/waiting.md`, now puts each of those files on its owner's list.
6. Report: what was approved, what it replaced, each flagged file and whose list it went on, and that each owner sees it at their next session.

## If your team approves in pull requests

The person preparing the change runs the steps under "Approve" on a branch and opens a pull request. The approver's review is the approval, and nothing counts until it merges. CODEOWNERS can route the review (see `.github/CODEOWNERS.example`). After the merge, run step 5 on the main branch.

## Do not

- Approve anything the approver didn't name, or approve for someone else.
- Edit the flagged files. Nothing rewrites itself: each file's owner sees their list at their next session, you draft the changed lines then, and the owner approves them.
- Delete the replaced entry, or change its wording.
- Push, merge or send anything without the person's OK.
