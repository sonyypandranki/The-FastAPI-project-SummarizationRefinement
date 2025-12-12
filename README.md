# Workflow Engine + Option B (Summarization + Refinement)

A production-style FastAPI backend project implementing a workflow engine with a summarization and refinement agent (Option B workflow).

## 🚀 Features

- **Graph Engine**: Simple but powerful workflow engine supporting:
  - Nodes as Python async functions
  - Shared state flowing through nodes
  - Conditional routing (branching)
  - Looping until conditions are met
  - Execution logging
  - In-memory graph and run storage

- **Tool Registry**: Centralized registry for tools and nodes

- **Option B Workflow**: Complete summarization workflow with:
  - Text splitting into chunks
  - Chunk summarization
  - Summary merging
  - Summary refinement with compression
  - Looping until summary length is acceptable

## 📁 Project Structure

```
app/
   main.py                 # FastAPI application entry point
   api/
      routes.py            # API endpoints
   engine/
      graph.py             # Graph definition class
      runner.py             # Workflow execution engine
      registry.py           # Tool and node registries
      state.py              # State management
   workflows/
      summarizer.py         # Option B workflow implementation
README.md
requirements.txt
```

## 🛠️ Installation

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the server:**
   ```bash
   uvicorn app.main:app --reload
   ```

   The API will be available at `http://localhost:8000`

3. **View API documentation:**
   - Swagger UI: `http://localhost:8000/docs`
   - ReDoc: `http://localhost:8000/redoc`

## 📡 API Endpoints

### POST `/api/graph/create`
Create a new workflow graph.

**Request:**
```json
{
  "nodes": {
    "split_text": "split_text",
    "summarize_chunks": "summarize_chunks",
    "merge_summaries": "merge_summaries",
    "refine_summary": "refine_summary",
    "summary_too_long": "summary_too_long"
  },
  "edges": {
    "split_text": ["summarize_chunks"],
    "summarize_chunks": ["merge_summaries"],
    "merge_summaries": [
      {
        "condition": "summary_too_long",
        "true": "refine_summary",
        "false": "END"
      }
    ],
    "refine_summary": [
      {
        "condition": "summary_too_long",
        "true": "refine_summary",
        "false": "END"
      }
    ]
  },
  "start": "split_text"
}
```

**Response:**
```json
{
  "graph_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

### POST `/api/graph/run`
Execute a workflow graph.

**Request:**
```json
{
  "graph_id": "550e8400-e29b-41d4-a716-446655440000",
  "initial_state": {
    "input_text": "Your long text here...",
    "chunk_size": 500,
    "max_summary_length": 100
  }
}
```

**Response:**
```json
{
  "run_id": "660e8400-e29b-41d4-a716-446655440001",
  "final_state": {
    "input_text": "...",
    "chunks": [...],
    "merged_summary": "...",
    "current_summary_word_count": 85
  },
  "logs": ["Starting workflow...", ...],
  "execution_log": [...],
  "iterations": 5
}
```

### GET `/api/graph/state/{run_id}`
Get the state and logs of a workflow run.

### GET `/api/graph/list`
List all created graphs.

### GET `/api/graph/{graph_id}`
Get the definition of a specific graph.

## 🔄 Option B Workflow Details

The Option B workflow implements a summarization and refinement process:

1. **split_text**: Splits input text into fixed-size chunks (default: 500 characters)
2. **summarize_chunks**: Summarizes each chunk (rule-based: first 20 words)
3. **merge_summaries**: Joins all chunk summaries into one
4. **refine_summary**: Compresses the summary by 30% (keeps first 70% of words)
5. **summary_too_long**: Condition check - returns True if word count > max_summary_length
6. **Looping**: The workflow loops between `merge_summaries` → `refine_summary` until the summary is short enough

### Workflow Flow:
```
split_text → summarize_chunks → merge_summaries → [check length]
                                              ↓
                                    [too long?]
                                    /          \
                                  YES          NO
                                  /            \
                          refine_summary      END
                                  ↓
                          [check length again]
                                  ↓
                          [loop if still too long]
```

## 🔀 Branching and Looping

### Conditional Edges
The engine supports conditional routing using edge definitions:
```json
{
  "condition": "summary_too_long",
  "true": "refine_summary",
  "false": "END"
}
```

- The condition function (`summary_too_long`) is called with the current state
- If it returns `True`, the workflow goes to the `"true"` target
- If it returns `False`, the workflow goes to the `"false"` target

### Looping
Looping is achieved by:
1. A condition function that checks if looping is needed
2. An edge that routes back to a previous node when the condition is true
3. The runner continues until the condition becomes false or max iterations is reached

The runner has a safety limit of 1000 iterations to prevent infinite loops.

## 🧪 Example Usage

### 1. Create the Option B Graph
```bash
curl -X POST "http://localhost:8000/api/graph/create" \
  -H "Content-Type: application/json" \
  -d '{
    "nodes": {
      "split_text": "split_text",
      "summarize_chunks": "summarize_chunks",
      "merge_summaries": "merge_summaries",
      "refine_summary": "refine_summary",
      "summary_too_long": "summary_too_long"
    },
    "edges": {
      "split_text": ["summarize_chunks"],
      "summarize_chunks": ["merge_summaries"],
      "merge_summaries": [{
        "condition": "summary_too_long",
        "true": "refine_summary",
        "false": "END"
      }],
      "refine_summary": [{
        "condition": "summary_too_long",
        "true": "refine_summary",
        "false": "END"
      }]
    },
    "start": "split_text"
  }'
```

### 2. Run the Graph
```bash
curl -X POST "http://localhost:8000/api/graph/run" \
  -H "Content-Type: application/json" \
  -d '{
    "graph_id": "<graph_id_from_step_1>",
    "initial_state": {
      "input_text": "This is a very long text that needs to be summarized. It contains many sentences and paragraphs that should be condensed into a shorter summary while preserving the key information...",
      "chunk_size": 100,
      "max_summary_length": 50
    }
  }'
```

## 🏗️ Architecture

### Async-Safe Design
- All node functions can be either sync or async
- The runner handles both types seamlessly
- Tool registry supports async tool calls

### State Management
- State flows through nodes as a dict-like object
- Each node can read and modify state
- Logs are automatically tracked

### Registry Pattern
- Centralized node and tool registration
- Easy to extend with new workflows
- Nodes are registered on import

## 🚧 Future Improvements

With more time, I would improve:

1. **Persistence**: Replace in-memory storage with a database (PostgreSQL/MongoDB)
2. **Error Handling**: More robust error recovery and retry mechanisms
3. **Parallel Execution**: Support for parallel node execution where dependencies allow
4. **Workflow Visualization**: Graph visualization UI
5. **Monitoring**: Metrics, tracing, and performance monitoring
6. **Authentication**: API key or OAuth authentication
7. **Workflow Templates**: Pre-defined workflow templates
8. **State Versioning**: Track state changes over time
9. **Distributed Execution**: Support for distributed workflow execution
10. **Better Summarization**: Replace rule-based summarization with LLM-based approaches
11. **Configuration Management**: External configuration files for workflows
12. **Testing**: Comprehensive unit and integration tests
13. **Documentation**: More detailed API documentation with examples
14. **Rate Limiting**: Protect API from abuse
15. **Caching**: Cache frequently used workflows and results

## 📝 License

This project is created for an AI Engineering Internship assignment.

