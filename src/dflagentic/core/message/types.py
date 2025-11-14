"""Message types and schemas for the message processing pipeline.

This module defines the data models and types used for message processing
throughout the system.
"""

from typing import Any, Dict, Optional, List, Union
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum


class MessageType(str, Enum):
    """Types of messages in the system."""
    USER_INPUT = "user_input"
    AGENT_QUERY = "agent_query"
    SYSTEM_MESSAGE = "system_message"
    TOOL_RESULT = "tool_result"
    ERROR_MESSAGE = "error_message"
    COMMAND = "command"


class MessageRole(str, Enum):
    """Roles for messages in conversations."""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL = "tool"


class MessageMetadata(BaseModel):
    """Metadata associated with messages."""
    timestamp: datetime = Field(default_factory=datetime.now)
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    agent_name: Optional[str] = None
    message_id: Optional[str] = None
    parent_message_id: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    source: Optional[str] = None  # "cli", "api", "test", etc.
    extra: Dict[str, Any] = Field(default_factory=dict)


class BaseMessage(BaseModel):
    """Base class for all message types."""
    type: MessageType
    role: MessageRole
    content: str
    metadata: MessageMetadata = Field(default_factory=MessageMetadata)

    class Config:
        use_enum_values = True


class UserInputMessage(BaseMessage):
    """Raw user input message."""
    type: MessageType = MessageType.USER_INPUT
    role: MessageRole = MessageRole.USER

    # Additional fields for user input
    raw_input: str
    is_command: bool = False
    command_name: Optional[str] = None


class AgentQueryMessage(BaseMessage):
    """Processed query message for agent processing."""
    type: MessageType = MessageType.AGENT_QUERY
    role: MessageRole = MessageRole.USER

    # Additional fields for agent queries
    original_input: str
    file_context: Optional[str] = None
    has_file_context: bool = False
    context_files: List[str] = Field(default_factory=list)
    processed_content: str  # The final content sent to agent


class SystemMessage(BaseMessage):
    """System-generated message."""
    type: MessageType = MessageType.SYSTEM_MESSAGE
    role: MessageRole = MessageRole.SYSTEM

    # Additional fields for system messages
    severity: str = "info"  # "info", "warning", "error", "debug"
    category: Optional[str] = None  # "startup", "shutdown", "config", etc.


class ToolResultMessage(BaseMessage):
    """Message containing tool execution results."""
    type: MessageType = MessageType.TOOL_RESULT
    role: MessageRole = MessageRole.TOOL

    # Additional fields for tool results
    tool_name: str
    tool_args: Dict[str, Any] = Field(default_factory=dict)
    execution_time: Optional[float] = None
    success: bool = True
    error_message: Optional[str] = None
    result_data: Optional[Any] = None


class ErrorMessage(BaseMessage):
    """Error message."""
    type: MessageType = MessageType.ERROR_MESSAGE
    role: MessageRole = MessageRole.SYSTEM

    # Additional fields for errors
    error_type: str  # "validation", "execution", "network", "configuration", etc.
    error_code: Optional[str] = None
    recoverable: bool = False
    suggested_action: Optional[str] = None


class CommandMessage(BaseMessage):
    """Command message for CLI commands."""
    type: MessageType = MessageType.COMMAND
    role: MessageRole = MessageRole.USER

    # Additional fields for commands
    command_name: str
    command_args: List[str] = Field(default_factory=list)
    command_kwargs: Dict[str, Any] = Field(default_factory=dict)


# Union type for all message types
Message = Union[
    UserInputMessage,
    AgentQueryMessage,
    SystemMessage,
    ToolResultMessage,
    ErrorMessage,
    CommandMessage
]


class MessageValidationResult(BaseModel):
    """Result of message validation."""
    is_valid: bool
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    sanitized_message: Optional[Message] = None


class MessageProcessingContext(BaseModel):
    """Context for message processing operations."""
    session_id: str
    user_id: str
    agent_name: Optional[str] = None
    max_content_length: int = 100000  # 100KB default
    allow_file_context: bool = True
    sanitize_input: bool = True
    file_context: Optional[str] = None
    context_files: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


__all__ = [
    "MessageType",
    "MessageRole",
    "MessageMetadata",
    "BaseMessage",
    "UserInputMessage",
    "AgentQueryMessage",
    "SystemMessage",
    "ToolResultMessage",
    "ErrorMessage",
    "CommandMessage",
    "Message",
    "MessageValidationResult",
    "MessageProcessingContext"
]