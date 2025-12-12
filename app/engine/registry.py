"""
Registry for tools and nodes.
"""

from typing import Callable, Dict, Any, Optional
import asyncio


class ToolRegistry:
    """Registry for tools that can be called by nodes."""
    
    def __init__(self):
        self.tools: Dict[str, Callable] = {}
    
    def register(self, name: str, fn: Callable) -> None:
        """Register a tool function."""
        self.tools[name] = fn
    
    def call(self, name: str, *args, **kwargs) -> Any:
        """Call a registered tool."""
        if name not in self.tools:
            raise ValueError(f"Tool '{name}' not found in registry")
        return self.tools[name](*args, **kwargs)
    
    async def call_async(self, name: str, *args, **kwargs) -> Any:
        """Call a registered tool asynchronously."""
        if name not in self.tools:
            raise ValueError(f"Tool '{name}' not found in registry")
        fn = self.tools[name]
        if asyncio.iscoroutinefunction(fn):
            return await fn(*args, **kwargs)
        else:
            # Run sync function in executor
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(None, lambda: fn(*args, **kwargs))


class NodeRegistry:
    """Registry for workflow nodes."""
    
    def __init__(self):
        self.nodes: Dict[str, Callable] = {}
    
    def register(self, name: str, fn: Callable) -> None:
        """Register a node function."""
        self.nodes[name] = fn
    
    def get(self, name: str) -> Optional[Callable]:
        """Get a registered node."""
        return self.nodes.get(name)
    
    def has(self, name: str) -> bool:
        """Check if a node is registered."""
        return name in self.nodes


# Global registries
tool_registry = ToolRegistry()
node_registry = NodeRegistry()

