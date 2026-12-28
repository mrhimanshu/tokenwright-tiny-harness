import heapq


def topo_sort(deps: dict) -> list:
    """
    Return all nodes ordered so each node appears after its dependencies.
    When several nodes are ready simultaneously, the alphabetically smallest
    is emitted first. Raises ValueError if the dependency graph has a cycle
    (including a node depending on itself).
    """
    # Collect every node, including those that appear only as dependencies.
    nodes = set(deps)
    dep_sets = {}
    for node, required in deps.items():
        required_set = set(required)  # ignore duplicate entries
        dep_sets[node] = required_set
        nodes.update(required_set)

    # indegree[n] = number of distinct dependencies n still waits on.
    # dependents[d] = nodes that directly depend on d.
    indegree = {n: 0 for n in nodes}
    dependents = {n: [] for n in nodes}
    for node, required_set in dep_sets.items():
        indegree[node] = len(required_set)
        for dep in required_set:
            dependents[dep].append(node)

    # Min-heap of ready nodes gives alphabetical tie-breaking.
    ready = [n for n in nodes if indegree[n] == 0]
    heapq.heapify(ready)

    result = []
    while ready:
        current = heapq.heappop(ready)
        result.append(current)
        for dependent in dependents[current]:
            indegree[dependent] -= 1
            if indegree[dependent] == 0:
                heapq.heappush(ready, dependent)

    if len(result) != len(nodes):
        raise ValueError("dependency cycle detected")

    return result
