"""Unit tests for streaming events."""

import pytest
from src.core.streaming.events import EventType, EventMetadata


class TestEventMetadata:
    """Test EventMetadata class."""

    def test_default_values(self):
        """Test default metadata values."""
        from datetime import datetime
        metadata = EventMetadata()
        assert metadata.session_id is None
        assert metadata.user_id is None
        assert metadata.agent_name is None
        assert metadata.source == "agent"
        assert metadata.version == "1.0"
        assert isinstance(metadata.timestamp, datetime)

    def test_custom_values(self):
        """Test custom metadata values."""
        from datetime import datetime
        custom_time = datetime(2024, 1, 1, 12, 0, 0)
        metadata = EventMetadata(
            session_id="test_session",
            user_id="test_user",
            agent_name="test_agent",
            source="tool",
            version="2.0",
            timestamp=custom_time
        )
        assert metadata.session_id == "test_session"
        assert metadata.user_id == "test_user"
        assert metadata.agent_name == "test_agent"
        assert metadata.source == "tool"
        assert metadata.version == "2.0"
        assert metadata.timestamp == custom_time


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