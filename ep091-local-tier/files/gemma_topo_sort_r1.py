import heapq
from collections import defaultdict

def topo_sort(deps: dict) -> list:
    """
    Performs a topological sort on a set of nodes based on their dependencies.
    
    The dependencies map each node to a list of nodes it depends on (prerequisites).
    """
    
    # 1. Identify all unique nodes
    all_nodes = set(deps.keys())
    for prerequisites in deps.values():
        for node in prerequisites:
            all_nodes.add(node)
    
    if not all_nodes:
        return []

    # 2. Initialize graph structures (in-degrees and adjacency list)
    
    # in_degree[node] = count of nodes that depend on 'node'
    in_degree = {node: 0 for node in all_nodes}
    
    # adj[node] = list of nodes that depend on 'node' (i.e., nodes for whom 'node' is a dependency)
    adj = {node: [] for node in all_nodes}
    
    # 3. Populate structures from the dependency map
    for dependent_node, prerequisites in deps.items():
        for prerequisite_node in prerequisites:
            # Edge: prerequisite_node -> dependent_node
            # This means prerequisite_node must come before dependent_node
            
            # Update adjacency list
            if prerequisite_node in adj and dependent_node in adj:
                adj[prerequisite_node].append(dependent_node)
                
                # Update in-degree
                in_degree[dependent_node] += 1

    # 4. Initialize the priority queue with nodes having an in-degree of 0
    # Using heapq ensures that when multiple nodes are ready, we extract the alphabetically smallest one first.
    queue = [node for node in all_nodes if in_degree[node] == 0]
    heapq.heapify(queue)
    
    sorted_list = []
    
    # 5. Process the nodes
    while queue:
        # Pop the alphabetically smallest ready node
        u = heapq.heappop(queue)
        sorted_list.append(u)
        
        # For all neighbors (nodes that depend on u)
        for v in adj[u]:
            in_degree[v] -= 1
            # If v now has all its dependencies met, add it to the queue
            if in_degree[v] == 0:
                heapq.heappush(queue, v)
                
    # 6. Check for cycles
    if len(sorted_list) != len(all_nodes):
        raise ValueError("A cycle exists in the dependency graph.")
        
    return sorted_list
