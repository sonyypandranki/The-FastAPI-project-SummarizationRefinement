"""
Graph definition for workflow engine.
"""

from typing import Dict, List, Any, Optional, Callable
from app.engine.state import State


class Edge:
    """Represents an edge in the workflow graph."""
    
    def __init__(self, target: str, condition: Optional[Callable] = None, condition_name: Optional[str] = None, is_true_branch: Optional[bool] = None):
        self.target = target
        self.condition = condition  # Function that takes state and returns bool
        self.condition_name = condition_name  # Name for logging
        self.is_true_branch = is_true_branch  # True if this is the true branch of a conditional
    
    def should_take(self, state: State) -> bool:
        """
        Check if this edge should be taken based on condition.
        
        NOTE: This method is not used for conditional edges.
        Conditional edges are handled directly in the runner by evaluating
        the condition function and matching is_true_branch.
        """
        if self.condition is None:
            return True  # Default edge, always taken
        try:
            result = self.condition(state)
            # Handle both sync and async conditions
            if hasattr(result, '__await__'):
                # This is a coroutine, but we'll handle it in runner
                return result
            return bool(result)
        except Exception as e:
            state.log(f"Error evaluating condition '{self.condition_name}': {e}")
            return False


class Graph:
    """Workflow graph with nodes and edges."""
    
    def __init__(self, graph_id: str, nodes: Dict[str, str], edges: Dict[str, Any], start_node: str):
        """
        Initialize a workflow graph.
        
        Args:
            graph_id: Unique identifier for the graph
            nodes: Dict mapping node names to their function names
            edges: Dict mapping from_node -> [edge definitions]
            start_node: Name of the starting node
        """
        self.graph_id = graph_id
        self.nodes = nodes  # node_name -> function_name mapping
        self.edges = edges  # from_node -> list of edges
        self.start_node = start_node
    
    def get_edges(self, from_node: str) -> List[Edge]:
        """Get edges from a node."""
        if from_node not in self.edges:
            return []
        
        edge_defs = self.edges[from_node]
        if not isinstance(edge_defs, list):
            edge_defs = [edge_defs]
        
        edges = []
        for edge_def in edge_defs:
            if isinstance(edge_def, str):
                # Simple string target
                edges.append(Edge(target=edge_def))
            elif isinstance(edge_def, dict):
                # Conditional edge: {"condition": "func_name", "true": "target", "false": "other_target"}
                if "condition" in edge_def:
                    condition_name = edge_def["condition"]
                    true_target = edge_def.get("true")
                    false_target = edge_def.get("false", "END")
                    # Store conditional edge info - runner will handle evaluation
                    edges.append(Edge(
                        target=true_target, 
                        condition_name=condition_name, 
                        condition=None,
                        is_true_branch=True
                    ))
                    edges.append(Edge(
                        target=false_target, 
                        condition_name=condition_name, 
                        condition=None,
                        is_true_branch=False
                    ))
                else:
                    # Simple dict with target
                    target = edge_def.get("target", edge_def.get("to"))
                    edges.append(Edge(target=target))
            else:
                edges.append(Edge(target=str(edge_def)))
        
        return edges
    
    def get_node_function_name(self, node_name: str) -> Optional[str]:
        """Get the function name for a node."""
        return self.nodes.get(node_name)

