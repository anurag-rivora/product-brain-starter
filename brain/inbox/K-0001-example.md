---
id: K-0001
type: code-note
title: Refund totals are rounded in the invoice service, not the portal
status: proposed          # proposed | approved | replaced | stopped
proposed_on: 2026-11-11
scope: {product: payments, area: refunds}
approver: "Nadia Brooks"  # from the owners list in AGENTS.md, by scope
decided_by: "Tech lead (payments)"
decided_where: "Finance questions and answers, 11 Nov 2026"
supersedes:               # the approved entry this would replace, if any
confirmed_by:
confirmed_on:
source: sources/2026-11-11-finance-qa.md
review_by: 2027-03-01
---

# Refund totals are rounded in the invoice service, not the portal

**Note.** The portal sends refund amounts in cents. The invoice service rounds the tax portion. Do not round again in the portal.

**Where to look first.** The invoice service's refund calculation, then the portal's refund form.

**Source line.** "The invoice service already rounds the GST on refunds, so the portal shouldn't touch it." (sources/2026-11-11-finance-qa.md)

**Approver.** Nadia Brooks, the approver for payments refunds in the owners list. The payments tech lead said it and wanted to check the code first, so Nadia checks with the tech lead and records who confirmed it.

**Status.** Proposed by an assistant, so it waits here in the inbox. Would replace nothing. When Nadia says "approve K-0001" in a session, the `approve` skill moves it to `brain/code-notes/` and adds it to `brain/INDEX.md`. Until then, nothing relies on it.

*This example is made up. Keep it as a guide, then delete it.*
