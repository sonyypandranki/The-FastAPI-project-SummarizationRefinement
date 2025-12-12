"""
Comprehensive test suite for the Workflow Engine project.
"""
import requests
import json
import time

BASE_URL = "http://localhost:8000"
results = []

def test(name, func):
    """Run a test and record results."""
    try:
        result = func()
        results.append(f"[PASS] {name}: PASSED")
        if result:
            print(f"   {result}")
        return True
    except Exception as e:
        results.append(f"[FAIL] {name}: FAILED - {str(e)}")
        print(f"   Error: {str(e)}")
        return False

def test_health():
    """Test server health endpoint."""
    response = requests.get(f"{BASE_URL}/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    return "Server is healthy"

def test_root():
    """Test root endpoint."""
    response = requests.get(f"{BASE_URL}/")
    assert response.status_code == 200
    data = response.json()
    assert "endpoints" in data
    return f"API version: {data.get('version')}"

def test_graph_creation():
    """Test graph creation."""
    payload = {
        "nodes": {
            "split_text": "split_text",
            "summarize_chunks": "summarize_chunks",
            "merge_summaries": "merge_summaries",
            "refine_summary": "refine_summary"
        },
        "edges": {
            "split_text": "summarize_chunks",
            "summarize_chunks": "merge_summaries",
            "merge_summaries": "refine_summary",
            "refine_summary": {
                "condition": "summary_too_long",
                "true": "refine_summary",
                "false": "END"
            }
        },
        "start": "split_text"
    }
    response = requests.post(f"{BASE_URL}/api/graph/create", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "graph_id" in data
    return f"Graph ID: {data['graph_id']}"

def test_invalid_edge_validation():
    """Test that invalid edges are rejected."""
    payload = {
        "nodes": {"test_node": "split_text"},
        "edges": {"test_node": "nonexistent_node"},
        "start": "test_node"
    }
    response = requests.post(f"{BASE_URL}/api/graph/create", json=payload)
    assert response.status_code == 400
    return "Invalid edge correctly rejected"

def test_workflow_execution():
    """Test workflow execution."""
    # First create a graph
    payload = {
        "nodes": {
            "split_text": "split_text",
            "summarize_chunks": "summarize_chunks",
            "merge_summaries": "merge_summaries",
            "refine_summary": "refine_summary"
        },
        "edges": {
            "split_text": "summarize_chunks",
            "summarize_chunks": "merge_summaries",
            "merge_summaries": "refine_summary",
            "refine_summary": {
                "condition": "summary_too_long",
                "true": "refine_summary",
                "false": "END"
            }
        },
        "start": "split_text"
    }
    graph_response = requests.post(f"{BASE_URL}/api/graph/create", json=payload)
    graph_id = graph_response.json()["graph_id"]
    
    # Now run the workflow
    run_payload = {
        "graph_id": graph_id,
        "initial_state": {
            "text": "This is a comprehensive test article that demonstrates the full workflow capabilities. It contains multiple sentences and paragraphs that need to be processed through the summarization pipeline. The workflow will split this text, summarize each chunk, merge the summaries, and then refine until the desired length is achieved.",
            "chunk_size": 100,
            "max_summary_length": 30
        }
    }
    response = requests.post(f"{BASE_URL}/api/graph/run", json=run_payload)
    assert response.status_code == 200
    data = response.json()
    assert "run_id" in data
    assert "final_state" in data
    assert "logs" in data
    assert "iterations" in data
    assert data["iterations"] > 0
    return f"Run ID: {data['run_id']}, Iterations: {data['iterations']}, Final words: {data['final_state'].get('current_summary_word_count', 0)}"

def test_state_retrieval():
    """Test state retrieval endpoint."""
    # Create and run a workflow first
    graph_payload = {
        "nodes": {
            "split_text": "split_text",
            "summarize_chunks": "summarize_chunks",
            "merge_summaries": "merge_summaries",
            "refine_summary": "refine_summary"
        },
        "edges": {
            "split_text": "summarize_chunks",
            "summarize_chunks": "merge_summaries",
            "merge_summaries": "refine_summary",
            "refine_summary": {
                "condition": "summary_too_long",
                "true": "refine_summary",
                "false": "END"
            }
        },
        "start": "split_text"
    }
    graph_response = requests.post(f"{BASE_URL}/api/graph/create", json=graph_payload)
    graph_id = graph_response.json()["graph_id"]
    
    run_payload = {
        "graph_id": graph_id,
        "initial_state": {
            "text": "Test text for state retrieval",
            "chunk_size": 50,
            "max_summary_length": 10
        }
    }
    run_response = requests.post(f"{BASE_URL}/api/graph/run", json=run_payload)
    run_id = run_response.json()["run_id"]
    
    # Now retrieve state
    response = requests.get(f"{BASE_URL}/api/graph/state/{run_id}")
    assert response.status_code == 200
    data = response.json()
    assert "state" in data
    assert "logs" in data
    assert "status" in data
    assert data["status"] == "completed"
    return f"Status: {data['status']}, Logs: {len(data['logs'])} entries"

def test_graph_list():
    """Test graph listing."""
    response = requests.get(f"{BASE_URL}/api/graph/list")
    assert response.status_code == 200
    data = response.json()
    assert "graphs" in data
    return f"Found {len(data['graphs'])} graph(s)"

def test_looping_logic():
    """Test that looping works correctly."""
    graph_payload = {
        "nodes": {
            "split_text": "split_text",
            "summarize_chunks": "summarize_chunks",
            "merge_summaries": "merge_summaries",
            "refine_summary": "refine_summary"
        },
        "edges": {
            "split_text": "summarize_chunks",
            "summarize_chunks": "merge_summaries",
            "merge_summaries": "refine_summary",
            "refine_summary": {
                "condition": "summary_too_long",
                "true": "refine_summary",
                "false": "END"
            }
        },
        "start": "split_text"
    }
    graph_response = requests.post(f"{BASE_URL}/api/graph/create", json=graph_payload)
    graph_id = graph_response.json()["graph_id"]
    
    # Use text that will require multiple refinements
    run_payload = {
        "graph_id": graph_id,
        "initial_state": {
            "text": "This is a very long text that will require multiple refinement iterations. It needs to be compressed significantly to meet the target length requirement. The workflow should loop through the refinement process until the summary is short enough. Each iteration should reduce the word count until it meets the maximum allowed length.",
            "chunk_size": 60,
            "max_summary_length": 15
        }
    }
    response = requests.post(f"{BASE_URL}/api/graph/run", json=run_payload)
    data = response.json()
    
    final_count = data["final_state"].get("current_summary_word_count", 0)
    max_allowed = data["final_state"].get("max_summary_length", 0)
    
    assert final_count <= max_allowed, f"Final count {final_count} should be <= {max_allowed}"
    assert data["iterations"] >= 4, "Should have multiple iterations for looping"
    
    # Check logs for refinement steps
    refinement_logs = [log for log in data["logs"] if "Refined summary" in log]
    assert len(refinement_logs) > 0, "Should have refinement steps"
    
    return f"Iterations: {data['iterations']}, Final: {final_count} words (max: {max_allowed})"

def test_condition_evaluation():
    """Test conditional routing."""
    graph_payload = {
        "nodes": {
            "split_text": "split_text",
            "summarize_chunks": "summarize_chunks",
            "merge_summaries": "merge_summaries",
            "refine_summary": "refine_summary"
        },
        "edges": {
            "split_text": "summarize_chunks",
            "summarize_chunks": "merge_summaries",
            "merge_summaries": "refine_summary",
            "refine_summary": {
                "condition": "summary_too_long",
                "true": "refine_summary",
                "false": "END"
            }
        },
        "start": "split_text"
    }
    graph_response = requests.post(f"{BASE_URL}/api/graph/create", json=graph_payload)
    graph_id = graph_response.json()["graph_id"]
    
    # Test with text that's already short enough
    run_payload = {
        "graph_id": graph_id,
        "initial_state": {
            "text": "Short text",
            "chunk_size": 100,
            "max_summary_length": 50
        }
    }
    response = requests.post(f"{BASE_URL}/api/graph/run", json=run_payload)
    data = response.json()
    
    # Check that condition was evaluated
    condition_logs = [log for log in data["logs"] if "Condition" in log and "evaluated" in log]
    assert len(condition_logs) > 0, "Should have condition evaluation logs"
    
    return f"Condition evaluated {len(condition_logs)} time(s)"

def main():
    """Run all tests."""
    print("=" * 60)
    print("COMPREHENSIVE PROJECT TEST SUITE")
    print("=" * 60)
    print()
    
    # Wait a moment for server to be ready
    time.sleep(1)
    
    # Run all tests
    test("1. Server Health", test_health)
    test("2. Root Endpoint", test_root)
    test("3. Graph Creation", test_graph_creation)
    test("4. Edge Validation", test_invalid_edge_validation)
    test("5. Workflow Execution", test_workflow_execution)
    test("6. State Retrieval", test_state_retrieval)
    test("7. Graph List", test_graph_list)
    test("8. Looping Logic", test_looping_logic)
    test("9. Condition Evaluation", test_condition_evaluation)
    
    print()
    print("=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    for result in results:
        print(result)
    
    passed = len([r for r in results if "[PASS]" in r])
    total = len(results)
    print()
    print(f"Results: {passed}/{total} tests passed ({int(passed/total*100)}%)")
    print()
    
    if passed == total:
        print("*** ALL TESTS PASSED! Project is fully functional! ***")
    else:
        print("WARNING: Some tests failed. Please review the errors above.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)

