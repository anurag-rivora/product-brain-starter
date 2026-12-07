# Inbox

Proposals from the AI land here. Nothing in this folder counts until its approver approves it: the work keeps using the approved entries.

## How a proposal lands

1. Someone tells the AI in a session, flags a chat message, forwards an email or puts a transcript or note into `sources/`.
2. The `capture` skill reads it with `brain/INDEX.md`. If it isn't clear who decided it and where, it asks. At the end of a session, Claude does this unasked (see `CLAUDE.md`).
3. It writes one file per proposed entry here, named like `D-0002-short-title.md`, with `status: proposed` and a `proposed_on` date. Each quotes the words it came from, links the source, gives the scope and says which approved entry it would replace (`supersedes`).
4. It names the approver from the owners list in `AGENTS.md`, by scope. Someone outside the brain who made the call (finance, legal) is kept separately, as `decided_by`.

## How a proposal gets approved

1. The approver's next session starts by showing what's waiting on them.
2. They approve it in their own session ("approve D-0002", the `approve` skill), or by approving the pull request if your team reviews in GitHub. If someone outside made the call, they check with that person first and record who confirmed it, for example "Nadia Brooks, with the Head of Finance".
3. The entry is set to `approved` with `confirmed_by` and `confirmed_on`, and moves to its folder (`brain/decisions/`, `brain/rules/`, `brain/clarifications/` or `brain/code-notes/`) with a row in `brain/INDEX.md`. The entry it replaces is kept and marked `replaced`.
4. The citation check runs straight away. Every file still citing the replaced entry goes on its owner's list in `brain/waiting.md`. Nothing rewrites itself: each owner approves the changed lines.

Only the approver for that scope can approve. The `approve` skill refuses anyone else and says who it is.

A proposal nobody has touched in 14 days is reported by the weekly health check. The approver approves it, changes it or rejects it.
