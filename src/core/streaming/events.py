"""Streaming event definitions and processing for agent execution.

This module provides comprehensive event handling for streaming agent responses,
tool execution, and system status updates with rich metadata and validation.
"""

from typing import Any, Dict, List, Optional, Literal, Union
from datetime import datetime
from pydantic import BaseModel, Field
from google.adk.events.event import Event


# Event types for streaming
EventType = Literal[
    'tool_call_start', 'tool_call_complete', 'tool_call_progress',
    'iteration_start', 'iteration_complete', 'delegation_start',
    'delegation_complete', 'error', 'response_chunk', 'final_response',
    'system_status', 'performance_update', 'validation_error'
]


class EventMetadata(BaseModel):
    """Metadata associated with streaming events."""
    timestamp: datetime = Field(default_factory=datetime.now)
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    agent_name: Optional[str] = None
    event_id: Optional[str] = None
    correlation_id: Optional[str] = None
    source: str = "agent"  # "agent", "tool", "system", "user"
    version: str = "1.0"





class StreamingEvent(Event):
    """Streaming event for agent execution, inheriting from Event for better content handling.

    Enhanced with rich metadata, performance metrics, and event relationships for
    comprehensive agent execution tracking.
    """

    streaming_type: EventType
    streaming_data: Optional[Dict[str, Any]] = None
    iteration: int = 0

    # Enhanced metadata fields
    event_category: str = Field(default="agent_execution", description="Category for event organization")
    performance_metrics: Optional[Dict[str, Any]] = Field(default=None, description="Performance data like timing, memory usage")
    error_context: Optional[Dict[str, Any]] = Field(default=None, description="Error details and recovery suggestions")
    event_chain: Optional[List[str]] = Field(default=None, description="Chain of related event IDs for tracing")
    tool_metadata: Optional[Dict[str, Any]] = Field(default=None, description="Tool-specific metadata and configuration")

    # Additional fields for enhanced functionality
    priority: int = Field(default=0, description="Event priority (higher = more important)")
    retry_count: int = Field(default=0, description="Number of retry attempts")
    ttl_seconds: Optional[int] = Field(default=None, description="Time-to-live in seconds")

    @classmethod
    def from_event(
        cls,
        event: Event,
        streaming_type: EventType,
        streaming_data: Optional[Dict[str, Any]] = None,
        iteration: int = 0,
        event_category: str = "agent_execution",
        performance_metrics: Optional[Dict[str, Any]] = None,
        error_context: Optional[Dict[str, Any]] = None,
        event_chain: Optional[List[str]] = None,
        tool_metadata: Optional[Dict[str, Any]] = None,
        priority: int = 0
    ) -> 'StreamingEvent':
        """Create a StreamingEvent from an existing Google ADK Event object.

        Copies all Event fields (author, content, etc.) and adds streaming-specific fields
        with enhanced metadata for richer content handling.
        """
        # Create dict of all Event fields to copy
        event_data = event.model_dump()

        # Add streaming-specific fields with enhanced metadata
        event_data.update({
            'streaming_type': streaming_type,
            'streaming_data': streaming_data,
            'iteration': iteration,
            'event_category': event_category,
            'performance_metrics': performance_metrics,
            'error_context': error_context,
            'event_chain': event_chain,
            'tool_metadata': tool_metadata,
            'priority': priority
        })

        # Event data is already populated from event.model_dump()

        return cls(**event_data)

    @classmethod
    def create_tool_call_start(
        cls,
        tool_name: str,
        tool_args: Dict[str, Any],
        iteration: int = 0,
        estimated_complexity: str = "medium",
        execution_type: str = "manual",
        author: str = "system",
        **kwargs
    ) -> 'StreamingEvent':
        """Create a tool call start event."""
        streaming_data = {
            'tool_name': tool_name,
            'tool_args': tool_args,
            'estimated_complexity': estimated_complexity,
            'execution_type': execution_type
        }

        return cls(
            author=author,
            streaming_type='tool_call_start',
            streaming_data=streaming_data,
            iteration=iteration,
            event_category='tool_execution',
            **kwargs
        )

    @classmethod
    def create_tool_call_complete(
        cls,
        tool_name: str,
        status: str,
        execution_time: float,
        result_summary: str,
        execution_type: str = "manual",
        error: Optional[str] = None,
        correlation_id: Optional[str] = None,
        **kwargs
    ) -> 'StreamingEvent':
        """Create a tool call complete event."""
        streaming_data = {
            'tool_name': tool_name,
            'status': status,
            'execution_time': execution_time,
            'result_summary': result_summary,
            'execution_type': execution_type
        }

        if error:
            streaming_data['error'] = error

        return cls(
            streaming_type='tool_call_complete',
            streaming_data=streaming_data,
            event_category='tool_execution',
            **kwargs
        )

    @classmethod
    def create_iteration_start(
        cls,
        iteration: int,
        max_iterations: int,
        agent_name: str,
        **kwargs
    ) -> 'StreamingEvent':
        """Create an iteration start event."""
        streaming_data = {
            'iteration': iteration,
            'max_iterations': max_iterations,
            'agent_name': agent_name
        }

        return cls(
            streaming_type='iteration_start',
            streaming_data=streaming_data,
            iteration=iteration,
            event_category='agent_execution',
            **kwargs
        )

    @classmethod
    def create_error_event(
        cls,
        error_message: str,
        error_type: str = "execution_error",
        recoverable: bool = False,
        suggested_action: Optional[str] = None,
        **kwargs
    ) -> 'StreamingEvent':
        """Create an error event."""
        streaming_data = {
            'error_message': error_message,
            'error_type': error_type,
            'recoverable': recoverable
        }

        if suggested_action:
            streaming_data['suggested_action'] = suggested_action

        return cls(
            streaming_type='error',
            streaming_data=streaming_data,
            event_category='error',
            **kwargs
        )

    @classmethod
    def create_response_chunk(
        cls,
        text: str,
        is_final: bool = False,
        **kwargs
    ) -> 'StreamingEvent':
        """Create a response chunk event."""
        streaming_data = {
            'text': text,
            'is_final': is_final
        }

        return cls(
            streaming_type='response_chunk',
            streaming_data=streaming_data,
            event_category='response',
            **kwargs
        )

    @property
    def type(self) -> EventType:
        """Backward compatibility property."""
        return self.streaming_type

    @property
    def data(self) -> Dict[str, Any]:
        """Backward compatibility property."""
        if self.streaming_data:
            return self.streaming_data
        # For text-based events, extract from content
        if self.content and self.content.parts:
            text_content = {}
            for part in self.content.parts:
                if part.text:
                    text_content['text'] = part.text
                    break
            return text_content
        return {}

    def __getitem__(self, key: str):
        """Make it dict-like for backward compatibility."""
        if key == 'type':
            return self.streaming_type
        elif key == 'data':
            return self.data
        elif key == 'iteration':
            return self.iteration
        else:
            # Try to get from streaming_data first, then from model fields
            if self.streaming_data and key in self.streaming_data:
                return self.streaming_data[key]
            return getattr(self, key, None)

    def __contains__(self, key: str) -> bool:
        """Check if key exists in event."""
        if key in ['type', 'data', 'iteration']:
            return True
        if self.streaming_data and key in self.streaming_data:
            return True
        return hasattr(self, key)

    def is_expired(self) -> bool:
        """Check if event has expired based on TTL."""
        if self.ttl_seconds is None:
            return False

        # This would need actual timestamp comparison in a real implementation
        # For now, just return False
        return False

    def get_summary(self) -> str:
        """Get a human-readable summary of the event."""
        if self.streaming_type == 'tool_call_start':
            tool_name = self.data.get('tool_name', 'unknown')
            return f"Started tool execution: {tool_name}"
        elif self.streaming_type == 'tool_call_complete':
            tool_name = self.data.get('tool_name', 'unknown')
            status = self.data.get('status', 'unknown')
            time = self.data.get('execution_time', 0)
            return f"Completed tool {tool_name}: {status} ({time:.2f}s)"
        elif self.streaming_type == 'iteration_start':
            iteration = self.data.get('iteration', 0)
            max_iter = self.data.get('max_iterations', 0)
            return f"Starting iteration {iteration}/{max_iter}"
        elif self.streaming_type == 'error':
            return f"Error: {self.data.get('error_message', 'Unknown error')}"
        elif self.streaming_type == 'response_chunk':
            text = self.data.get('text', '')
            return f"Response chunk: {text[:50]}{'...' if len(text) > 50 else ''}"
        else:
            return f"Event: {self.streaming_type}"


