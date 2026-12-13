from cachekit.lru import TTLCache

class Clock:
    def __init__(self): self.t = 0.0
    def __call__(self): return self.t

def test_h_overwrite_refreshes_recency():
    c = TTLCache(2, 10, Clock()); c.put("a", 1); c.put("b", 2); c.put("a", 9); c.put("c", 3)
    assert c.get("a") == 9 and c.get("b") is None
def test_h_overwrite_refreshes_expiry():
    k = Clock(); c = TTLCache(2, 10, k); c.put("a", 1); k.t = 8; c.put("a", 2); k.t = 15; assert c.get("a") == 2
def test_h_expired_dropped_before_lru():
    k = Clock(); c = TTLCache(2, 100, k); c.put("a", 1); c.put("b", 2, ttl=1); k.t = 5; c.put("c", 3)
    assert c.get("a") == 1 and c.get("c") == 3
def test_h_expired_removed_from_storage():
    k = Clock(); c = TTLCache(5, 1, k); c.put("a", 1); k.t = 2; c.get("a"); assert "a" not in c._data
def test_h_hits_misses():
    k = Clock(); c = TTLCache(2, 10, k); c.put("a", 1); c.get("a"); c.get("x"); k.t = 10; c.get("a")
    assert (c.hits, c.misses) == (1, 2) and abs(c.hit_rate() - 1/3) < 1e-9
def test_h_capacity_bad():
    try: TTLCache(0, 1); assert False
    except ValueError: pass
def test_h_get_default(): assert TTLCache(1, 1, Clock()).get("zz", 7) == 7
