"""Base SVG poster + the fixed list of 100 edits + ground-truth state after each round."""
import json, random, re, copy, os
BIG = os.environ.get("BIG") == "1"
from xml.etree import ElementTree as ET

ITEMS = [("Espresso", "$2.80"), ("Flat White", "$3.90"), ("Oat Latte", "$4.20"), ("Cappuccino", "$3.70"),
         ("Matcha Latte", "$4.60"), ("Chai", "$3.40"), ("Mocha", "$4.30"), ("Cold Brew", "$4.10")]

def base_elements():
    E = []  # (id, tag, attrs(ordered list), text)
    E.append(("bg", "rect", [("x", "0"), ("y", "0"), ("width", "800"), ("height", "1000"), ("fill", "#14213d")], None))
    E.append(("stripe", "rect", [("x", "0"), ("y", "250"), ("width", "800"), ("height", "16"), ("fill", "#fca311")], None))
    E.append(("sun", "circle", [("cx", "660"), ("cy", "130"), ("r", "80"), ("fill", "#e76f51")], None))
    E.append(("star", "polygon", [("points", "120,60 135,105 182,105 144,133 158,178 120,150 82,178 96,133 58,105 105,105"), ("fill", "#e9c46a")], None))
    E.append(("title", "text", [("x", "60"), ("y", "215"), ("font-family", "DejaVu Sans"), ("font-size", "64"), ("font-weight", "bold"), ("fill", "#ffffff")], "MORNING MENU"))
    E.append(("subtitle", "text", [("x", "62"), ("y", "310"), ("font-family", "DejaVu Sans"), ("font-size", "26"), ("fill", "#a8dadc")], "Corner Cafe, since 1998"))
    for i, (n, p) in enumerate(ITEMS, 1):
        y = 380 + (i - 1) * 68
        E.append((f"name{i}", "text", [("x", "60"), ("y", str(y)), ("font-family", "DejaVu Sans"), ("font-size", "34"), ("fill", "#ffffff")], n))
        E.append((f"price{i}", "text", [("x", "740"), ("y", str(y)), ("font-family", "DejaVu Sans"), ("font-size", "34"), ("text-anchor", "end"), ("fill", "#fca311")], p))
    E.append(("badge", "rect", [("x", "560"), ("y", "270"), ("width", "180"), ("height", "56"), ("rx", "28"), ("fill", "#2a9d8f")], None))
    E.append(("badgetext", "text", [("x", "650"), ("y", "308"), ("font-family", "DejaVu Sans"), ("font-size", "28"), ("font-weight", "bold"), ("text-anchor", "middle"), ("fill", "#ffffff")], "NEW"))
    if BIG:
        rr = random.Random(7); pts = []; y = 905.0
        for k in range(301):
            y = min(935, max(885, y + rr.uniform(-6, 6))); pts.append(f"{k * 800 / 300:.1f},{y:.1f}")
        E.append(("hills", "path", [("d", "M" + " L".join(pts) + " L800,1000 L0,1000 Z"), ("fill", "#1d2d50")], None))
        for k in range(1, 61):
            E.append((f"dot{k}", "circle", [("cx", f"{rr.uniform(10, 790):.1f}"), ("cy", f"{rr.uniform(330, 840):.1f}"), ("r", f"{rr.uniform(1, 3.2):.1f}"), ("fill", "#ffffff"), ("opacity", f"{rr.uniform(.15, .5):.2f}")], None))
    E.append(("footer", "text", [("x", "400"), ("y", "960"), ("font-family", "DejaVu Sans"), ("font-size", "24"), ("text-anchor", "middle"), ("fill", "#a8dadc")], "Open daily 7am to 3pm"))
    return E

def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
def to_svg(E):
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="800" height="1000" viewBox="0 0 800 1000">']
    for id_, tag, attrs, text in E:
        a = " ".join(f'{k}="{v}"' for k, v in attrs)
        lines.append(f'  <{tag} id="{id_}" {a}/>' if text is None else f'  <{tag} id="{id_}" {a}>{esc(text)}</{tag}>')
    lines.append("</svg>")
    return "\n".join(lines) + "\n"

NAMES = ["Flat White", "Cortado", "Macchiato", "Iced Latte", "Honey Latte", "Americano", "Hot Chocolate", "Turmeric Latte",
         "Golden Milk", "Affogato", "Piccolo", "Long Black", "Spiced Mocha", "Iced Chai", "Vanilla Latte", "Earl Grey", "Lemon Tea", "Babyccino"]
COLORS = ["#e76f51", "#2a9d8f", "#e9c46a", "#f4a261", "#264653", "#8ecae6", "#ffb703", "#fb8500", "#90be6d", "#f94144", "#577590", "#c77dff", "#06d6a0", "#ef476f"]
TITLES = ["MORNING MENU", "BREAKFAST BAR", "COFFEE & CO", "DAILY BREWS", "SUNRISE MENU", "THE MORNING LIST"]
FOOTERS = ["Open daily 7am to 3pm", "Open daily 6am to 2pm", "Closed Mondays", "Ask about oat milk", "Free refills before 9am", "Card only, no cash"]
SUBS = ["Corner Cafe, since 1998", "Corner Cafe, est. 1998", "Fresh roast every Friday", "Family run since 1998", "Beans from Colombia"]
SHAPE_DESC = {"sun": "the big circle in the top-right corner", "star": "the star in the top-left corner", "stripe": "the thin horizontal stripe under the title",
              "badge": "the rounded badge behind the word on the right", "bg": "the background"}

def get(E, id_):
    for e in E:
        if e[0] == id_: return e
