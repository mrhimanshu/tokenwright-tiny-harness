import hashlib, json
H = {
 "top_5xx_ips": "cd549d11c246d49f13a4baddc7ae9590b8429e584161d59cd0af87c6cdccd9d0",
 "p95_api_ms": "c76b405781134be1dab7fe45adfb8c32104805a01de7b863e1004b66d56edf9f",
 "multi_day_sessions": "a46e37632fa6ca51a13fe39a567b3c23b28c2f47d8af6be9bd63e030e214ba38"
}


def _a():
    return json.load(open("answer.json"))


def _h(v):
    return hashlib.sha256(json.dumps(v).encode()).hexdigest()


def test_top_5xx_ips():
    assert _h(_a()["top_5xx_ips"]) == H["top_5xx_ips"]


def test_p95_api_ms():
    assert _h(_a()["p95_api_ms"]) == H["p95_api_ms"]


def test_multi_day_sessions():
    assert _h(_a()["multi_day_sessions"]) == H["multi_day_sessions"]
