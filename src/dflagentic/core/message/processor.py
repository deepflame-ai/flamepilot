"""Message processing and validation logic.

This module handles the parsing, validation, and processing of messages
throughout the system.
"""

import re
from typing import Optional, List, Dict, Any, Union
from pathlib import Path

from .types import (
    Message, MessageType, MessageRole, MessageMetadata,
    UserInputMessage, AgentQueryMessage, SystemMessage,
    ToolResultMessage, ErrorMessage, CommandMessage,
    MessageValidationResult, MessageProcessingContext
)


class MessageProcessor:
    """Processes and validates messages."""

    def __init__(self):
        self.command_pattern = re.compile(r'^/(\w+)(?:\s+(.+))?$')
        self.max_content_length = 100000  # 100KB

    def process_user_input(
        self,
        raw_input: str,
        context: MessageProcessingContext
    ) -> MessageValidationResult:
        """Process raw user input into appropriate message types.

        Args:
            raw_input: Raw string input from user
            context: Processing context with session/user info

        Returns:
            Validation result with processed message
        """
        if not raw_input or not raw_input.strip():
            return MessageValidationResult(
                is_valid=False,
                errors=["Empty input provided"]
            )

        # Sanitize input if requested
        if context.sanitize_input:
            raw_input = self._sanitize_input(raw_input)

        # Check content length
        if len(raw_input) > context.max_content_length:
            return MessageValidationResult(
                is_valid=False,
                errors=[f"Input too long: {len(raw_input)} characters (max: {context.max_content_length})"]
            )

        # Determine message type
        if raw_input.startswith('/'):
            # Command message
            return self._process_command_input(raw_input, context)
        else:
            # Regular user input
            return self._process_user_query(raw_input, context)

    def _process_command_input(
        self,
        raw_input: str,
        context: MessageProcessingContext
    ) -> MessageValidationResult:
        """Process command input (starts with /)."""
        match = self.command_pattern.match(raw_input)
        if not match:
            return MessageValidationResult(
                is_valid=False,
                errors=["Invalid command format. Use /command or /command arg1 arg2"]
            )

        command_name = match.group(1)
        args_string = match.group(2) or ""

        # Parse arguments (simple space-separated for now)
        args = args_string.strip().split() if args_string.strip() else []

        # Create command message
        command_message = CommandMessage(
            content=raw_input,
            command_name=command_name,
            command_args=args,
            metadata=MessageMetadata(
                session_id=context.session_id,
                user_id=context.user_id,
                source="cli"
            )
        )

        return MessageValidationResult(
            is_valid=True,
            sanitized_message=command_message
        )

    def _process_user_query(
        self,
        raw_input: str,
        context: MessageProcessingContext
    ) -> MessageValidationResult:
        """Process regular user query."""
        # Create user input message
        user_message = UserInputMessage(
            content=raw_input,
            raw_input=raw_input,
            is_command=False,
            metadata=MessageMetadata(
                session_id=context.session_id,
                user_id=context.user_id,
                source="cli"
            )
        )

        # Create agent query message with file context processing
        processed_content = raw_input
        file_context = context.file_context
        context_files = context.context_files

        # Add file context if available and allowed
        if context.allow_file_context and file_context:
            processed_content = f"File Context: {file_context}\n\nUser Query: {raw_input}"

        agent_query = AgentQueryMessage(
            content=processed_content,
            original_input=raw_input,
            file_context=file_context,
            has_file_context=bool(file_context),
            context_files=context_files,
            processed_content=processed_content,
            metadata=MessageMetadata(
                session_id=context.session_id,
                user_id=context.user_id,
                source="cli"
            )
        )

        return MessageValidationResult(
            is_valid=True,
            sanitized_message=agent_query
        )

    def create_system_message(
        self,
        content: str,
        severity: str = "info",
        category: Optional[str] = None,
        context: Optional[MessageProcessingContext] = None
    ) -> SystemMessage:
        """Create a system message."""
        return SystemMessage(
            content=content,
            severity=severity,
            category=category,
            metadata=MessageMetadata(
                session_id=context.session_id if context else None,
                user_id=context.user_id if context else None,
                source="system"
            )
        )

    def create_tool_result_message(
        self,
        tool_name: str,
        success: bool,
        result_data: Optional[Any] = None,
        error_message: Optional[str] = None,
        execution_time: Optional[float] = None,
        tool_args: Optional[Dict[str, Any]] = None,
        context: Optional[MessageProcessingContext] = None
    ) -> ToolResultMessage:
        """Create a tool result message."""
        content = f"Tool '{tool_name}' "
        if success:
            content += "executed successfully"
            if execution_time:
                content += f" in {execution_time:.2f}s"
        else:
            content += f"failed: {error_message or 'Unknown error'}"

        return ToolResultMessage(
            content=content,
            tool_name=tool_name,
            tool_args=tool_args or {},
            execution_time=execution_time,
            success=success,
            error_message=error_message,
            result_data=result_data,
            metadata=MessageMetadata(
                session_id=context.session_id if context else None,
                user_id=context.user_id if context else None,
                source="tool"
            )
        )

    def create_error_message(
        self,
        error_message: str,
        error_type: str,
        error_code: Optional[str] = None,
        recoverable: bool = False,
        suggested_action: Optional[str] = None,
        context: Optional[MessageProcessingContext] = None
    ) -> ErrorMessage:
        """Create an error message."""
        return ErrorMessage(
            content=error_message,
            error_type=error_type,
            error_code=error_code,
            recoverable=recoverable,
            suggested_action=suggested_action,
            metadata=MessageMetadata(
                session_id=context.session_id if context else None,
                user_id=context.user_id if context else None,
                source="system"
            )
        )

    def validate_message(self, message: Message) -> MessageValidationResult:
        """Validate a message object."""
        errors = []
        warnings = []

        # Basic validation
        if not message.content or not message.content.strip():
            errors.append("Message content cannot be empty")

        if len(message.content) > self.max_content_length:
            errors.append(f"Message content too long: {len(message.content)} > {self.max_content_length}")

        # Type-specific validation
        if isinstance(message, CommandMessage):
            if not message.command_name:
                errors.append("Command message must have a command_name")
        elif isinstance(message, ToolResultMessage):
            if not message.tool_name:
                errors.append("Tool result message must have a tool_name")
        elif isinstance(message, ErrorMessage):
            if not message.error_type:
                errors.append("Error message must have an error_type")

        # Metadata validation
        if message.metadata:
            if message.metadata.session_id and len(message.metadata.session_id) > 100:
                warnings.append("Session ID is quite long")
            if message.metadata.user_id and len(message.metadata.user_id) > 100:
                warnings.append("User ID is quite long")

        return MessageValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            sanitized_message=message if len(errors) == 0 else None
        )

    def _sanitize_input(self, input_text: str) -> str:
        """Sanitize user input to prevent injection attacks."""
        # Basic sanitization - remove null bytes and control characters
        sanitized = input_text.replace('\x00', '')  # Remove null bytes

        # Remove other potentially problematic characters
        # Keep newlines, tabs, but remove other control chars
        sanitized = ''.join(char for char in sanitized if ord(char) >= 32 or char in '\n\t')

        return sanitized.strip()

    def extract_command_info(self, command_input: str) -> Optional[Dict[str, Any]]:
        """Extract command information from command input string."""
        match = self.command_pattern.match(command_input)
        if not match:
            return None

        return {
            "command_name": match.group(1),
            "args_string": match.group(2) or "",
            "full_command": command_input
        }

    def validate_message_content(self, content: str) -> MessageValidationResult:
        """Validate message content for security and format issues."""
        errors = []
        warnings = []

        if not content or not content.strip():
            errors.append("Message content cannot be empty")
            return MessageValidationResult(is_valid=False, errors=errors)

        # Check length
        if len(content) > self.max_content_length:
            errors.append(f"Content too long: {len(content)} > {self.max_content_length}")

        # Check for potentially harmful patterns
        harmful_patterns = [
            r'<script[^>]*>.*?</script>',  # Script tags
            r'javascript:',  # JavaScript URLs
            r'data:',  # Data URLs that might contain scripts
        ]

        for pattern in harmful_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                errors.append(f"Potentially harmful content detected: {pattern}")

        # Check for excessive special characters
        special_chars = sum(1 for char in content if not char.isalnum() and not char.isspace())
        special_ratio = special_chars / len(content) if content else 0

        if special_ratio > 0.5:
            warnings.append("High ratio of special characters detected")

        # Check for very long words (potential encoding issues)
        words = content.split()
        long_words = [word for word in words if len(word) > 100]
        if long_words:
            warnings.append(f"Very long words detected: {len(long_words)} words > 100 chars")

        return MessageValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings
        )

    def sanitize_message_content(self, content: str) -> str:
        """Sanitize message content to prevent issues."""
        if not content:
            return content

        # Remove null bytes
        sanitized = content.replace('\x00', '')

        # Remove control characters except common whitespace
        sanitized = ''.join(
            char for char in sanitized
            if ord(char) >= 32 or char in '\n\t\r'
        )

        # Normalize line endings
        sanitized = sanitized.replace('\r\n', '\n').replace('\r', '\n')

        return sanitized.strip()

    def validate_command_format(self, command_input: str) -> MessageValidationResult:
        """Validate command input format."""
        errors = []
        warnings = []

        if not command_input.startswith('/'):
            errors.append("Commands must start with '/'")
            return MessageValidationResult(is_valid=False, errors=errors)

        command_info = self.extract_command_info(command_input)
        if not command_info:
            errors.append("Invalid command format")
            return MessageValidationResult(is_valid=False, errors=errors)

        command_name = command_info['command_name']

        # Validate command name
        if not command_name or not command_name.isalnum():
            errors.append("Command name must be alphanumeric")

        # Check for potentially dangerous commands
        dangerous_commands = ['rm', 'del', 'format', 'fdisk', 'mkfs']
        if command_name.lower() in dangerous_commands:
            warnings.append(f"Command '{command_name}' may be dangerous")

        return MessageValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings
        )


# Global processor instance
_message_processor = MessageProcessor()


def get_message_processor() -> MessageProcessor:
    """Get the global message processor instance."""
    return _message_processor


def process_user_input(
    raw_input: str,
    context: MessageProcessingContext
) -> MessageValidationResult:
    """Convenience function to process user input."""
    return _message_processor.process_user_input(raw_input, context)


__all__ = [
    "MessageProcessor",
    "get_message_processor",
    "process_user_input"
]