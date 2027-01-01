import json, glob
items = json.load(open("items_base.json")) + json.load(open("sudoku_items.json"))
for f in sorted(glob.glob("cd7_*.json")): items.append(json.load(open(f)))
items = [it for it in items if int(it["id"].rsplit("_", 1)[1]) < 5]
json.dump(items, open("items.json", "w"), indent=1)
from collections import Counter; print(len(items), Counter((i["family"], i["level"]) for i in items))
