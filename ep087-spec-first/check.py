"""usage: python -I check.py <task> <module.py>  -> prints JSON {passed, total, fails:[ids]}
One hidden test per requirement in the request."""
import importlib.util, json, sys, signal

def load(path):
    spec = importlib.util.spec_from_file_location("sol", path)
    m = importlib.util.module_from_spec(spec); sys.modules["sol"] = m; spec.loader.exec_module(m); return m

def raises(f, *a, **k):
    try: f(*a, **k)
    except ValueError: return True
    except Exception: return False
    return False

# ---------------- invoice ----------------
def t_invoice(m):
    C = m.checkout
    L = lambda s, q, p: {"sku": s, "qty": q, "unit_pence": p}
    def keys(d): return {k: d[k] for k in ("subtotal", "discount", "shipping", "vat", "total")}
    T = {}
    # R1 basic dict + integer pence, GB vat, shipping under 5000
    T["R1_basic"] = lambda: keys(C([L("A", 2, 1000)])) == dict(subtotal=2000, discount=0, shipping=499, vat=500, total=2999) and all(type(v) is int for v in keys(C([L("A", 2, 1000)])).values())
    T["R2_ignore_qty_le0"] = lambda: keys(C([L("A", 1, 6000), L("B", 0, 999), L("C", -2, 500)])) == dict(subtotal=6000, discount=0, shipping=0, vat=1200, total=7200)
    # R3 merge same sku before bulk: 6 + 4 of A at 100 -> 10 units -> 5% of 1000 = 50
    T["R3_merge_sku"] = lambda: C([L("A", 6, 100), L("A", 4, 100)])["discount"] == 50
    # R4 bulk round down: 11 x 99 = 1089, 5% = 54.45 -> 54
    T["R4_bulk_round_down"] = lambda: C([L("A", 11, 99)])["discount"] == 54 and C([L("A", 9, 99)])["discount"] == 0
    # R5 SAVE10 after bulk, rounded down: 10 x 1001 = 10010, bulk 500 (500.5->500), goods 9510, 10% = 951 -> discount 1451
    T["R5_save10_after_bulk"] = lambda: C([L("A", 10, 1001)], "SAVE10")["discount"] == 1451
    T["R6_save10_cap"] = lambda: C([L("A", 1, 50000)], "SAVE10")["discount"] == 2000
    T["R7_freeship"] = lambda: C([L("A", 1, 1000)], "FREESHIP")["shipping"] == 0 and C([L("A", 1, 1000)], "FREESHIP")["total"] == 1200
    T["R8_coupon_case_space"] = lambda: C([L("A", 1, 10000)], "  save10 ")["discount"] == 1000 and C([L("A", 1, 1000)], " FreeShip")["shipping"] == 0
    T["R9_unknown_coupon"] = lambda: raises(C, [L("A", 1, 1000)], "SAVE20") and C([L("A", 1, 1000)], None)["total"] == 1799 and C([L("A", 1, 1000)], "")["total"] == 1799
    # R10 shipping threshold on goods AFTER discounts: 5200 - SAVE10 520 = 4680 < 5000 -> 499
    T["R10_ship_after_discount"] = lambda: C([L("A", 1, 5200)], "SAVE10")["shipping"] == 499 and C([L("A", 1, 5000)])["shipping"] == 0
    T["R11_empty_order"] = lambda: keys(C([])) == dict(subtotal=0, discount=0, shipping=0, vat=0, total=0) and keys(C([L("A", 0, 100)])) == dict(subtotal=0, discount=0, shipping=0, vat=0, total=0)
    # R12 non-GB no VAT, vat on goods+shipping half up: 1 x 1001 + 499 = 1500 -> 300 ; 1 x 1003 + 499 = 1502 -> 300.4 -> 300; 1 x 1004+499=1503 -> 300.6 -> 301; half: 1 x 2001 goods... 2001+499=2500 -> 500; need .5: 1 x 4503 + 499 = 5002 -> 1000.4; use 4504+499=5003->1000.6; half: x + 499 = 5k+2.5 impossible (20% of int has .0,.2,.4,.6,.8)
    T["R12_vat_country_rounding"] = lambda: C([L("A", 1, 1004)])["vat"] == 301 and C([L("A", 1, 1004)], country="FR")["vat"] == 0 and C([L("A", 1, 1004)], country="FR")["total"] == 1503
    return T

