import heapq
from collections import defaultdict
from typing import Dict, List

def topo_sort(deps: Dict[str, List[str]]) -> List[str]:
    """
    Performs a topological sort based on dependency requirements.
    Uses Kahn's algorithm with a min-heap to ensure that when multiple 
    nodes are ready, the alphabetically smallest one is chosen first.

    Args:
        deps: A dictionary where keys are nodes and values are lists of nodes 
             they depend on.

    Returns:
        A list of nodes in topologically sorted order.

    Raises:
        ValueError: If the graph contains a cycle.
    """
    
    # 1. Identify all nodes and initialize structures
    all_nodes = set()
    in_degree = {}  # Counts prerequisites for each node
    adj = defaultdict(list)  # Graph: adj[prereq] = list of nodes depending on prereq

    # Find all nodes (keys and those mentioned in dependencies)
    for node, prerequisites in deps.items():
        all_nodes.add(node)
        for prereq in prerequisites:
            all_nodes.add(prereq)

    # Initialize in_degree for every node to 0
    for node in all_nodes:
        in_degree[node] = 0
        if node not in adj:
            adj[node] = []

    # 2. Build the graph and calculate in-degrees
    for node, prerequisites in deps.items():
        for prereq in prerequisites:
            # prereq -> node means 'prereq' must come before 'node'
            adj[prereq].append(node)
            in_degree[node] += 1

    # 3. Initialize the priority queue (min-heap)
    # The heap stores ready nodes, prioritizing the alphabetically smallest one
    pq = []
    for node in all_nodes:
        if in_degree[node] == 0:
            heapq.heappush(pq, node)

    result = []
    
    # 4. Process the nodes
    while pq:
        # The min-heap ensures alphabetical priority (tie-breaker)
        u = heapq.heappop(pq)
        result.append(u)

        # Process neighbors (nodes that depended on u)
        for v in adj[u]:
            in_degree[v] -= 1
            
            # If all dependencies for v are met, add it to the ready queue
            if in_degree[v] == 0:
                heapq.heappush(pq, v)

    # 5. Cycle Detection
    # If the sorted list does not contain every single unique node, there was a cycle.
    if len(result) != len(all_nodes):
        raise ValueError("Graph contains a cycle")

    return result
