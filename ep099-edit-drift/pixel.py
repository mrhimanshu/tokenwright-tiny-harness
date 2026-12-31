"""Pixel test: a 32x32 pixel-art picture stored as text (one character per pixel), 100 single-pixel/short-run edits.
Writes edits_px.json {base, edits, states}."""
import json, random
W = H = 32
PAL = {".": "background (dark blue)", "W": "white", "B": "brown", "C": "cream", "R": "red", "Y": "yellow", "G": "green", "K": "black"}
def base():
    g = [["." for _ in range(W)] for _ in range(H)]
    def rect(r0, r1, c0, c1, ch):
        for r in range(r0, r1 + 1):
            for c in range(c0, c1 + 1): g[r][c] = ch
    rect(14, 27, 7, 21, "W")            # cup body
    rect(15, 17, 8, 20, "B")            # coffee
    rect(15, 15, 10, 18, "C")           # crema line
    for r in range(17, 24): g[r][22] = "W"; g[r][25] = "W"
    g[17][23] = g[17][24] = g[23][23] = g[23][24] = "W"   # handle
    rect(28, 29, 4, 25, "K")            # saucer
    rect(28, 28, 5, 24, "W")
    for k, c in enumerate([11, 14, 17]):  # steam
        for r in range(4, 12): g[r][c + (1 if (r // 2 + k) % 2 else 0)] = "W"
    rect(20, 22, 11, 17, "R")           # heart-ish logo
    g[20][11] = g[20][17] = g[20][14] = "W"; g[22][11] = g[22][17] = "W"; g[23][13] = g[23][14] = g[23][15] = "R"; g[24][14] = "R"
    for (r, c) in [(2, 3), (5, 28), (9, 2), (12, 29), (3, 22), (30, 1), (1, 30), (7, 6)]: g[r][c] = "Y"
    return g
txt = lambda g: "\n".join("".join(r) for r in g) + "\n"
NAMES = {"W": "white", "B": "brown", "C": "cream", "R": "red", "Y": "yellow", "G": "green", "K": "black", ".": "background"}
def make(n=100, seed=31):
    rnd = random.Random(seed); g = base(); edits, states = [], []
    for k in range(n):
        if rnd.random() < 0.7:
            r, c = rnd.randrange(H), rnd.randrange(W); cur = g[r][c]
            ch = rnd.choice([x for x in "WBCRYGK." if x != cur]); g[r][c] = ch
            ins = f'Set the pixel at row {r + 1}, column {c + 1} to "{ch}" ({NAMES[ch]}). It is currently "{cur}".'
            tg = [(r, c)]
        else:
            r = rnd.randrange(H); c0 = rnd.randrange(W - 6); L = rnd.randint(3, 6); ch = rnd.choice("WBCRYGK.")
            for c in range(c0, c0 + L): g[r][c] = ch
            ins = f'In row {r + 1}, set columns {c0 + 1} to {c0 + L} (inclusive) to "{ch}" ({NAMES[ch]}).'
            tg = [(r, c) for c in range(c0, c0 + L)]
        edits.append(dict(round=k + 1, kind="pixel" if len(tg) == 1 else "run", instruction=ins, targets=tg)); states.append(txt(g))
    return txt(base()), edits, states
if __name__ == "__main__":
    b, e, s = make(); json.dump(dict(base=b, edits=e, states=s), open("edits_px.json", "w"), indent=1)
    print(b); print(e[0]["instruction"]); print(e[1]["instruction"])
