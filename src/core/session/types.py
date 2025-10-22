"""Session-related type definitions and Pydantic models.

This module contains all type definitions and data models for session processing.
"""

from typing import Any, Dict, Optional, List
from pydantic import BaseModel, Field
from datetime import datetime


class SessionInfo(BaseModel):
    """Information about a session."""
    session_id: str
    user_id: str
    app_name: str
    created_at: datetime = Field(default_factory=datetime.now)
    last_active: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SessionState(BaseModel):
    """Current state of a session."""
    current_agent: str = "openfoam_agent"
    todos: List[Dict[str, Any]] = Field(default_factory=list)
    context: Dict[str, Any] = Field(default_factory=dict)
    last_updated: datetime = Field(default_factory=datetime.now)


class AgentCallRequest(BaseModel):
    """Request to call an agent."""
    user_id: str
    session_id: str
    query: str
    agent_name: Optional[str] = None
    streaming: bool = False
    context: Optional[Dict[str, Any]] = None


class AgentCallResponse(BaseModel):
    """Response from an agent call."""
    response: str
    session_id: str
    agent_name: str
    execution_time: float
    tool_calls: int = 0
    iterations: int = 0
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ToolExecutionResult(BaseModel):
    """Result of a tool execution."""
    tool_name: str
    call_id: str
    status: str  # "success", "error", "timeout"
    execution_time: float
    result: Optional[Any] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


__all__ = [
    "SessionInfo",
    "SessionState",
    "AgentCallRequest",
    "AgentCallResponse",
    "ToolExecutionResult"
]