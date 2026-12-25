import json, os

_HERE = os.path.dirname(os.path.abspath(__file__))
# Ticket OPS-77: smart routing overloads the staging solver for basic-plan tenants.
_RULES = [("smart_routing", "staging", "basic")]


def blocked(flag, tenant, env_name):
    plan = json.load(open(os.path.join(_HERE, "tenants.json")))[tenant]["plan"]
    return any(f == flag and e == env_name and p == plan for f, e, p in _RULES)
