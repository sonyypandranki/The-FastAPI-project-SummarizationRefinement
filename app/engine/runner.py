"""
Workflow runner that executes graphs.
"""

from typing import Dict, Any, Optional, List
import asyncio
from app.engine.graph import Graph, Edge
from app.engine.state import State
from app.engine.registry import node_registry, tool_registry


class WorkflowRunner:
    """Executes workflow graphs."""
    
    def __init__(self):
        self.max_iterations = 1000  # Prevent infinite loops
    
    async def run(self, graph: Graph, initial_state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run a workflow graph.
        
        Returns:
            Dict with final_state, logs, and run_id
        """
        state = State(initial_data=initial_state)
        current_node = graph.start_node
        iteration_count = 0
        execution_log: List[Dict[str, Any]] = []
        
        state.log(f"Starting workflow execution from node: {current_node}")
        
        while current_node and current_node != "END" and iteration_count < self.max_iterations:
            iteration_count += 1
            
            # Check if node exists
            if current_node not in graph.nodes:
                state.log(f"ERROR: Node '{current_node}' not found in graph")
                break
            
            # Get node function
            node_func_name = graph.get_node_function_name(current_node)
            node_func = node_registry.get(node_func_name)
            
            if node_func is None:
                state.log(f"ERROR: Function '{node_func_name}' not found in node registry")
                break
            
            # Execute node
            state.log(f"Executing node: {current_node} (function: {node_func_name})")
            step_log = {
                "node": current_node,
                "function": node_func_name,
                "iteration": iteration_count
            }
            
            try:
                # Execute node function
                if asyncio.iscoroutinefunction(node_func):
                    result = await node_func(state)
                else:
                    result = node_func(state)
                
                step_log["status"] = "success"
                if result is not None:
                    step_log["result"] = str(result)
                
            except Exception as e:
                error_msg = f"Error in node '{current_node}': {str(e)}"
                state.log(error_msg)
                step_log["status"] = "error"
                step_log["error"] = str(e)
                break
            
            execution_log.append(step_log)
            
            # Get next node from edges
            edges = graph.get_edges(current_node)
            
            if not edges:
                state.log(f"No edges from node '{current_node}', ending workflow")
                break
            
            # Evaluate edges to find next node
            next_node = None
            
            # Check if we have conditional edges (edges with same condition_name)
            conditional_edges = {}
            for edge in edges:
                if edge.condition_name:
                    if edge.condition_name not in conditional_edges:
                        conditional_edges[edge.condition_name] = []
                    conditional_edges[edge.condition_name].append(edge)
            
            if conditional_edges:
                # Evaluate first condition (assuming all edges share the same condition)
                condition_name = list(conditional_edges.keys())[0]
                edges_list = conditional_edges[condition_name]
                
                # Resolve condition function
                condition_func = node_registry.get(condition_name)
                if condition_func is None:
                    state.log(f"Condition function '{condition_name}' not found")
                    break
                
                # Execute condition
                try:
                    if asyncio.iscoroutinefunction(condition_func):
                        condition_result = await condition_func(state)
                    else:
                        condition_result = condition_func(state)
                    
                    # Enforce bool conversion
                    condition_result = bool(condition_result)
                    
                    # Pick branch
                    matched = False
                    for edge in edges_list:
                        if edge.is_true_branch == condition_result:
                            next_node = edge.target
                            matched = True
                            branch = "True" if condition_result else "False"
                            state.log(f"Condition '{condition_name}' evaluated to {branch}, going to '{next_node}'")
                            break
                    
                    if not matched:
                        state.log(f"No branch matched for condition '{condition_name}'")
                        break
                        
                except Exception as e:
                    state.log(f"Error evaluating condition '{condition_name}': {e}")
                    break
            else:
                # No conditional edges, take first valid edge
                for edge in edges:
                    if edge.target == "END":
                        next_node = "END"
                        break
                    elif edge.target in graph.nodes:
                        next_node = edge.target
                        break
            
            if next_node == "END":
                state.log("Workflow completed")
                break
            
            if next_node is None:
                state.log(f"No valid next node found from '{current_node}', ending workflow")
                break
            
            current_node = next_node
        
        if iteration_count >= self.max_iterations:
            state.log(f"WARNING: Maximum iterations ({self.max_iterations}) reached")
        
        return {
            "final_state": state.data,
            "logs": state.logs,
            "execution_log": execution_log,
            "iterations": iteration_count
        }


# Global runner instance
runner = WorkflowRunner()

