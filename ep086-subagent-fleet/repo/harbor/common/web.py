"""Tiny route registry used by every service."""
ROUTES = {}


def route(path, methods=("GET",)):
    def deco(fn):
        ROUTES[path] = fn
        fn.__route__ = path
        return fn
    return deco
