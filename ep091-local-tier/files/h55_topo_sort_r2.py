import heapq


def topo_sort(deps: dict) -> list:
    """
    Return all nodes ordered so each node appears after its dependencies.
    Among nodes that are simultaneously ready, the alphabetically smallest
    is emitted first. Raises ValueError if the dependency graph has a cycle
    (including a node depending on itself).
    """
    # Every node is either a key or appears inside some dependency list.
    requirements = {}
    for node, reqs in deps.items():
        requirements.setdefault(node, set()).update(reqs)
    nodes = set(requirements)
    for reqs in requirements.values():
        nodes.update(reqs)

    for n in nodes:
        requirements.setdefault(n, set())

    # Map each dependency to the nodes that depend on it.
    dependents = {n: set() for n in nodes}
    indegree = {n: 0 for n in nodes}
    for node, reqs in requirements.items():
        indegree[node] = len(reqs)
        for r in reqs:
            dependents[r].add(node)

    heap = [n for n in nodes if indegree[n] == 0]
    heapq.heapify(heap)

    result = []
    while heap:
        current = heapq.heappop(heap)
        result.append(current)
        for dependent in dependents[current]:
            indegree[dependent] -= 1
            if indegree[dependent] == 0:
                heapq.heappush(heap, dependent)

    if len(result) != len(nodes):
        raise ValueError("cycle detected in dependencies")
    return result
