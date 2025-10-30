"""Tests for streaming agent functionality."""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from src.cli.agent_integration import call_agent_async_streaming
from src.core.streaming.events import StreamingEvent, EventType


@pytest.mark.asyncio
async def test_streaming_basic_response():
    """Test that streaming yields basic response events."""
    # Mock runner and session
    mock_runner = MagicMock()
    mock_event = MagicMock()
    mock_event.content = MagicMock()
    mock_event.content.parts = [MagicMock()]
    mock_event.content.parts[0].text = "Hello world"
    mock_event.finish_reason = "stop"

    # Mock the async generator
    async def mock_run_async(*args, **kwargs):
        yield mock_event

    mock_runner.run_async = mock_run_async

    events = []
    async for event in call_agent_async_streaming(mock_runner, "user", "session", "test query"):
        events.append(event)

    assert len(events) >= 3  # Should have start, iteration events, and final response
    assert any(e['type'] == 'final_response' for e in events)
    assert any(e['type'] == 'final_response' for e in events)


@pytest.mark.asyncio
async def test_streaming_basic():
    """Test that streaming yields basic events."""
    mock_runner = MagicMock()

    # Create a simple mock event
    response_event = MagicMock()
    response_event.content = MagicMock()
    response_event.content.parts = [MagicMock()]
    response_event.content.parts[0].text = "Test response"
    response_event.finish_reason = "stop"

    async def mock_run_async(*args, **kwargs):
        yield response_event

    mock_runner.run_async = mock_run_async

    events = []
    async for event in call_agent_async_streaming(mock_runner, "user", "session", "test query"):
        events.append(event)

    # Should have at least iteration_start and final_response
    assert len(events) >= 2
    assert any(e['type'] == 'iteration_start' for e in events)
    assert any(e['type'] == 'final_response' for e in events)


def test_event_types():
    """Test that event types are properly defined."""
    from src.core.streaming.events import EventType
    expected_types = [
        'tool_call_start', 'tool_call_complete', 'tool_call_progress',
        'iteration_start', 'iteration_complete', 'delegation_start',
        'delegation_complete', 'error', 'final_response'
    ]

    for event_type in expected_types:
        assert event_type in EventType.__args__


def test_event_types_complete():
    """Test that all expected event types are defined."""
    from src.core.streaming.events import EventType
    expected_types = [
        'tool_call_start', 'tool_call_complete', 'tool_call_progress',
        'iteration_start', 'iteration_complete', 'delegation_start',
        'delegation_complete', 'error', 'response_chunk', 'final_response'
    ]
    for event_type in expected_types:
        assert event_type in EventType.__args__


def test_cli_streaming_config():
    """Test that CLI has streaming configuration."""
    from src.cli.cli import OpenFOAMCLI

    # Test CLI initialization
    cli = OpenFOAMCLI()
    assert hasattr(cli, 'streaming_enabled')
    assert hasattr(cli, 'response_streaming_enabled')
    assert cli.streaming_enabled is True  # Currently hardcoded


@pytest.mark.asyncio
async def test_cli_display_streaming_event():
    """Test that CLI can display streaming events."""
    from src.cli.cli import OpenFOAMCLI
    from src.core.streaming.events import StreamingEvent

    cli = OpenFOAMCLI()

    # Test tool call event with new StreamingEvent structure
    tool_event = StreamingEvent(
        author='test_agent',
        streaming_type='tool_call_start',
        streaming_data={
            'tool_name': 'test_tool',
            'tool_args': {'arg1': 'value1'},
            'call_id': 'call_123',
            'estimated_complexity': 'medium'
        },
        iteration=1
    )

    await cli.display_streaming_event(tool_event)


@pytest.mark.asyncio
async def test_cli_display_model_provided_tool_result():
    """Test that CLI can display model-provided tool results."""
    from src.cli.cli import OpenFOAMCLI
    from src.core.streaming.events import StreamingEvent

    cli = OpenFOAMCLI()

    # Test model-provided tool result event
    model_result_event = StreamingEvent(
        author='test_agent',
        streaming_type='tool_call_complete',
        streaming_data={
            'tool_name': 'test_tool',
            'call_id': 'response_123',
            'status': 'success',
            'execution_time': 0.0,
            'result_summary': 'Model provided: test result',
            'has_detailed_results': True,
            'execution_type': 'model'
        },
        iteration=1
    )

    await cli.display_streaming_event(model_result_event)