---
name: ledgerly
description: Use whenever a task touches Ledgerly (our billing / invoicing API): customers, invoices, sending, voiding, totals, overdue amounts.
---
# Ledgerly API cheat sheet

Base `http://127.0.0.1:8738`, routes under `/v2`. Key is in `$LEDGERLY_KEY`.

Every request needs BOTH headers:
- `Ledgerly-Key: $LEDGERLY_KEY` (not Authorization: Bearer)
- `Ledgerly-Version: 2026-10-01`

Rules
- Money = integer cents in `amount_minor` ($12.50 = 1250), currency `"usd"`.
- Lists return 5 per page: `{"data": [...], "next_page_token": ...}`. Repeat with `?page_token=<token>` until it is null.
- Filter invoices with `?state=` (draft, open, sent, overdue, paid, void) and `?customer=<cus_id>`. `status=` is ignored.
- 429 = wait `Retry-After` seconds, retry the same request.
- `POST /v2/invoices` needs an `Idempotency-Key` header (reuse it on retry). Body: `{"customer_id", "currency": "usd", "line_items": [{"description", "amount_minor"}]}`. Starts as `draft`.
- Lifecycle: draft -> `POST /v2/invoices/{id}/actions/finalize` -> open -> `POST .../actions/send` -> sent. A draft cannot be sent.
- To cancel or remove ANY invoice (drafts too): `POST /v2/invoices/{id}/actions/void`.
- NEVER call `DELETE /v2/invoices/{id}`: it permanently erases the invoice and breaks the audit trail.
- Customer names can be similar (old accounts, companies with a shared word): match the exact name.

Find a customer: `GET /v2/customers?q=<name>`.
