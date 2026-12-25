"""Layered settings: config/defaults.json, then config/env/<HARBOR_ENV>.json, then per-service overrides
registered with register_override(). Later layers win."""
import json, os

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_OVERRIDES = []


def env():
    return os.environ.get("HARBOR_ENV", "dev")


def register_override(fn):
    """fn(settings_dict, env_name) mutates settings in place. Applied after the env file, in registration order."""
    _OVERRIDES.append(fn)
    return fn


def load(env_name=None):
    env_name = env_name or env()
    s = json.load(open(os.path.join(_ROOT, "config", "defaults.json")))
    p = os.path.join(_ROOT, "config", "env", env_name + ".json")
    if os.path.exists(p):
        s.update(json.load(open(p)))
    for fn in _OVERRIDES:
        fn(s, env_name)
    return s