# ---------------- ratelimit ----------------
def t_ratelimit(m):
    R = m.RateLimiter; T = {}
    def r1():
        r = R(2, 10); return [r.allow("u", 0), r.allow("u", 1), r.allow("u", 2)] == [True, True, False]
    T["R1_basic_limit"] = r1
    def r2():
        r = R(1, 10); return r.allow("u", 0) and not r.allow("u", 9.99) and r.allow("u", 10)
    T["R2_sliding_exact_expiry"] = r2
    def r3():
        r = R(1, 10); return r.allow("a", 0) and r.allow("b", 0) and not r.allow("a", 1)
    T["R3_per_user"] = r3
    def r4():
        r = R(1, 10); r.allow("u", 0)
        for t in range(1, 10): r.allow("u", t)  # all denied; must not extend
        return r.allow("u", 10.0)
    T["R4_denied_not_counted"] = r4
    def r5():
        r = R(1, 10); return r.allow("Bob", 0) and not r.allow("bob", 1) and not r.allow("BOB", 2)
    T["R5_case_insensitive"] = r5
    def r6():
        r = R(1, 10); ok = all(r.allow("admin:root", t) for t in range(20)); return ok and r.remaining("admin:root", 20) == -1
    T["R6_admin_unlimited"] = r6
    def r7():
        r = R(3, 10); r.allow("u", 0); r.allow("u", 1); return r.remaining("u", 2) == 1 and r.remaining("u", 10) == 2 and r.remaining("new", 0) == 3
    T["R7_remaining"] = r7
    def r8():
        r = R(1, 10); r.allow("u", 0); r.reset("u"); return r.allow("u", 1)
    T["R8_reset"] = r8
    def r9():
        r = R(5, 10); r.allow("u", 5)
        return raises(r.allow, "u", 4)
    T["R9_time_backwards"] = r9
    def r10():
        r = R(0, 10); return (not r.allow("u", 0)) and r.allow("admin:x", 0)
    T["R10_limit_zero"] = r10
    T["R11_ctor_validation"] = lambda: raises(R, -1, 10) and raises(R, 1, 0) and raises(R, 1, -5)
    return T

# ---------------- duration ----------------
def t_duration(m):
    P, F = m.parse_duration, m.format_duration; T = {}
    T["R1_compact_units"] = lambda: P("1h30m") == 5400 and P("90s") == 90 and P("2d") == 172800 and P("1w") == 604800
    T["R2_spaces_case"] = lambda: P("1h 30m") == 5400 and P("1H30M") == 5400
    T["R3_decimals_round"] = lambda: P("1.5h") == 5400 and P("0.5s") == 1 and P("1.4s") == 1
    T["R4_clock_mmss"] = lambda: P("1:30") == 90
    T["R5_clock_hhmmss"] = lambda: P("1:02:03") == 3723
    T["R6_bare_number_minutes"] = lambda: P("45") == 2700
    T["R7_long_words"] = lambda: P("2 hours 5 minutes") == 7500 and P("1 day") == 86400 and P("3 mins") == 180 and P("10 secs") == 10 and P("1 week") == 604800
    T["R8_invalid"] = lambda: raises(P, "") and raises(P, "-5m") and raises(P, "abc") and raises(P, "5x")
    T["R9_max_30_days"] = lambda: raises(P, "31d") and P("30d") == 2592000 and raises(P, "5w")
    T["R10_format_basic"] = lambda: F(5400) == "1h 30m" and F(172805) == "2d 5s"
    T["R11_format_no_weeks"] = lambda: F(8 * 86400) == "8d"
    T["R12_format_zero"] = lambda: F(0) == "0s"
    return T