def setattr_(E, id_, k, v):
    for j, e in enumerate(E):
        if e[0] == id_: E[j] = (e[0], e[1], [(kk, v if kk == k else vv) for kk, vv in e[2]], e[3])
def settext(E, id_, t):
    for j, e in enumerate(E):
        if e[0] == id_: E[j] = (e[0], e[1], e[2], t)
def attr(E, id_, k): return dict(get(E, id_)[2])[k]

def make_edits(n=100, seed=99):
    rnd = random.Random(seed); E = base_elements(); states = []; edits = []
    kinds = ["price"] * 30 + ["rename"] * 16 + ["color"] * 22 + ["move"] * 12 + ["title"] * 6 + ["footer"] * 6 + ["sub"] * 4 + ["badge"] * 4
    for r in range(n):
        k = rnd.choice(kinds)
        if k == "price":
            i = rnd.randint(1, 8); nm = get(E, f"name{i}")[3]; old = get(E, f"price{i}")[3]
            new = old
            while new == old: new = f"${rnd.randint(25, 59) / 10:.2f}"
            settext(E, f"price{i}", new); ins = f"Change the price of {nm} from {old} to {new}."; tgt = [(f"price{i}", "#text")]
        elif k == "rename":
            i = rnd.randint(1, 8); old = get(E, f"name{i}")[3]; cur = {get(E, f'name{j}')[3] for j in range(1, 9)}
            new = rnd.choice([x for x in NAMES if x not in cur])
            settext(E, f"name{i}", new); ins = f"Rename the menu item {old} to {new}. Keep its price."; tgt = [(f"name{i}", "#text")]
        elif k == "color":
            s = rnd.choice(["sun", "star", "stripe", "badge", "sun", "star"]); old = attr(E, s, "fill")
            new = rnd.choice([c for c in COLORS if c != old]); setattr_(E, s, "fill", new)
            ins = f"Make {SHAPE_DESC[s]} the colour {new}."; tgt = [(s, "fill")]
        elif k == "move":
            s = rnd.choice(["sun", "sun", "badge"])
            if s == "sun":
                ax = rnd.choice(["cx", "cy"]); d = rnd.choice([-30, -20, 20, 30]); v = int(attr(E, "sun", ax)) + d
                if not (90 < v < 720) or (ax == "cy" and not (90 < v < 180)): d = -d; v = int(attr(E, "sun", ax)) + d
                setattr_(E, "sun", ax, str(v))
                dirn = {("cx", True): "right", ("cx", False): "left", ("cy", True): "down", ("cy", False): "up"}[(ax, d > 0)]
                ins = f"Move {SHAPE_DESC['sun']} {abs(d)} pixels {dirn}."; tgt = [("sun", ax)]
            else:
                d = rnd.choice([-20, 20]); v = int(attr(E, "badge", "x")) + d
                if not (500 <= v <= 600): d = -d; v = int(attr(E, "badge", "x")) + d
                setattr_(E, "badge", "x", str(v)); setattr_(E, "badgetext", "x", str(v + 90))
                dirn = "right" if d > 0 else "left"
                ins = f"Move the rounded badge on the right, together with its word, {abs(d)} pixels {dirn}."; tgt = [("badge", "x"), ("badgetext", "x")]
        elif k == "title":
            old = get(E, "title")[3]; new = rnd.choice([t for t in TITLES if t != old]); settext(E, "title", new)
            ins = f'Change the big title from "{old}" to "{new}".'; tgt = [("title", "#text")]
        elif k == "footer":
            old = get(E, "footer")[3]; new = rnd.choice([t for t in FOOTERS if t != old]); settext(E, "footer", new)
            ins = f'Change the line at the bottom to "{new}".'; tgt = [("footer", "#text")]
        elif k == "sub":
            old = get(E, "subtitle")[3]; new = rnd.choice([t for t in SUBS if t != old]); settext(E, "subtitle", new)
            ins = f'Change the small line under the stripe to "{new}".'; tgt = [("subtitle", "#text")]
        else:
            old = get(E, "badgetext")[3]; new = rnd.choice([t for t in ["NEW", "HOT", "SALE", "TRY ME", "-10%"] if t != old]); settext(E, "badgetext", new)
            ins = f'Change the word in the rounded badge to "{new}".'; tgt = [("badgetext", "#text")]
        edits.append(dict(round=r + 1, kind=k, instruction=ins, targets=tgt)); states.append(to_svg(copy.deepcopy(E)))
    return to_svg(base_elements()), edits, states

def flatten(svg_text):
    """Parse an SVG into {(id, attr): value} incl. '#text'. Returns (dict, n_unlabelled_elements) or (None, err)."""
    try:
        m = re.search(r"<svg\b.*?</svg>", svg_text, re.S)
        root = ET.fromstring(m.group(0))
    except Exception as e:
        return None, repr(e)[:120]
    d = {}; extra = 0
    for el in root.iter():
        if el is root: continue
        i = el.get("id")
        if not i: extra += 1; continue
        d[(i, "#tag")] = el.tag.split("}")[-1]
        for k, v in el.attrib.items():
            if k != "id": d[(i, k)] = v.strip()
        if el.text is not None and el.text.strip(): d[(i, "#text")] = el.text.strip()
    return d, extra

if __name__ == "__main__":
    base, edits, states = make_edits()
    sfx = "_big" if BIG else ""
    open(f"poster_base{sfx}.svg", "w").write(base)
    json.dump(dict(base=base, edits=edits, states=states), open(f"edits{sfx}.json", "w"), indent=1)
    from collections import Counter
    print(Counter(e["kind"] for e in edits)); print(len(base), "chars"); [print(e["round"], e["instruction"]) for e in edits[:12]]
