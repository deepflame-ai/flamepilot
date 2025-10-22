"""Tool execution engine.

This module handles the execution of tools called by agents.
"""

import asyncio
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from .registry import get_registry


class ToolExecutionResult(BaseModel):
    """Result of a tool execution."""
    tool_name: str
    call_id: str
    status: str  # "success", "error", "timeout"
    execution_time: float
    result: Optional[Any] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ToolExecutor:
    """Processes tool calls from agent responses."""

    def __init__(self, session_id: str):
        self.session_id = session_id
        self.registry = get_registry()

        # Ensure tools are auto-discovered
        if not hasattr(self.registry, '_auto_discovered') or not self.registry._auto_discovered:
            self.registry.auto_discover_tools()

    async def process_tool_calls(self, tool_calls: List[Dict[str, Any]]) -> List[ToolExecutionResult]:
        """Process a list of tool calls and return results."""
        results = []

        print(f"\n[DEBUG in tool_executor] {tool_calls=}\n")

        for tool_call in tool_calls:
            tool_name = tool_call.get('name')
            tool_args = tool_call.get('arguments', {})

            start_time = asyncio.get_event_loop().time()

            tool_info = self.registry.get_tool(tool_name) if tool_name else None

            if tool_info:
                try:
                    # Execute the tool function
                    result = await self._execute_tool(tool_info, tool_args)
                    execution_time = asyncio.get_event_loop().time() - start_time

                    results.append(ToolExecutionResult(
                        tool_name=tool_name or '',
                        call_id=tool_call.get('id', ''),
                        status="success",
                        execution_time=execution_time,
                        result=result
                    ))
                except Exception as e:
                    execution_time = asyncio.get_event_loop().time() - start_time
                    results.append(ToolExecutionResult(
                        tool_name=tool_name or '',
                        call_id=tool_call.get('id', ''),
                        status="error",
                        execution_time=execution_time,
                        error=str(e)
                    ))
            else:
                execution_time = asyncio.get_event_loop().time() - start_time
                results.append(ToolExecutionResult(
                    tool_name=tool_name or '',
                    call_id=tool_call.get('id', ''),
                    status="error",
                    execution_time=execution_time,
                    error=f"Tool '{tool_name}' not found"
                ))

        return results

    async def _execute_tool(self, tool_info, args: Dict[str, Any]) -> Any:
        """Execute a tool function with given arguments."""
        tool_func = tool_info.function

        # Inject session_id for session-aware tools
        if tool_info.requires_session:
            if tool_info.name == 'todoread':
                args['session_id'] = self.session_id
            elif tool_info.name == 'todowrite':
                # For todowrite, session_id is the first parameter
                return tool_func(self.session_id, **args)

        # Execute based on async/sync nature
        try:
            if tool_info.is_async:
                return await tool_func(**args)
            elif tool_info.name in ['todowrite', 'todoread']:
                # Execute todo tools synchronously to avoid import/threading issues
                return tool_func(**args)
            else:
                # Run in thread pool for other synchronous functions
                loop = asyncio.get_event_loop()
                return await loop.run_in_executor(None, lambda: tool_func(**args))
        except TypeError as e:
            if 'missing' in str(e) and 'required positional argument' in str(e):
                return {"status": "error", "error_message": f"Tool {tool_info.name} called with missing arguments: {str(e)}"}
            return {"status": "error", "error_message": str(e)}
        except Exception as e:
            return {"status": "error", "error_message": str(e)}


__all__ = ["ToolExecutor"]