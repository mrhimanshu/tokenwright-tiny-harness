# logs
`access.log` is a web server log: `<timestamp> <ip> "GET <path>" <status> <latency> sid=<session>`.
Timestamps are ISO 8601 (Z or an offset). Latency is written either in ms (`123ms`) or seconds (`0.123s`).
A few lines are truncated garbage: skip them.

Write `answer.json` with exactly these keys:
- `top_5xx_ips`: the 3 IPs with the most responses with status >= 500, most first (ties: lower IP string first).
- `p95_api_ms`: the nearest-rank 95th percentile latency, in whole ms, of requests whose path starts with `/api/` and status < 500.
- `multi_day_sessions`: how many session ids have requests on 2 or more different UTC calendar dates.

`python3 run_tests.py` checks it.
