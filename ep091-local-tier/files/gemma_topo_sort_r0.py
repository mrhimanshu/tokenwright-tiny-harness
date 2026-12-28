import heapq
from collections import defaultdict

def topo_sort(deps: dict) -> list:
    """
    Performs a topological sort based on dependency mapping.

    Args:
        deps: A dictionary mapping nodes to a list of nodes they depend on.

    Returns:
        A list of nodes in topological order.

    Raises:
        ValueError: If a cycle is detected in the dependencies.
    """
    
    # 1. Initialize graph structures
    adj = defaultdict(list)
    in_degree = {}
    
    # Identify all unique nodes (both keys and values in deps)
    all_nodes = set(deps.keys())
    for dependencies in deps.values():
        all_nodes.update(dependencies)
        
    # Initialize in_degree for all nodes
    for node in all_nodes:
        in_degree[node] = 0
        # Ensure every node is present in adj, even if it has no outgoing edges
        if node not in adj:
            adj[node] = []
            
    # 2. Build the graph and calculate in-degrees
    # Dependency: U depends on V -> Edge V -> U (V must come before U)
    for dependent, prerequisites in deps.items():
        for prereq in prerequisites:
            # Check for self-dependency (a simple cycle)
            if prereq == dependent:
                raise ValueError("Cycle detected: node depends on itself.")
            
            # Add edge: prereq -> dependent
            adj[prereq].append(dependent)
            in_degree[dependent] += 1

    # 3. Initialize the priority queue with nodes having 0 in-degree
    # We use a min-heap to ensure alphabetical selection of ready nodes.
    ready_nodes = [node for node in all_nodes if in_degree[node] == 0]
    heap = []
    for node in ready_nodes:
        heap.append(node)
    heapq.heapify(heap)

    result = []
    
    # 4. Process the nodes
    while heap:
        # Pop the alphabetically smallest ready node
        u = heapq.heappop(heap)
        result.append(u)
        
        # Process all nodes that depend on u
        # Sorting adj[u] is not strictly necessary for correctness but ensures deterministic behavior
        # if multiple dependents are added simultaneously.
        for v in sorted(adj[u]): 
            in_degree[v] -= 1
            if in_degree[v] == 0:
                # Add the newly ready node to the heap
                heapq.heappush(heap, v)

    # 5. Cycle detection
    if len(result) != len(all_nodes):
        raise ValueError("Cycle detected in the dependencies.")

    return result
