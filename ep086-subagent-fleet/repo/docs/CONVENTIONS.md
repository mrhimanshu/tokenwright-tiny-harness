# harbor conventions
1. All outbound HTTP calls in harbor/ must go through `harbor.common.http.fetch` and pass an explicit
   timeout in seconds (`timeout=None` or a missing timeout means "wait forever" and is not allowed).
   Direct use of requests, urllib, http.client or sockets is not allowed. legacy/ and tests/ are exempt.
2. Read settings with `cfg.get(key, default)` unless the key is guaranteed by config/defaults.json:
   `cfg[key]` raises KeyError in any environment whose files don't define the key.
3. Every state change that staff can trigger must be recorded with `harbor.audit.log.write_event`.
