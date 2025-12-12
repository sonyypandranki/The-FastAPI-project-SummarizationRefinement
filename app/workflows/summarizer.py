"""
Option B: Summarization + Refinement Workflow
Implements the summarization workflow with looping logic.
"""

from app.engine.state import State
from app.engine.registry import node_registry, tool_registry


# Configuration
DEFAULT_CHUNK_SIZE = 500  # characters per chunk
DEFAULT_MAX_SUMMARY_LENGTH = 100  # words
DEFAULT_REFINEMENT_RATIO = 0.7  # compress to 70% of original


def split_text(state: State) -> None:
    """Split input text into chunks of fixed size."""
    # Support both "text" and "input_text" for flexibility
    text = state.get("text") or state.get("input_text") or ""
    chunk_size = state.get("chunk_size", DEFAULT_CHUNK_SIZE)
    
    if not text:
        state.log("WARNING: No 'text' or 'input_text' found in state")
        state.set("chunks", [])
        return
    
    chunks = []
    for i in range(0, len(text), chunk_size):
        chunk = text[i:i + chunk_size]
        chunks.append(chunk)
    
    state.set("chunks", chunks)
    state.set("num_chunks", len(chunks))
    state.log(f"Split text into {len(chunks)} chunks")


def summarize_chunks(state: State) -> None:
    """Summarize each chunk (simple rule-based: first 20 words)."""
    chunks = state.get("chunks", [])
    
    if not chunks:
        state.log("WARNING: No chunks found in state")
        state.set("chunk_summaries", [])
        return
    
    summaries = []
    for i, chunk in enumerate(chunks):
        # Simple summarization: take first 20 words
        words = chunk.split()[:20]
        summary = " ".join(words)
        summaries.append(summary)
        state.log(f"Summarized chunk {i+1}: {len(summary)} characters")
    
    state.set("chunk_summaries", summaries)
    state.log(f"Generated {len(summaries)} chunk summaries")


def merge_summaries(state: State) -> None:
    """Merge all chunk summaries into a single summary."""
    chunk_summaries = state.get("chunk_summaries", [])
    
    if not chunk_summaries:
        state.log("WARNING: No chunk summaries found in state")
        state.set("merged_summary", "")
        return
    
    merged = " ".join(chunk_summaries)
    state.set("merged_summary", merged)
    word_count = len(merged.split())
    state.set("current_summary_word_count", word_count)
    state.log(f"Merged summaries: {word_count} words")


def refine_summary(state: State) -> None:
    """Refine summary by compressing it (reduce by 30%)."""
    merged_summary = state.get("merged_summary", "")
    
    if not merged_summary:
        state.log("WARNING: No merged_summary found in state")
        state.set("refined_summary", "")
        return
    
    # Simple refinement: compress by removing less important words
    # Strategy: keep first 70% of words
    words = merged_summary.split()
    target_length = int(len(words) * DEFAULT_REFINEMENT_RATIO)
    
    if target_length < 1:
        target_length = 1
    
    refined_words = words[:target_length]
    refined_summary = " ".join(refined_words)
    
    state.set("refined_summary", refined_summary)
    state.set("merged_summary", refined_summary)  # Update merged_summary for next iteration
    word_count = len(refined_summary.split())
    state.set("current_summary_word_count", word_count)
    state.log(f"Refined summary: {word_count} words (compressed from {len(words)} words)")


def summary_too_long(state: State) -> bool:
    """Check if summary is too long (condition for looping)."""
    word_count = state.get("current_summary_word_count", 0)
    max_length = state.get("max_summary_length", DEFAULT_MAX_SUMMARY_LENGTH)
    
    is_too_long = word_count > max_length
    state.log(f"Checking summary length: {word_count} words (max: {max_length}) -> {'too long' if is_too_long else 'OK'}")
    return is_too_long


def register_summarizer_nodes():
    """Register all summarizer workflow nodes and tools."""
    # Register nodes
    node_registry.register("split_text", split_text)
    node_registry.register("summarize_chunks", summarize_chunks)
    node_registry.register("merge_summaries", merge_summaries)
    node_registry.register("refine_summary", refine_summary)
    node_registry.register("summary_too_long", summary_too_long)
    
    # Also register as tools if needed
    tool_registry.register("split_text", split_text)
    tool_registry.register("summarize_chunks", summarize_chunks)
    tool_registry.register("merge_summaries", merge_summaries)
    tool_registry.register("refine_summary", refine_summary)
    tool_registry.register("summary_too_long", summary_too_long)


# Auto-register on import
register_summarizer_nodes()

