import heapq


def topo_sort(deps: dict) -> list:
    """Return all nodes in dependency order, smallest ready node first.

    Raises ValueError if the dependency graph contains a cycle.
    """
    # Collect every node, including those that appear only as dependencies.
    remaining = {}
    dependents = {}
    for node, node_deps in deps.items():
        unique = set(node_deps)
        remaining[node] = len(unique)
        for dep in unique:
            dependents.setdefault(dep, []).append(node)
    for dep in dependents:
        remaining.setdefault(dep, 0)

    ready = [node for node, count in remaining.items() if count == 0]
    heapq.heapify(ready)

    order = []
    while ready:
        node = heapq.heappop(ready)
        order.append(node)
        for dependent in dependents.get(node, ()):
            remaining[dependent] -= 1
            if remaining[dependent] == 0:
                heapq.heappush(ready, dependent)

    if len(order) != len(remaining):
        raise ValueError("dependency graph contains a cycle")
    return order
