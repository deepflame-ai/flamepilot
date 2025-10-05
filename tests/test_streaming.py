"""Tests for streaming agent functionality."""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from src.cli.agent_integration import call_agent_async_streaming, StreamingEvent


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
async def test_streaming_tool_call():
    """Test that streaming yields tool call events."""
    mock_runner = MagicMock()

    # Create mock events for tool call
    response_event = MagicMock()
    response_event.content = MagicMock()
    response_event.content.parts = [MagicMock()]
    response_event.content.parts[0].text = "Let me check"
    response_event.finish_reason = None

    tool_event = MagicMock()
    tool_event.content = MagicMock()
    tool_event.content.parts = [MagicMock()]
    tool_event.content.parts[0].function_call = MagicMock()
    tool_event.content.parts[0].function_call.id = "call_1"
    tool_event.content.parts[0].function_call.name = "test_tool"
    tool_event.content.parts[0].function_call.arguments = '{"arg": "value"}'
    tool_event.finish_reason = "tool-calls"

    async def mock_run_async(*args, **kwargs):
        yield response_event
        yield tool_event

    mock_runner.run_async = mock_run_async

    events = []
    async for event in call_agent_async_streaming(mock_runner, "user", "session", "test query"):
        events.append(event)

    tool_call_events = [e for e in events if e['type'] == 'tool_call_start']
    assert len(tool_call_events) == 1
    assert tool_call_events[0]['data']['name'] == 'test_tool'


def test_event_types():
    """Test that event types are properly defined."""
    from src.cli.agent_integration import EventType
    expected_types = [
        'tool_call_start', 'tool_call_complete', 'tool_call_progress',
        'iteration_start', 'iteration_complete', 'delegation_start',
        'delegation_complete', 'error', 'final_response'
    ]

    for event_type in expected_types:
        assert event_type in EventType.__args__


@pytest.mark.asyncio
async def test_streaming_error_handling():
    """Test that streaming handles errors gracefully."""
    mock_runner = MagicMock()

    async def mock_run_async(*args, **kwargs):
        raise Exception("Test error")

    mock_runner.run_async = mock_run_async

    events = []
    async for event in call_agent_async_streaming(mock_runner, "user", "session", "test query"):
        events.append(event)

    error_events = [e for e in events if e['type'] == 'error']
    assert len(error_events) >= 1
    assert "Test error" in error_events[0]['data']['message']


def test_cli_streaming_toggle():
    """Test that CLI can toggle streaming mode."""
    from src.cli.cli import OpenFOAMCLI

    # Test with streaming enabled (default)
    cli = OpenFOAMCLI(streaming_enabled=True)
    assert cli.streaming_enabled is True

    # Test with streaming disabled
    cli = OpenFOAMCLI(streaming_enabled=False)
    assert cli.streaming_enabled is False


@pytest.mark.asyncio
async def test_cli_display_streaming_event():
    """Test that CLI can display streaming events."""
    from src.cli.cli import OpenFOAMCLI

    cli = OpenFOAMCLI()

    # Test tool call event with new structure
    tool_event = {
        'type': 'tool_call_start',
        'data': {
            'tool_name': 'test_tool',
            'tool_args': {'arg1': 'value1'},
            'call_id': 'call_123',
            'estimated_complexity': 'medium'
        },
        'timestamp': 1234567890,
        'iteration': 1
    }

    await cli.display_streaming_event(tool_event)


@pytest.mark.asyncio
async def test_cli_display_model_provided_tool_result():
    """Test that CLI can display model-provided tool results."""
    from src.cli.cli import OpenFOAMCLI

    cli = OpenFOAMCLI()

    # Test model-provided tool result event
    model_result_event = {
        'type': 'tool_call_complete',
        'data': {
            'tool_name': 'test_tool',
            'call_id': 'response_123',
            'status': 'success',
            'execution_time': 0.0,
            'result_summary': 'Model provided: test result',
            'has_detailed_results': True,
            'execution_type': 'model'
        },
        'timestamp': 1234567890,
        'iteration': 1
    }

    await cli.display_streaming_event(model_result_event)