# Finance questions and answers, 11 Nov 2026 (notes)

*This example is made up. It is the source C-0001 and the proposal K-0001 cite. Keep it as a guide to what a source looks like, then delete it.*

Attendees: Finance operations lead, Tech lead (payments), Product manager (refunds).

**Product manager:** Can a partial refund be issued after an invoice is closed?

**Finance operations lead:** Yes, for up to 90 days after closing. After that a credit note is needed.

**Product manager:** And where does the rounding happen on a refund?

**Tech lead:** The invoice service already rounds the GST on refunds, so the portal shouldn't touch it. I'd want to check the code before we write that down as fact.
