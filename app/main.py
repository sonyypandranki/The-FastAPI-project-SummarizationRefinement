"""
FastAPI main application.
"""

from fastapi import FastAPI
from app.api import routes
import app.workflows.summarizer  # Import to register nodes

app = FastAPI(
    title="Workflow Engine API",
    description="A workflow engine with summarization and refinement capabilities",
    version="1.0.0"
)

# Include routers
app.include_router(routes.router, prefix="/api", tags=["workflow"])


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Workflow Engine API",
        "version": "1.0.0",
        "endpoints": {
            "create_graph": "POST /api/graph/create",
            "run_graph": "POST /api/graph/run",
            "get_state": "GET /api/graph/state/{run_id}",
            "list_graphs": "GET /api/graph/list",
            "get_graph": "GET /api/graph/{graph_id}"
        }
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}

