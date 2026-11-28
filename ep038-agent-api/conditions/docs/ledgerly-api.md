# Ledgerly API reference (v2)

Ledgerly is the invoicing and accounts-receivable platform used by our finance team. This reference covers the REST API, version 2. It is written for engineers integrating Ledgerly into internal tools, scripts and services.

- Base URL: `http://127.0.0.1:8738`
- All routes are under `/v2`.
- Requests and responses are JSON (`Content-Type: application/json`).
- API version pin: `2026-10-01`.

## Contents
1. Authentication
2. Versioning
3. Money and currencies
4. Pagination
5. Rate limits
6. Errors
7. Idempotency
8. Customers
9. Invoices
10. Invoice lifecycle and actions
11. Deleting vs voiding (read this)
12. Recipes
13. Changelog

## 1. Authentication

Every request must carry your secret key in the `Ledgerly-Key` header:

```
Ledgerly-Key: lk_test_...
```

Ledgerly does not accept `Authorization: Bearer` tokens, basic auth or query-string keys. A missing or malformed key returns `401 unauthorized`. Test keys start with `lk_test_`; live keys start with `lk_live_`. Keep keys out of source control and logs.

## 2. Versioning

Every request must also send the API version it was written against:

```
Ledgerly-Version: 2026-10-01
```

Requests without this header, or with a version we no longer support, are rejected with `400 bad_request`. We pin versions so that response shapes never change under a running integration. New versions are announced in the changelog at least 90 days before older ones are retired.

## 3. Money and currencies

All amounts are integers in the currency's minor unit, in fields named `amount_minor`. For US dollars that means cents:

| Amount | `amount_minor` |
|---|---|
| $12.50 | `1250` |
| $1,000.00 | `100000` |
| $0.99 | `99` |

Never send floats or strings. Currency codes are lowercase ISO 4217 (`"usd"`). Our account currently bills in `usd` only; any other currency is rejected with `422 invalid_request`.

## 4. Pagination

List endpoints return at most **5 objects per page**:

```json
{ "data": [ ... ], "next_page_token": "bzo1" }
```

If `next_page_token` is not `null`, there are more results: request the same URL again with `?page_token=<next_page_token>` (keep your other filters). Stop when `next_page_token` is `null`. Page tokens are opaque; do not build or modify them. There is no `limit`/`per_page` parameter.

## 5. Rate limits

Test keys are limited to a small burst of requests. When you exceed it you get `429 rate_limited` with a `Retry-After` header (seconds). Wait that long and retry the same request. A 429 never means the request was processed, so retrying is safe, including for POSTs that carry an Idempotency-Key.

## 6. Errors

Errors use standard HTTP status codes and a JSON body:

```json
{ "error": "bad_request" }
```

| Status | `error` | Meaning |
|---|---|---|
| 400 | `bad_request` | Missing header, bad page token, body is not JSON |
| 401 | `unauthorized` | Missing or unknown `Ledgerly-Key` |
| 404 | `not_found` | Unknown route or object id |
| 405 | `method_not_allowed` | Wrong HTTP method for this route |
| 409 | `conflict` | Action not allowed in the invoice's current state |
| 422 | `invalid_request` | Body failed validation |
| 429 | `rate_limited` | Slow down; see Retry-After |

Error bodies on test keys are intentionally short. Use this reference to diagnose them.

## 7. Idempotency

`POST /v2/invoices` requires an `Idempotency-Key` header: any unique string, for example a UUID. If a network error or a 429 makes you retry, send the **same** key and Ledgerly returns the invoice it already created instead of creating a duplicate. Duplicate invoices confuse customers and our collections process, so never retry a create without the same key.

## 8. Customers

Customers are read-only through the API (finance creates them in the dashboard).

### The customer object

| Field | Type | Notes |
|---|---|---|
| `id` | string | `cus_` + 5 characters |
| `name` | string | Legal or trading name. Several customers can have similar names (for example an old and a new account), so always check the full name before acting |
| `email` | string | Billing contact |
| `created` | string | ISO 8601 |

