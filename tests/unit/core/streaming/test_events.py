"""Unit tests for streaming events."""

import pytest
from src.core.streaming.events import EventType


class TestEventTypes:
    """Test event type definitions."""

    def test_event_types_defined(self):
        """Test that all expected event types are defined."""
        expected_types = [
            'tool_call_start', 'tool_call_complete', 'tool_call_progress',
            'iteration_start', 'iteration_complete', 'delegation_start',
            'delegation_complete', 'error', 'response_chunk', 'final_response',
            'system_status', 'performance_update', 'validation_error'
        ]

        for event_type in expected_types:
            assert event_type in EventType.__args__

    def test_event_type_validation(self):
        """Test event type validation."""
        # Test that invalid types would be caught by type checker
        # This is more of a compile-time check, but we can test the literal values
        valid_type = "tool_call_start"
        assert valid_type in EventType.__args__