"""Export helpers."""
import csv
import json


def to_csv(records, path):
    """Write a list of dicts to CSV."""
    if not records:
        open(path, "w").close()
        return
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0]))
        w.writeheader()
        w.writerows(records)


def to_json(obj, path):
    with open(path, "w") as f:
        json.dump(obj, f, indent=2, default=float)