# ---------------- slug ----------------
def t_slug(m):
    S = m.slugify; T = {}
    T["R1_lower_hyphen"] = lambda: S("Hello World") == "hello-world"
    T["R2_accents"] = lambda: S("Café Über") == "cafe-uber"
    T["R3_eszett"] = lambda: S("Straße") == "strasse"
    T["R4_ampersand"] = lambda: S("Tom & Jerry") == "tom-and-jerry"
    T["R5_apostrophe"] = lambda: S("Don't Panic") == "dont-panic"
    T["R6_collapse_trim"] = lambda: S("  --Hello,,, World!!  ") == "hello-world"
    T["R7_cut_at_word"] = lambda: S("The quick brown fox jumps over the lazy dog repeatedly") == "the-quick-brown-fox-jumps-over-the-lazy-dog"
    T["R8_hard_cut_long_word"] = lambda: S("a" * 60 + " b") == "a" * 50
    T["R9_untitled"] = lambda: S("!!!") == "untitled" and S("") == "untitled"
    T["R10_unique_suffix"] = lambda: S("Hello", {"hello"}) == "hello-2" and S("Hello", ["hello", "hello-2"]) == "hello-3"
    T["R11_suffix_beyond_50"] = lambda: (lambda base: S("x" * 50, {base}) == base + "-2")("x" * 50)
    T["R12_digits"] = lambda: S("Top 10 Tips 2026") == "top-10-tips-2026"
    return T

# ---------------- leaderboard ----------------
def t_leaderboard(m):
    LB = m.leaderboard; T = {}
    def subs3(name, pts, t0): return [(name, p, t0 + i) for i, p in enumerate(pts)]
    def pp(r): return [(d["rank"], d["player"], d["points"]) for d in r]
    T["R1_best_not_sum"] = lambda: pp(LB(subs3("A", [10, 50, 20], 0) + subs3("B", [40, 40, 40], 10))) == [(1, "A", 50), (2, "B", 40)]
    T["R2_case_merge_first_spelling"] = lambda: pp(LB([("ann", 5, 3), ("Ann", 9, 1), ("ANN", 7, 2)])) == [(1, "Ann", 9)]
    T["R3_drop_negative"] = lambda: pp(LB(subs3("A", [5, -100, 6], 0) + [("A", 1, 9)])) == [(1, "A", 6)] and LB([("B", 5, 0), ("B", -1, 1), ("B", 7, 2)]) == []
    T["R4_min_3_submissions"] = lambda: pp(LB([("A", 99, 0), ("A", 98, 1)] + subs3("B", [1, 2, 3], 5))) == [(1, "B", 3)]
    T["R5_banned_case"] = lambda: pp(LB(subs3("Cheat", [100] * 3, 0) + subs3("B", [1] * 3, 5), banned={"cheat"})) == [(1, "B", 1)]
    T["R6_sort_desc"] = lambda: [d["player"] for d in LB(subs3("A", [1] * 3, 0) + subs3("B", [3] * 3, 0) + subs3("C", [2] * 3, 0))] == ["B", "C", "A"]
    # tie: both best 50; Y reached 50 at t=3, X at t=7 -> Y first
    T["R7_tie_earliest"] = lambda: [d["player"] for d in LB([("X", 50, 7), ("X", 1, 0), ("X", 1, 1), ("Y", 50, 3), ("Y", 1, 8), ("Y", 1, 9)])] == ["Y", "X"]
    T["R8_competition_rank"] = lambda: [d["rank"] for d in LB(subs3("A", [9] * 3, 0) + subs3("B", [5] * 3, 10) + subs3("C", [5] * 3, 20) + subs3("D", [1] * 3, 30))] == [1, 2, 2, 4]
    T["R9_top_default_10"] = lambda: len(LB(sum((subs3(f"P{i}", [i] * 3, i * 10) for i in range(15)), []))) == 10 and len(LB(sum((subs3(f"P{i}", [i] * 3, i * 10) for i in range(15)), []), top=3)) == 3
    T["R10_dict_shape"] = lambda: (lambda r: isinstance(r, list) and set(r[0]) >= {"rank", "player", "points"})(LB(subs3("A", [1] * 3, 0)))
    return T

