"""
State management for workflow execution.
Simple dict-like wrapper that flows through nodes.
"""

from typing import Any, Dict


class State:
    """Simple state wrapper that flows through workflow nodes."""
    
    def __init__(self, initial_data: Dict[str, Any] = None):
        self.data = initial_data or {}
        self.logs: list = []
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get a value from state."""
        return self.data.get(key, default)
    
    def set(self, key: str, value: Any) -> None:
        """Set a value in state."""
        self.data[key] = value
    
    def update(self, updates: Dict[str, Any]) -> None:
        """Update state with multiple values."""
        self.data.update(updates)
    
    def log(self, message: str) -> None:
        """Add a log entry."""
        self.logs.append(message)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert state to dictionary."""
        return {
            "data": self.data,
            "logs": self.logs
        }
    
    def __getitem__(self, key: str) -> Any:
        """Allow dict-like access."""
        return self.data[key]
    
    def __setitem__(self, key: str, value: Any) -> None:
        """Allow dict-like assignment."""
        self.data[key] = value
    
    def __contains__(self, key: str) -> bool:
        """Check if key exists."""
        return key in self.data

