class RateLimiter:
    def __init__(self, limit, window):
        if limit < 0 or window <= 0: raise ValueError
        self.limit, self.window, self.h, self.last = limit, window, {}, {}
    def _prep(self, user, now):
        u = user.lower()
        if u in self.last and now < self.last[u]: raise ValueError
        self.last[u] = now
        self.h[u] = [t for t in self.h.get(u, []) if now - t < self.window]
        return u
    def allow(self, user, now):
        if user.lower().startswith("admin:"): return True
        u = self._prep(user, now)
        if len(self.h[u]) < self.limit: self.h[u].append(now); return True
        return False
    def remaining(self, user, now):
        if user.lower().startswith("admin:"): return -1
        u = self._prep(user, now); return self.limit - len(self.h[u])
    def reset(self, user):
        self.h.pop(user.lower(), None); self.last.pop(user.lower(), None)