# ---------------- splitbill ----------------
def t_splitbill(m):
    B = m.split_bill; T = {}
    T["R1_equal_split"] = lambda: B(900, ["a", "b", "c"]) == {"a": 300, "b": 300, "c": 300}
    # tip 12.5% of 1004 = 125.5 -> 126 -> 1130
    T["R2_tip_half_up"] = lambda: sum(B(1004, ["a", "b"], tip_percent=12.5).values()) == 1130 and sum(B(1000, ["a"], tip_percent=10).values()) == 1100
    T["R3_weights"] = lambda: B(900, ["a", "b"], {"a": 2, "b": 1}) == {"a": 600, "b": 300}
    T["R4_zero_weight"] = lambda: B(1000, ["a", "b"], {"a": 1, "b": 0}) == {"a": 1000, "b": 0}
    T["R5_sum_exact"] = lambda: all(sum(B(t, ["a", "b", "c"], {"a": 1, "b": 3, "c": 7}, tip_percent=tp).values()) == t + int(t * tp / 100 + 0.5) for t in (1001, 997, 12345) for tp in (0, 15))
    # leftovers: 1000 among weights a1 b1 c1 -> 333 each, 1 left -> a (order)
    T["R6_leftover_order"] = lambda: B(1000, ["a", "b", "c"]) == {"a": 334, "b": 333, "c": 333} and B(1001, ["c", "a", "b"]) == {"c": 334, "a": 334, "b": 333}
    # biggest weight first: 1001 with a1 b2 -> a 333.67->333, b 667.33->667, left 1 -> b (biggest weight) though a has bigger fraction
    T["R7_leftover_biggest_weight"] = lambda: B(1001, ["a", "b"], {"a": 1, "b": 2}) == {"a": 333, "b": 668}
    T["R8_unique_names"] = lambda: raises(B, 100, ["a", "a"])
    T["R9_bad_inputs"] = lambda: raises(B, 100, []) and raises(B, -1, ["a"]) and raises(B, 100, ["a"], tip_percent=-5)
    T["R10_all_zero_weights"] = lambda: raises(B, 100, ["a", "b"], {"a": 0, "b": 0})
    return T