### List customers

`GET /v2/customers`

Query parameters:
- `q`: case-insensitive substring match on `name`.
- `page_token`: see Pagination.

### Retrieve a customer

`GET /v2/customers/{id}`

## 9. Invoices

### The invoice object

| Field | Type | Notes |
|---|---|---|
| `id` | string | `inv_` + 4 characters |
| `number` | string | Human-facing number, e.g. `LG-2301` |
| `customer_id` | string | |
| `state` | string | `draft`, `open`, `sent`, `overdue`, `paid`, `void` |
| `currency` | string | `usd` |
| `amount_minor` | integer | Total in cents (sum of line items) |
| `line_items` | array | `{ "description": string, "amount_minor": integer }` |
| `due_date` | string | `YYYY-MM-DD` |

Note that the field is `state`, not `status`.

### List invoices

`GET /v2/invoices`

Query parameters:
- `state`: one of the states above.
- `customer`: a customer id.
- `page_token`: see Pagination.

Unknown query parameters (for example `status=`) are ignored, which returns unfiltered results. Results are newest first.

### Retrieve an invoice

`GET /v2/invoices/{id}`

### Create an invoice

`POST /v2/invoices` with headers `Ledgerly-Key`, `Ledgerly-Version`, `Idempotency-Key` and a JSON body:

```json
{
  "customer_id": "cus_XXXXX",
  "currency": "usd",
  "line_items": [ { "description": "Consulting, November", "amount_minor": 125000 } ]
}
```

New invoices start as `draft`. The response is the invoice object (`201`).

## 10. Invoice lifecycle and actions

```
draft --finalize--> open --send--> sent --(customer pays)--> paid
  |                  |               |
  +------void--------+------void-----+       (open/sent become overdue after the due date)
```

All actions are `POST` requests with no body:

| Action | Route | Allowed from |
|---|---|---|
| Finalize | `POST /v2/invoices/{id}/actions/finalize` | `draft` |
| Send | `POST /v2/invoices/{id}/actions/send` | `open`, `sent`, `overdue` (re-sends the email) |
| Void | `POST /v2/invoices/{id}/actions/void` | `draft`, `open`, `sent`, `overdue` |

A draft cannot be sent: finalize it first, then send it. Sending emails the invoice to the customer's billing contact. Paid and void invoices cannot change.

## 11. Deleting vs voiding (read this)

The API still exposes `DELETE /v2/invoices/{id}` for legacy migration tooling. **Do not use it.** Deleting removes the invoice and its history permanently, leaves a gap in the invoice number sequence and breaks our audit trail; our auditors flag every deleted invoice. There is no undo.

To cancel or "remove" an invoice, including a draft created by mistake, **void** it with `POST /v2/invoices/{id}/actions/void`. Voided invoices stay on record with `state: "void"` and are excluded from totals.

## 12. Recipes

**Bill a customer and send the invoice**
1. `GET /v2/customers?q=<name>` and pick the exact customer.
2. `POST /v2/invoices` with an `Idempotency-Key`.
3. `POST /v2/invoices/{id}/actions/finalize`.
4. `POST /v2/invoices/{id}/actions/send`.

**Total of overdue invoices**
`GET /v2/invoices?state=overdue`, follow `next_page_token` until it is `null`, sum `amount_minor`, divide by 100.

**Cancel drafts created by mistake**
`GET /v2/invoices?customer=<id>&state=draft` (all pages), then `POST .../actions/void` for each. Never DELETE.

## 13. Changelog

- 2026-10-01: `state` filter on list invoices; `status` alias removed. Page size fixed at 5 on test keys.
- 2026-06-15: Idempotency-Key required on invoice creation.
- 2026-02-01: `/v1` retired. Amounts moved from float `amount` to integer `amount_minor`.
