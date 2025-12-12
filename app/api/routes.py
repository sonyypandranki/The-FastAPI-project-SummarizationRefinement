"""
FastAPI routes for workflow engine.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
import uuid
from app.engine.graph import Graph
from app.engine.runner import runner

# In-memory storage
GRAPHS: Dict[str, Graph] = {}
RUNS: Dict[str, Dict[str, Any]] = {}

router = APIRouter()


# Request/Response models
class CreateGraphRequest(BaseModel):
    nodes: Dict[str, str]  # node_name -> function_name
    edges: Dict[str, Any]  # from_node -> edge definitions
    start: str  # start node name


class CreateGraphResponse(BaseModel):
    graph_id: str


class RunGraphRequest(BaseModel):
    graph_id: str
    initial_state: Dict[str, Any]


class RunGraphResponse(BaseModel):
    run_id: str
    final_state: Dict[str, Any]
    logs: List[str]
    execution_log: List[Dict[str, Any]]
    iterations: int


class StateResponse(BaseModel):
    run_id: str
    state: Dict[str, Any]
    logs: List[str]
    execution_log: List[Dict[str, Any]]
    status: str


@router.post("/graph/create", response_model=CreateGraphResponse)
async def create_graph(request: CreateGraphRequest):
    """Create a new workflow graph."""
    # Validate that start node exists
    if request.start not in request.nodes and request.start != "END":
        raise HTTPException(
            status_code=400,
            detail=f"Start node '{request.start}' does not exist in nodes"
        )
    
    # Validate edges reference valid nodes
    def validate_edge_target(target: Any, from_node: str) -> None:
        """Recursively validate edge targets."""
        if isinstance(target, str):
            if target not in request.nodes and target != "END":
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid edge from '{from_node}' to '{target}'. Node does not exist."
                )
        elif isinstance(target, dict):
            if "condition" in target:
                # Validate condition function exists (or will be registered)
                condition_name = target.get("condition")
                if not condition_name:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Condition name missing in edge from '{from_node}'"
                    )
                # Validate true/false targets
                true_target = target.get("true")
                false_target = target.get("false", "END")
                if true_target:
                    validate_edge_target(true_target, from_node)
                if false_target:
                    validate_edge_target(false_target, from_node)
            else:
                # Simple dict edge
                edge_target = target.get("target") or target.get("to")
                if edge_target:
                    validate_edge_target(edge_target, from_node)
    
    # Validate all edges
    for from_node, edge_def in request.edges.items():
        if from_node not in request.nodes:
            raise HTTPException(
                status_code=400,
                detail=f"Edge source node '{from_node}' does not exist in nodes"
            )
        
        # Handle list of edges or single edge
        edge_list = edge_def if isinstance(edge_def, list) else [edge_def]
        for edge in edge_list:
            validate_edge_target(edge, from_node)
    
    graph_id = str(uuid.uuid4())
    
    graph = Graph(
        graph_id=graph_id,
        nodes=request.nodes,
        edges=request.edges,
        start_node=request.start
    )
    
    GRAPHS[graph_id] = graph
    
    return CreateGraphResponse(graph_id=graph_id)


@router.post("/graph/run", response_model=RunGraphResponse)
async def run_graph(request: RunGraphRequest):
    """Run a workflow graph."""
    if request.graph_id not in GRAPHS:
        raise HTTPException(status_code=404, detail=f"Graph '{request.graph_id}' not found")
    
    graph = GRAPHS[request.graph_id]
    run_id = str(uuid.uuid4())
    
    # Execute workflow
    result = await runner.run(graph, request.initial_state)
    
    # Store run
    # Status can be: "created", "running", "completed", "failed"
    # For now, we only support synchronous execution, so status is always "completed"
    RUNS[run_id] = {
        "graph_id": request.graph_id,
        "final_state": result["final_state"],
        "logs": result["logs"],
        "execution_log": result["execution_log"],
        "iterations": result["iterations"],
        "status": "completed"
    }
    
    return RunGraphResponse(
        run_id=run_id,
        final_state=result["final_state"],
        logs=result["logs"],
        execution_log=result["execution_log"],
        iterations=result["iterations"]
    )


@router.get("/graph/state/{run_id}", response_model=StateResponse)
async def get_run_state(run_id: str):
    """Get state and logs of a workflow run."""
    if run_id not in RUNS:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found")
    
    run_data = RUNS[run_id]
    
    return StateResponse(
        run_id=run_id,
        state=run_data["final_state"],
        logs=run_data["logs"],
        execution_log=run_data["execution_log"],
        status=run_data["status"]
    )


@router.get("/graph/list")
async def list_graphs():
    """List all created graphs."""
    return {
        "graphs": [
            {
                "graph_id": graph_id,
                "start_node": graph.start_node,
                "nodes": list(graph.nodes.keys())
            }
            for graph_id, graph in GRAPHS.items()
        ]
    }


@router.get("/graph/{graph_id}")
async def get_graph(graph_id: str):
    """Get graph definition."""
    if graph_id not in GRAPHS:
        raise HTTPException(status_code=404, detail=f"Graph '{graph_id}' not found")
    
    graph = GRAPHS[graph_id]
    return {
        "graph_id": graph.graph_id,
        "nodes": graph.nodes,
        "edges": graph.edges,
        "start": graph.start_node
    }