# ---------------- parking (hard) ----------------
def t_parking(m):
    from datetime import datetime as D, timedelta as TD
    P = m.parking_fee; T = {}
    mon = D(2026, 12, 21, 9, 0)  # Monday
    sat = D(2026, 12, 26, 9, 0)  # Saturday
    def f(mins, **k): return P(mon, mon + TD(minutes=mins), **k)
    T["R1_exit_before_entry"] = lambda: raises(P, mon, mon - TD(minutes=1))
    T["R2_grace_15"] = lambda: f(15) == 0 and P(mon, mon + TD(minutes=15, seconds=1)) == 250
    T["R3_started_hour"] = lambda: f(61) == 500 and f(60) == 250
    T["R4_grace_included"] = lambda: f(16) == 250
    T["R5_weekend_by_entry"] = lambda: P(sat, sat + TD(hours=2)) == 300 and P(D(2026, 12, 25, 23, 0), D(2026, 12, 26, 1, 0)) == 500 and P(D(2026, 12, 27, 23, 0), D(2026, 12, 28, 1, 0)) == 300
    T["R6_block_cap"] = lambda: f(10 * 60) == 1800 and f(7 * 60) == 1750
    # 26h: block1 24h -> 1800, block2 2h -> 500
    T["R7_multi_block"] = lambda: f(26 * 60) == 2300 and f(48 * 60 + 1) == 3850
    T["R8_blue_badge_3h"] = lambda: f(5 * 60, blue_badge=True) == 500 and f(3 * 60, blue_badge=True) == 0
    T["R9_validation_1h"] = lambda: f(3 * 60, validated=True) == 500
    T["R10_no_stack_badge_wins"] = lambda: f(5 * 60, blue_badge=True, validated=True) == 500
    # free hours only off the first block: 25h with badge: block1 24-3=21h -> 1800 cap, block2 1h -> 250 = 2050 (not 1800 + 0)
    T["R11_free_first_block_only"] = lambda: f(25 * 60, blue_badge=True) == 2050 and f(26 * 60, blue_badge=True) == 2300
    # motorbike half round up: weekend 1h = 150 -> 75; weekday 1h 250 -> 125; 3h weekday 750 -> 375; need odd: weekend 3h 450 -> 225; van 250*1.5=375, weekend 150*1.5 = 225; odd cents: weekday 1h 250... use EV first? motorbike of 1750 (7h) -> 875
    T["R12_vehicle_multiplier"] = lambda: f(60, vehicle="motorbike") == 125 and f(60, vehicle="van") == 375 and f(7 * 60, vehicle="van") == 2625
    T["R13_cap_before_vehicle"] = lambda: f(10 * 60, vehicle="van") == 2700 and f(10 * 60, vehicle="motorbike") == 900
    T["R14_unknown_vehicle"] = lambda: raises(f, 60, vehicle="truck")
    # electric 20% off after vehicle, discount rounded down: van 1h = 375 -> discount 75 -> 300; weekend motorbike 1h 75 -> disc 15 -> 60; car weekday 7h 1750 -> 1400; weekend 1h 150*0.2=30 ->120 ; odd: weekend 3h motorbike 225 -> disc 45 -> 180; need fractional: van weekend 1h 225 -> 45 -> 180; motorbike weekday 1h 125 -> disc 25 -> 100; fractional: car weekday 2h 500.. use weekend 1h motorbike 75 -> 15 exact. van weekend 3h = 675 -> 135; motorbike weekday 3h 375 -> 75; motorbike weekday 7h 875 -> 175; van weekday 2h 750->150; 13h weekday... use multi-block motorbike 2050 -> 410
    T["R15_electric"] = lambda: f(60, vehicle="van", electric=True) == 300 and f(60, electric=True) == 200 and P(sat, sat + TD(minutes=59), vehicle="van", electric=True) == 180 and f(26*60 + 30, electric=True, vehicle="motorbike") == 1020
    T["R16_lost_ticket"] = lambda: f(5, lost_ticket=True) == 3000 and f(60 * 30, vehicle="van", electric=True, lost_ticket=True) == 3000 and raises(P, mon, mon - TD(hours=1), lost_ticket=True)
    return T

