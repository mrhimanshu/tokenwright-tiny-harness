import heapq


def topo_sort(deps: dict) -> list:
    """Return all nodes ordered so each comes after its dependencies.

    Among nodes that are ready at the same time, the alphabetically smallest
    is taken first. Raises ValueError if the graph contains a cycle.
    """
    remaining = {}   # node -> number of unmet dependencies
    dependents = {}  # node -> nodes that depend on it

    for node, node_deps in deps.items():
        unique = set(node_deps)
        remaining[node] = len(unique)
        for dep in unique:
            dependents.setdefault(dep, []).append(node)

    # Nodes that appear only inside dependency lists have no dependencies.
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
        raise ValueError("cycle detected in dependencies")

    return order
