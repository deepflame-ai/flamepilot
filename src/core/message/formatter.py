"""Message formatting and display logic.

This module handles formatting messages for display, logging, and output.
"""

import json
from typing import Any, Dict, Optional, Union
from datetime import datetime

from .types import (
    Message, MessageType, MessageRole,
    UserInputMessage, AgentQueryMessage, SystemMessage,
    ToolResultMessage, ErrorMessage, CommandMessage
)


class MessageFormatter:
    """Formats messages for display and output."""

    def __init__(self):
        self.max_preview_length = 200
        self.timestamp_format = "%Y-%m-%d %H:%M:%S"

    def format_for_display(self, message: Message, include_metadata: bool = False) -> str:
        """Format a message for display to users."""
        if isinstance(message, UserInputMessage):
            return self._format_user_input(message, include_metadata)
        elif isinstance(message, AgentQueryMessage):
            return self._format_agent_query(message, include_metadata)
        elif isinstance(message, SystemMessage):
            return self._format_system_message(message, include_metadata)
        elif isinstance(message, ToolResultMessage):
            return self._format_tool_result(message, include_metadata)
        elif isinstance(message, ErrorMessage):
            return self._format_error_message(message, include_metadata)
        elif isinstance(message, CommandMessage):
            return self._format_command_message(message, include_metadata)
        else:
            return f"[{message.type}] {message.content}"

    def format_for_logging(self, message: Message) -> str:
        """Format a message for logging purposes."""
        timestamp = message.metadata.timestamp.strftime(self.timestamp_format) if message.metadata.timestamp else "unknown"

        log_parts = [
            f"[{timestamp}]",
            f"[{message.role.upper()}]",
            f"[{message.type}]"
        ]

        if message.metadata.session_id:
            log_parts.append(f"[SESSION:{message.metadata.session_id[:8]}]")

        if message.metadata.user_id:
            log_parts.append(f"[USER:{message.metadata.user_id[:8]}]")

        log_parts.append(message.content[:self.max_preview_length])
        if len(message.content) > self.max_preview_length:
            log_parts[-1] += "..."

        return " ".join(log_parts)

    def format_for_json(self, message: Message) -> Dict[str, Any]:
        """Format a message as a JSON-serializable dictionary."""
        return message.model_dump()

    def _format_user_input(self, message: UserInputMessage, include_metadata: bool) -> str:
        """Format user input message."""
        if message.is_command:
            return f"Command: {message.raw_input}"
        else:
            return f"Query: {message.content}"

    def _format_agent_query(self, message: AgentQueryMessage, include_metadata: bool) -> str:
        """Format agent query message."""
        result = f"Agent Query: {message.original_input}"

        if message.has_file_context and message.file_context:
            context_preview = message.file_context[:100]
            if len(message.file_context) > 100:
                context_preview += "..."
            result += f"\nFile Context: {context_preview}"

        if include_metadata and message.context_files:
            result += f"\nContext Files: {', '.join(message.context_files)}"

        return result

    def _format_system_message(self, message: SystemMessage, include_metadata: bool) -> str:
        """Format system message."""
        prefix = self._get_severity_prefix(message.severity)
        result = f"{prefix} {message.content}"

        if include_metadata and message.category:
            result = f"[{message.category.upper()}] {result}"

        return result

    def _format_tool_result(self, message: ToolResultMessage, include_metadata: bool) -> str:
        """Format tool result message."""
        status_icon = "✅" if message.success else "❌"
        result = f"{status_icon} Tool '{message.tool_name}'"

        if message.execution_time:
            result += f" ({message.execution_time:.2f}s)"

        if not message.success and message.error_message:
            result += f": {message.error_message}"

        if include_metadata and message.tool_args:
            # Show a preview of tool arguments
            args_preview = self._format_tool_args_preview(message.tool_args)
            if args_preview:
                result += f"\nArgs: {args_preview}"

        return result

    def _format_error_message(self, message: ErrorMessage, include_metadata: bool) -> str:
        """Format error message."""
        result = f"❌ {message.content}"

        if include_metadata:
            if message.error_code:
                result = f"[{message.error_code}] {result}"
            if message.error_type:
                result = f"[{message.error_type.upper()}] {result}"

        if message.suggested_action:
            result += f"\n💡 Suggested action: {message.suggested_action}"

        return result

    def _format_command_message(self, message: CommandMessage, include_metadata: bool) -> str:
        """Format command message."""
        result = f"Command: /{message.command_name}"

        if message.command_args:
            result += f" {' '.join(message.command_args)}"

        return result

    def _get_severity_prefix(self, severity: str) -> str:
        """Get the display prefix for a severity level."""
        prefixes = {
            "info": "ℹ️",
            "warning": "⚠️",
            "error": "❌",
            "debug": "🔍",
            "success": "✅"
        }
        return prefixes.get(severity.lower(), "ℹ️")

    def _format_tool_args_preview(self, tool_args: Dict[str, Any]) -> str:
        """Format a preview of tool arguments."""
        if not tool_args:
            return ""

        # Special handling for common tool argument patterns
        if "command" in tool_args and isinstance(tool_args["command"], str):
            # For bash-like tools, show the command
            return tool_args["command"][:100] + ("..." if len(tool_args["command"]) > 100 else "")

        if "path" in tool_args:
            # For file operations, show the path
            return f"path={tool_args['path']}"

        # Generic preview
        args_str = ", ".join(f"{k}={v}" for k, v in list(tool_args.items())[:3])
        if len(tool_args) > 3:
            args_str += f", ... (+{len(tool_args) - 3} more)"

        return args_str[:150] + ("..." if len(args_str) > 150 else "")

    def format_conversation_history(
        self,
        messages: list[Message],
        include_system: bool = True,
        max_messages: Optional[int] = None
    ) -> str:
        """Format a conversation history for display."""
        if max_messages:
            messages = messages[-max_messages:]

        formatted_messages = []
        for i, message in enumerate(messages, 1):
            if not include_system and isinstance(message, SystemMessage):
                continue

            formatted = self.format_for_display(message, include_metadata=False)
            formatted_messages.append(f"{i}. {formatted}")

        return "\n".join(formatted_messages)

    def format_message_summary(self, message: Message) -> str:
        """Create a brief summary of a message."""
        content_preview = message.content[:50] + ("..." if len(message.content) > 50 else "")

        summary_parts = [f"[{message.type}]"]

        if isinstance(message, ToolResultMessage):
            summary_parts.append(f"Tool: {message.tool_name}")
        elif isinstance(message, CommandMessage):
            summary_parts.append(f"Command: {message.command_name}")
        elif isinstance(message, ErrorMessage):
            summary_parts.append(f"Error: {message.error_type}")

        summary_parts.append(content_preview)

        return " ".join(summary_parts)


# Global formatter instance
_message_formatter = MessageFormatter()


def get_message_formatter() -> MessageFormatter:
    """Get the global message formatter instance."""
    return _message_formatter


def format_message(message: Message, include_metadata: bool = False) -> str:
    """Convenience function to format a message for display."""
    return _message_formatter.format_for_display(message, include_metadata)


def format_message_for_logging(message: Message) -> str:
    """Convenience function to format a message for logging."""
    return _message_formatter.format_for_logging(message)


__all__ = [
    "MessageFormatter",
    "get_message_formatter",
    "format_message",
    "format_message_for_logging"
]