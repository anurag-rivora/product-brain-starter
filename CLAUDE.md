@AGENTS.md

## At the start of a session

Before anything else, show the person what's waiting on them: the "Waiting on" section the session-start hook printed, or, with no hook set up, their section of `brain/waiting.md` (their name as in `git config user.name`). Show the list and let them choose what to do. If nothing waits, say so in one line.

## At the end of a session

Before you finish, look back over the session for anything new: a decision, a rule, an answer to a question or a fact about the code. For each one:

1. If it isn't clear who decided it and where (a meeting, a thread, an email), ask.
2. Propose it to `brain/inbox/` with the `capture` skill, with its approver from the owners list in `AGENTS.md` and the entry it would replace.
3. Tell the person what you proposed and who approves it. Nothing changes until that person approves.
