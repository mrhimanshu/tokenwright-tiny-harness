from cachekit.lru import TTLCache

class Clock:
    def __init__(self): self.t = 0.0
    def __call__(self): return self.t

def test_basic():
    c = TTLCache(2, 10, Clock()); c.put("a", 1); assert c.get("a") == 1
def test_lru_eviction():
    c = TTLCache(2, 10, Clock()); c.put("a", 1); c.put("b", 2); c.get("a"); c.put("c", 3)
    assert c.get("b") is None and c.get("a") == 1 and c.get("c") == 3
def test_expiry_at_boundary():
    k = Clock(); c = TTLCache(2, 10, k); c.put("a", 1); k.t = 10.0; assert c.get("a") is None
def test_len_ignores_expired():
    k = Clock(); c = TTLCache(3, 5, k); c.put("a", 1); c.put("b", 2, ttl=20); k.t = 6; assert len(c) == 1
def test_hit_rate_empty():
    assert TTLCache(1, 1, Clock()).hit_rate() == 0.0
