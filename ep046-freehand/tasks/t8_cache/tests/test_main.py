import threading
from cachekit import TTLCache


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def mk(cap=3, ttl=10):
    c, log = Clock(), []
    return TTLCache(cap, ttl, clock=c, on_evict=lambda k, v, r: log.append((k, v, r))), c, log


def test_basic_get_set():
    k, c, log = mk()
    k.set("a", 1)
    assert k.get("a") == 1 and k.get("zz", 5) == 5
    assert k.stats() == {"hits": 1, "misses": 1, "evictions": 0}


def test_lru_order_and_get_refreshes():
    k, c, log = mk()
    for x in "abc":
        k.set(x, x.upper())
    k.get("a")
    k.set("d", "D")
    assert log == [("b", "B", "capacity")]
    assert "a" in k and "b" not in k


def test_contains_does_not_touch_recency():
    k, c, log = mk()
    for x in "abc":
        k.set(x, 0)
    assert "a" in k
    k.set("d", 0)
    assert log[0][0] == "a"


def test_expiry_boundary():
    k, c, log = mk(ttl=10)
    k.set("a", 1)
    c.t += 9.999
    assert k.get("a") == 1
    c.t += 0.001
    assert k.get("a") is None
    assert log == [("a", 1, "expired")]
    assert k.stats() == {"hits": 1, "misses": 1, "evictions": 1}


def test_len_counts_live_without_evicting():
    k, c, log = mk(ttl=10)
    k.set("a", 1); k.set("b", 2, ttl=100)
    c.t += 50
    assert len(k) == 1 and log == []


def test_expired_dropped_before_lru():
    k, c, log = mk(cap=3, ttl=10)
    k.set("a", 1, ttl=100); k.set("b", 2, ttl=5); k.set("c", 3, ttl=5)
    c.t += 6
    k.get("a")
    k.set("d", 4)
    assert log == [("b", 2, "expired"), ("c", 3, "expired")]
    assert len(k) == 2


def test_no_expiry_sweep_when_under_capacity():
    k, c, log = mk(cap=3, ttl=5)
    k.set("a", 1)
    c.t += 6
    k.set("b", 2)
    assert log == []


def test_replace_refreshes():
    k, c, log = mk(cap=2, ttl=10)
    k.set("a", 1); k.set("b", 2)
    c.t += 8
    k.set("a", 11)
    c.t += 5
    assert k.get("a") == 11 and k.get("b") is None
    k.set("c", 3); k.set("e", 5)
    assert ("a", 11, "capacity") in log


def test_delete():
    k, c, log = mk(ttl=10)
    k.set("a", 1)
    assert k.delete("a") is True and k.delete("a") is False
    k.set("b", 1); c.t += 20
    assert k.delete("b") is False
    assert [e for e in log if e[2] == "capacity"] == []


def test_threads():
    k = TTLCache(50, 1000)
    def work(n):
        for i in range(2000):
            k.set((n, i % 80), i); k.get((n, (i * 7) % 80)); len(k)
    ts = [threading.Thread(target=work, args=(n,)) for n in range(8)]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert len(k) == 50
    s = k.stats()
    assert s["hits"] + s["misses"] == 16000
