"""Unit tests for the tool executor."""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch

from src.core.tool.executor import ToolExecutor, ToolExecutionResult
from src.core.tool.types import ToolInfo


class TestToolExecutor:
    """Test cases for ToolExecutor class."""

    def test_executor_initialization(self):
        """Test executor initializes with session_id and registry."""
        with patch('src.core.tool.executor.get_registry') as mock_get_registry:
            mock_registry = Mock()
            mock_get_registry.return_value = mock_registry

            executor = ToolExecutor("test_session")

            assert executor.session_id == "test_session"
            assert executor.registry == mock_registry
            mock_registry.auto_discover_tools.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_tool_calls_empty(self):
        """Test processing empty tool calls list."""
        with patch('src.core.tool.executor.get_registry') as mock_get_registry:
            mock_registry = Mock()
            mock_get_registry.return_value = mock_registry

            executor = ToolExecutor("test_session")
            results = await executor.process_tool_calls([])

            assert results == []

    @pytest.mark.asyncio
    async def test_process_tool_calls_tool_not_found(self):
        """Test processing tool calls when tool is not found."""
        with patch('src.core.tool.executor.get_registry') as mock_get_registry:
            mock_registry = Mock()
            mock_registry.get_tool.return_value = None
            mock_get_registry.return_value = mock_registry

            executor = ToolExecutor("test_session")

            tool_calls = [{"name": "nonexistent_tool", "arguments": {}, "id": "call1"}]
            results = await executor.process_tool_calls(tool_calls)

            assert len(results) == 1
            assert results[0].tool_name == "nonexistent_tool"
            assert results[0].status == "error"
            assert "not found" in results[0].error

    @pytest.mark.asyncio
    async def test_process_tool_calls_success(self):
        """Test successful tool execution."""
        with patch('src.core.tool.executor.get_registry') as mock_get_registry:
            mock_registry = Mock()
            mock_tool_info = Mock(spec=ToolInfo)
            mock_tool_info.name = "test_tool"
            mock_tool_info.is_async = False
            mock_tool_info.requires_session = False
            mock_tool_info.function = Mock(return_value={"status": "success", "result": "test"})

            mock_registry.get_tool.return_value = mock_tool_info
            mock_get_registry.return_value = mock_registry

            executor = ToolExecutor("test_session")

            tool_calls = [{"name": "test_tool", "arguments": {"arg1": "value1"}, "id": "call1"}]
            results = await executor.process_tool_calls(tool_calls)

            assert len(results) == 1
            assert results[0].tool_name == "test_tool"
            assert results[0].status == "success"
            assert results[0].result == {"status": "success", "result": "test"}

    @pytest.mark.asyncio
    async def test_process_tool_calls_with_session_injection(self):
        """Test tool execution with session ID injection for session-aware tools."""
        with patch('src.core.tool.executor.get_registry') as mock_get_registry:
            mock_registry = Mock()
            mock_tool_info = Mock(spec=ToolInfo)
            mock_tool_info.name = "todoread"
            mock_tool_info.is_async = False
            mock_tool_info.requires_session = True
            mock_tool_info.function = Mock(return_value={"status": "success"})

            mock_registry.get_tool.return_value = mock_tool_info
            mock_get_registry.return_value = mock_registry

            executor = ToolExecutor("test_session_123")

            tool_calls = [{"name": "todoread", "arguments": {}, "id": "call1"}]
            results = await executor.process_tool_calls(tool_calls)

            # Check that session_id was injected
            mock_tool_info.function.assert_called_once()
            call_args = mock_tool_info.function.call_args[1]  # kwargs
            assert call_args["session_id"] == "test_session_123"

    @pytest.mark.asyncio
    async def test_process_tool_calls_async_tool(self):
        """Test execution of async tools."""
        with patch('src.core.tool.executor.get_registry') as mock_get_registry:
            mock_registry = Mock()
            mock_tool_info = Mock(spec=ToolInfo)
            mock_tool_info.name = "async_tool"
            mock_tool_info.is_async = True
            mock_tool_info.requires_session = False
            mock_tool_info.function = AsyncMock(return_value={"status": "success"})

            mock_registry.get_tool.return_value = mock_tool_info
            mock_get_registry.return_value = mock_registry

            executor = ToolExecutor("test_session")

            tool_calls = [{"name": "async_tool", "arguments": {}, "id": "call1"}]
            results = await executor.process_tool_calls(tool_calls)

            assert len(results) == 1
            assert results[0].status == "success"

    @pytest.mark.asyncio
    async def test_process_tool_calls_execution_error(self):
        """Test handling of tool execution errors."""
        with patch('src.core.tool.executor.get_registry') as mock_get_registry:
            mock_registry = Mock()
            mock_tool_info = Mock(spec=ToolInfo)
            mock_tool_info.name = "failing_tool"
            mock_tool_info.is_async = False
            mock_tool_info.requires_session = False
            mock_tool_info.function = Mock(side_effect=Exception("Tool failed"))

            mock_registry.get_tool.return_value = mock_tool_info
            mock_get_registry.return_value = mock_registry

            executor = ToolExecutor("test_session")

            tool_calls = [{"name": "failing_tool", "arguments": {}, "id": "call1"}]
            results = await executor.process_tool_calls(tool_calls)

            assert len(results) == 1
            assert results[0].status == "error"
            assert "Tool failed" in results[0].error

    @pytest.mark.asyncio
    async def test_process_tool_calls_missing_arguments(self):
        """Test handling of missing required arguments."""
        with patch('src.core.tool.executor.get_registry') as mock_get_registry:
            mock_registry = Mock()
            mock_tool_info = Mock(spec=ToolInfo)
            mock_tool_info.name = "tool_with_required_args"
            mock_tool_info.is_async = False
            mock_tool_info.requires_session = False
            mock_tool_info.function = Mock(side_effect=TypeError("missing required positional argument"))

            mock_registry.get_tool.return_value = mock_tool_info
            mock_get_registry.return_value = mock_registry

            executor = ToolExecutor("test_session")

            tool_calls = [{"name": "tool_with_required_args", "arguments": {}, "id": "call1"}]
            results = await executor.process_tool_calls(tool_calls)

            assert len(results) == 1
            assert results[0].status == "error"
            assert "missing arguments" in results[0].error

    @pytest.mark.asyncio
    async def test_execute_tool_sync_function(self):
        """Test execution of synchronous tools."""
        with patch('src.core.tool.executor.get_registry') as mock_get_registry:
            mock_registry = Mock()
            mock_get_registry.return_value = mock_registry

            executor = ToolExecutor("test_session")

            mock_tool_info = Mock(spec=ToolInfo)
            mock_tool_info.name = "sync_tool"
            mock_tool_info.is_async = False
            mock_tool_info.requires_session = False
            mock_tool_info.function = Mock(return_value="sync_result")

            result = await executor._execute_tool(mock_tool_info, {"arg1": "value1"})

            assert result == "sync_result"
            mock_tool_info.function.assert_called_once_with(arg1="value1")

    @pytest.mark.asyncio
    async def test_execute_tool_async_function(self):
        """Test execution of asynchronous tools."""
        with patch('src.core.tool.executor.get_registry') as mock_get_registry:
            mock_registry = Mock()
            mock_get_registry.return_value = mock_registry

            executor = ToolExecutor("test_session")

            mock_tool_info = Mock(spec=ToolInfo)
            mock_tool_info.name = "async_tool"
            mock_tool_info.is_async = True
            mock_tool_info.requires_session = False
            mock_tool_info.function = AsyncMock(return_value="async_result")

            result = await executor._execute_tool(mock_tool_info, {"arg1": "value1"})

            assert result == "async_result"
            mock_tool_info.function.assert_called_once_with(arg1="value1")

    @pytest.mark.asyncio
    async def test_execute_tool_todo_functions(self):
        """Test execution of todo tools (special handling)."""
        with patch('src.core.tool.executor.get_registry') as mock_get_registry:
            mock_registry = Mock()
            mock_get_registry.return_value = mock_registry

            executor = ToolExecutor("test_session_456")

            # Test todowrite
            mock_tool_info = Mock(spec=ToolInfo)
            mock_tool_info.name = "todowrite"
            mock_tool_info.is_async = False
            mock_tool_info.requires_session = True
            mock_tool_info.function = Mock(return_value="todo_result")

            result = await executor._execute_tool(mock_tool_info, {"todos": []})

            assert result == "todo_result"
            # Check that session_id was inserted at the beginning
            call_args = mock_tool_info.function.call_args[0]  # positional args
            call_kwargs = mock_tool_info.function.call_args[1]  # kwargs
            assert call_args[0] == "test_session_456"  # session_id as first arg
            assert call_kwargs == {"todos": []}


class TestToolExecutionResult:
    """Test cases for ToolExecutionResult model."""

    def test_result_creation(self):
        """Test creating a tool execution result."""
        result = ToolExecutionResult(
            tool_name="test_tool",
            call_id="call_123",
            status="success",
            execution_time=1.5,
            result={"data": "value"},
            metadata={"extra": "info"}
        )

        assert result.tool_name == "test_tool"
        assert result.call_id == "call_123"
        assert result.status == "success"
        assert result.execution_time == 1.5
        assert result.result == {"data": "value"}
        assert result.metadata == {"extra": "info"}
        assert result.error is None

    def test_result_with_error(self):
        """Test result with error information."""
        result = ToolExecutionResult(
            tool_name="failing_tool",
            call_id="call_456",
            status="error",
            execution_time=0.5,
            error="Something went wrong"
        )

        assert result.status == "error"
        assert result.error == "Something went wrong"
        assert result.result is None