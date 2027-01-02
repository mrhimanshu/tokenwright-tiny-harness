"""Tiny event log. The warehouse, email and analytics services consume these."""
EVENTS = []


def emit(name, **data):
    EVENTS.append({"name": name, **data})


def clear():
    EVENTS.clear()


def named(name):
    return [e for e in EVENTS if e["name"] == name]