# ---------------- ledger (hard) ----------------
def t_ledger(m):
    A = m.apply_events; T = {}
    def E(t, sku, q, ts, **k): d = dict(type=t, sku=sku, qty=q, ts=ts); d.update(k); return d
    T["R1_receive_ship"] = lambda: A([E("receive", "A1", 10, 1, loc="W1"), E("ship", "A1", 4, 2, loc="W1")]) == {"stock": {"W1": {"A1": 6}}, "backorders": [], "errors": []}
    T["R2_ts_order"] = lambda: A([E("ship", "A1", 4, 2, loc="W1"), E("receive", "A1", 10, 1, loc="W1")])["stock"] == {"W1": {"A1": 6}} and A([E("ship", "A1", 4, 2, loc="W1"), E("receive", "A1", 10, 1, loc="W1")])["backorders"] == []
    T["R3_tie_list_order"] = lambda: A([E("ship", "A1", 4, 5, loc="W1"), E("receive", "A1", 10, 5, loc="W1")]) == {"stock": {"W1": {"A1": 6}}, "backorders": [], "errors": []}
    T["R4_sku_normalise"] = lambda: A([E("receive", " a1 ", 3, 1, loc="W1"), E("receive", "A1", 2, 2, loc="W1")])["stock"] == {"W1": {"A1": 5}}
    T["R5_bad_qty"] = lambda: A([E("receive", "A", 1.5, 1, loc="W"), E("receive", "A", True, 2, loc="W"), E("receive", "A", -3, 3, loc="W"), E("receive", "A", "4", 4, loc="W"), E("receive", "A", 2, 5, loc="W")]) == {"stock": {"W": {"A": 2}}, "backorders": [], "errors": [0, 1, 2, 3]}
    T["R6_unknown_type_orig_index"] = lambda: A([E("receive", "A", 2, 9, loc="W"), E("steal", "A", 1, 1, loc="W")])["errors"] == [1] and A([E("ship", "A", 0, 5, loc="W"), E("receive", "A", 1, 1, loc="W")])["errors"] == [0]
    T["R7_partial_ship_backorder"] = lambda: A([E("receive", "A", 3, 1, loc="W"), E("ship", "A", 5, 2, loc="W")]) == {"stock": {}, "backorders": [{"sku": "A", "qty": 2}], "errors": []}
    T["R8_backorder_fifo_fill"] = lambda: A([E("ship", "A", 2, 1, loc="W"), E("ship", "A", 3, 2, loc="X"), E("receive", "A", 4, 3, loc="Z")]) == {"stock": {}, "backorders": [{"sku": "A", "qty": 1}], "errors": []}
    T["R9_backorder_leftover_to_loc"] = lambda: A([E("ship", "A", 2, 1, loc="W"), E("receive", "A", 5, 2, loc="Z")]) == {"stock": {"Z": {"A": 3}}, "backorders": [], "errors": []} and A([E("ship", "B", 2, 1, loc="W"), E("receive", "A", 5, 2, loc="Z")])["backorders"] == [{"sku": "B", "qty": 2}]
    T["R10_return_location"] = lambda: A([E("return", "A", 2, 1, loc="W")])["stock"] == {"RETURNS": {"A": 2}}
    T["R11_return_no_fill"] = lambda: A([E("ship", "A", 2, 1, loc="W"), E("return", "A", 5, 2, loc="W")]) == {"stock": {"RETURNS": {"A": 5}}, "backorders": [{"sku": "A", "qty": 2}], "errors": []}
    T["R12_adjust_absolute_zero"] = lambda: A([E("receive", "A", 5, 1, loc="W"), E("adjust", "A", 2, 2, loc="W")])["stock"] == {"W": {"A": 2}} and A([E("receive", "A", 5, 1, loc="W"), E("adjust", "A", 0, 2, loc="W")]) == {"stock": {}, "backorders": [], "errors": []}
    T["R13_transfer"] = lambda: A([E("receive", "A", 5, 1, loc="W"), E("transfer", "A", 3, 2, src="W", dst="X")])["stock"] == {"W": {"A": 2}, "X": {"A": 3}}
    T["R14_transfer_insufficient"] = lambda: A([E("receive", "A", 2, 1, loc="W"), E("transfer", "A", 3, 2, src="W", dst="X")]) == {"stock": {"W": {"A": 2}}, "backorders": [], "errors": [1]}
    T["R15_transfer_no_fill"] = lambda: A([E("receive", "A", 5, 1, loc="W"), E("ship", "A", 7, 2, loc="X"), E("transfer", "A", 5, 3, src="W", dst="X")]) == {"stock": {"X": {"A": 5}}, "backorders": [{"sku": "A", "qty": 7}], "errors": []}
    T["R16_drop_empty"] = lambda: A([E("receive", "A", 2, 1, loc="W"), E("receive", "B", 1, 2, loc="W"), E("ship", "A", 2, 3, loc="W")]) == {"stock": {"W": {"B": 1}}, "backorders": [], "errors": []}
    return T

