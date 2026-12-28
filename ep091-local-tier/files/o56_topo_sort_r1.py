import heapq


def topo_sort(deps: dict) -> list:
    """Return all nodes in dependency order, smallest ready node first.

    Raises ValueError if the dependency graph contains a cycle.
    """
    remaining = {}   # node -> number of distinct unmet dependencies
    dependents = {}  # node -> nodes that depend on it

    for node, node_deps in deps.items():
        unique = set(node_deps)
        remaining[node] = len(unique)
        dependents.setdefault(node, [])
        for dep in unique:
            dependents.setdefault(dep, []).append(node)

    for node in dependents:
        remaining.setdefault(node, 0)

    ready = [node for node, count in remaining.items() if count == 0]
    heapq.heapify(ready)

    order = []
    while ready:
        node = heapq.heappop(ready)
        order.append(node)
        for dependent in dependents[node]:
            remaining[dependent] -= 1
            if remaining[dependent] == 0:
                heapq.heappush(ready, dependent)

    if len(order) != len(remaining):
        raise ValueError("cycle detected in dependencies")

    return order
