"""Message processing system for the agent framework.

This module provides a comprehensive message processing pipeline including:
- Message type definitions and validation
- Message parsing and formatting
- Content sanitization and security validation
- Command processing and routing
"""

from .types import (
    MessageType,
    MessageRole,
    MessageMetadata,
    BaseMessage,
    UserInputMessage,
    AgentQueryMessage,
    SystemMessage,
    ToolResultMessage,
    ErrorMessage,
    CommandMessage,
    Message,
    MessageValidationResult,
    MessageProcessingContext
)

from .processor import (
    MessageProcessor,
    get_message_processor,
    process_user_input
)

from .formatter import (
    MessageFormatter,
    get_message_formatter,
    format_message,
    format_message_for_logging
)

__all__ = [
    # Types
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
    "MessageProcessingContext",

    # Processor
    "MessageProcessor",
    "get_message_processor",
    "process_user_input",

    # Formatter
    "MessageFormatter",
    "get_message_formatter",
    "format_message",
    "format_message_for_logging"
]