class EventValidationResult(BaseModel):
    """Result of event validation."""
    is_valid: bool
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    sanitized_event: Optional[StreamingEvent] = None


class EventProcessor:
    """Processes and validates streaming events."""

    def __init__(self):
        self.max_event_size = 1000000  # 1MB limit
        self.required_fields = {
            'tool_call_start': ['tool_name'],
            'tool_call_complete': ['tool_name', 'status'],
            'iteration_start': ['iteration', 'max_iterations'],
            'error': ['error_message']
        }

    def validate_event(self, event: StreamingEvent) -> EventValidationResult:
        """Validate a streaming event."""
        errors = []
        warnings = []

        # Check required fields for specific event types
        required = self.required_fields.get(event.streaming_type, [])
        for field in required:
            if not event.streaming_data or field not in event.streaming_data:
                errors.append(f"Missing required field '{field}' for event type '{event.streaming_type}'")

        # Check event size
        event_size = len(str(event.model_dump()).encode('utf-8'))
        if event_size > self.max_event_size:
            errors.append(f"Event size ({event_size} bytes) exceeds maximum ({self.max_event_size} bytes)")

        # Validate streaming_data structure
        if event.streaming_data:
            if not isinstance(event.streaming_data, dict):
                errors.append("streaming_data must be a dictionary")
            else:
                # Check for potentially problematic data
                self._validate_data_structure(event.streaming_data, warnings)

        # Validate metadata
        if event.performance_metrics:
            self._validate_performance_metrics(event.performance_metrics, warnings)

        return EventValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            sanitized_event=event if len(errors) == 0 else None
        )

    def _validate_data_structure(self, data: Dict[str, Any], warnings: List[str]):
        """Validate the structure of event data."""
        # Check for deeply nested structures
        def check_nesting(obj, depth=0):
            if depth > 10:
                warnings.append("Event data has deeply nested structure (>10 levels)")
                return
            if isinstance(obj, dict):
                for value in obj.values():
                    check_nesting(value, depth + 1)
            elif isinstance(obj, list):
                for item in obj:
                    check_nesting(item, depth + 1)

        check_nesting(data)

    def _validate_performance_metrics(self, metrics: Dict[str, Any], warnings: List[str]):
        """Validate performance metrics structure."""
        expected_keys = {'execution_time', 'memory_usage', 'cpu_usage', 'network_calls'}
        for key in metrics.keys():
            if key not in expected_keys:
                warnings.append(f"Unknown performance metric: {key}")

    def filter_events(
        self,
        events: List[StreamingEvent],
        event_types: Optional[List[EventType]] = None,
        categories: Optional[List[str]] = None,
        min_priority: int = 0
    ) -> List[StreamingEvent]:
        """Filter events based on criteria."""
        filtered = []

        for event in events:
            if event_types and event.streaming_type not in event_types:
                continue
            if categories and event.event_category not in categories:
                continue
            if event.priority < min_priority:
                continue
            filtered.append(event)

        return filtered

    def group_events_by_correlation(
        self,
        events: List[StreamingEvent]
    ) -> Dict[str, List[StreamingEvent]]:
        """Group events by correlation ID."""
        groups = {}
        for event in events:
            corr_id = getattr(event, 'correlation_id', None) or 'no_correlation'
            if corr_id not in groups:
                groups[corr_id] = []
            groups[corr_id].append(event)
        return groups


# Global event processor instance
_event_processor = EventProcessor()


def get_event_processor() -> EventProcessor:
    """Get the global event processor instance."""
    return _event_processor


def validate_event(event: StreamingEvent) -> EventValidationResult:
    """Convenience function to validate an event."""
    return _event_processor.validate_event(event)


__all__ = [
    "EventType",
    "EventMetadata",
    "StreamingEvent",
    "EventValidationResult",
    "EventProcessor",
    "get_event_processor",
    "validate_event"
]