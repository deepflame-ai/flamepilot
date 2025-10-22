"""Tool types and schemas for the tool registry system.

This module defines the data models and types used by the tool system.
"""

from typing import Any, Dict, Optional, List, Callable, Union
from pydantic import BaseModel, Field
from enum import Enum


class ToolCategory(str, Enum):
    """Categories of tools available in the system."""
    FILE_SYSTEM = "file_system"
    CODE_ANALYSIS = "code_analysis"
    DATA_PROCESSING = "data_processing"
    SYSTEM_INFO = "system_info"
    CFD_SIMULATION = "cfd_simulation"
    SESSION_MANAGEMENT = "session_management"
    UTILITY = "utility"


class ToolCapability(str, Enum):
    """Capabilities that tools may provide."""
    READ_FILES = "read_files"
    WRITE_FILES = "write_files"
    EXECUTE_COMMANDS = "execute_commands"
    SEARCH_CONTENT = "search_content"
    MANAGE_SESSIONS = "manage_sessions"
    RUN_SIMULATIONS = "run_simulations"
    PROCESS_DATA = "process_data"
    SYSTEM_INFO = "system_info"


class ToolParameter(BaseModel):
    """Definition of a tool parameter."""
    name: str
    type: str = "string"  # "string", "integer", "boolean", "array", "object"
    description: str
    required: bool = False
    default: Optional[Any] = None
    enum: Optional[List[str]] = None
    minimum: Optional[Union[int, float]] = None
    maximum: Optional[Union[int, float]] = None


class ToolSchema(BaseModel):
    """Schema definition for a tool."""
    name: str
    description: str
    category: ToolCategory
    capabilities: List[ToolCapability] = Field(default_factory=list)
    parameters: Dict[str, ToolParameter] = Field(default_factory=dict)
    returns: Dict[str, Any] = Field(default_factory=dict)
    examples: List[Dict[str, Any]] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ToolInfo(BaseModel):
    """Information about a registered tool."""
    name: str
    function: Callable
    tool_schema: ToolSchema
    module: str
    version: str = "1.0.0"
    is_async: bool = False
    requires_session: bool = False
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ToolExecutionContext(BaseModel):
    """Context for tool execution."""
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    timeout: int = 30000  # 30 seconds default
    working_directory: Optional[str] = None
    environment: Dict[str, str] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ToolResult(BaseModel):
    """Result of a tool execution."""
    tool_name: str
    call_id: str
    status: str  # "success", "error", "timeout", "cancelled"
    execution_time: float
    result: Optional[Any] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


__all__ = [
    "ToolCategory",
    "ToolCapability",
    "ToolParameter",
    "ToolSchema",
    "ToolInfo",
    "ToolExecutionContext",
    "ToolResult"
]