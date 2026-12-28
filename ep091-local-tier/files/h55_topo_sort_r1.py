import heapq


def topo_sort(deps: dict) -> list:
    """
    Return all nodes ordered so that each node appears after its dependencies.
    When several nodes are ready at once, the alphabetically smallest is taken first.
    Raises ValueError if the dependency graph contains a cycle (including self-dependency).
    """
    # Collect every node, including those that appear only inside dependency lists.
    nodes = set(deps)
    for reqs in deps.values():
        nodes.update(reqs)

    # indegree[n] = number of distinct dependencies n still waits for.
    # children[d] = nodes that depend on d.
    indegree = {n: 0 for n in nodes}
    children = {n: [] for n in nodes}
    for node, reqs in deps.items():
        for req in set(reqs):  # de-duplicate repeated entries
            indegree[node] += 1
            children[req].append(node)

    # Min-heap of ready nodes gives alphabetical tie-breaking.
    ready = [n for n in nodes if indegree[n] == 0]
    heapq.heapify(ready)

    result = []
    while ready:
        current = heapq.heappop(ready)
        result.append(current)
        for child in children[current]:
            indegree[child] -= 1
            if indegree[child] == 0:
                heapq.heappush(ready, child)

    if len(result) != len(nodes):
        raise ValueError("cycle detected in dependencies")
    return result