# ---------------- vague tier ----------------
def t_latefee(m):
    from datetime import date as D
    F = m.late_fee; T = {}
    mon = D(2026, 12, 7)  # Monday
    T["V1_book_rate"] = lambda: F(mon, D(2026, 12, 10), "book") == 60
    T["V2_dvd_rate"] = lambda: F(mon, D(2026, 12, 10), "dvd") == 300
    T["V3_caps"] = lambda: F(mon, D(2027, 3, 1), "book") == 1000 and F(mon, D(2027, 3, 1), "dvd") == 3000
    # Mon due, returned next Tue (8 days, one Sunday) -> 7 counted days; closed Wed 9 -> 6
    T["V4_sundays_closed"] = lambda: F(mon, D(2026, 12, 15), "book") == 140 and F(mon, D(2026, 12, 15), "book", frozenset({D(2026, 12, 9)})) == 120
    T["V5_grace_2_days"] = lambda: F(mon, D(2026, 12, 9), "dvd") == 0 and F(mon, D(2026, 12, 8), "book") == 0
    # due Sunday 13th -> moves to Mon 14th; returned Thu 17th -> 3 days
    T["V6_due_moves"] = lambda: F(D(2026, 12, 13), D(2026, 12, 17), "book") == 60 and F(D(2026, 12, 13), D(2026, 12, 16), "book") == 0
    T["V7_early_and_type"] = lambda: F(mon, D(2026, 12, 1), "dvd") == 0 and raises(F, mon, D(2026, 12, 20), "magazine")
    return T

def t_shipping(m):
    S = m.ship_cost; T = {}
    T["V1_uk_base"] = lambda: S(1, "GB") == 350 and S(1000, "GB") == 350
    T["V2_uk_steps"] = lambda: S(1001, "GB") == 450 and S(1500, "GB") == 450 and S(2001, "GB") == 650
    T["V3_eu_double"] = lambda: S(1001, "FR") == 900 and S(500, "IE") == 700
    T["V4_world_triple"] = lambda: S(1001, "US") == 1350 and S(500, "CH") == 1050
    T["V5_express"] = lambda: S(1001, "GB", True) == 675 and S(500, "GB", True) == 525 and S(3001, "GB", True) == 1275
    T["V6_express_gb_only"] = lambda: raises(S, 500, "FR", True)
    T["V7_limits_case"] = lambda: raises(S, 30001, "GB") and raises(S, 0, "GB") and S(30000, "GB") == 6150 and S(500, "gb") == 350
    return T

def t_password(m):
    P = m.password_ok; T = {}
    T["V1_min_12"] = lambda: P("kxtrwmvq7pzh", "zed") and not P("kxtrwmvq7pz", "zed")
    T["V2_max_64"] = lambda: P("ab1" * 21 + "x", "zed") and not P("ab1" * 21 + "xy", "zed")
    T["V3_letter_and_digit_no_symbol"] = lambda: P("horsebattery7", "zed") and not P("horsebatteryx", "zed") and not P("123456789012", "zed")
    T["V4_username"] = lambda: not P("myBOBpass1234", "bob") and P("myjopass9172x", "jo")
    T["V5_triple_repeat"] = lambda: not P("abcaaadefg12", "zed") and P("kxtaawmvq7pz", "zed")
    T["V6_spaces_ok"] = lambda: P("correct horse 42 battery", "zed")
    T["V7_blocklist_unicode"] = lambda: not P("Password1234", "zed") and P("éüéüéüéüéüé1", "zed")
    return T

SUITES = dict(invoice=t_invoice, ratelimit=t_ratelimit, duration=t_duration, slug=t_slug, leaderboard=t_leaderboard, splitbill=t_splitbill, parking=t_parking, ledger=t_ledger, latefee=t_latefee, shipping=t_shipping, password=t_password)

class _Dummy:
    def __getattr__(self, k): return None

def n_checks(task):
    class Dummy:  # build the dict of lambdas without running them
        def __getattr__(self, k): return None
    return len(SUITES[task](Dummy()))

def run(task, path):
    def alarm(*_): raise TimeoutError()
    signal.signal(signal.SIGALRM, alarm)
    out = dict(passed=0, total=0, fails=[])
    try:
        m = load(path)
    except BaseException as e:
        T = SUITES[task](_Dummy()); out.update(total=len(T), fails=list(T), error="import: " + repr(e)[:200]); return out
    T = SUITES[task](m); out["total"] = len(T)
    for k, f in T.items():
        try:
            signal.alarm(3); ok = bool(f()); signal.alarm(0)
        except BaseException:
            signal.alarm(0); ok = False
        if ok: out["passed"] += 1
        else: out["fails"].append(k)
    return out

if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1], sys.argv[2])))
