"""Unit tests for the tool registry system."""

import pytest
from unittest.mock import Mock, patch
from pathlib import Path

from src.core.tool.registry import ToolRegistry, get_registry, auto_discover_tools
from src.core.tool.types import ToolCategory, ToolCapability, ToolInfo, ToolSchema


class TestToolRegistry:
    """Test cases for ToolRegistry class."""

    def test_registry_initialization(self):
        """Test registry initializes with empty state."""
        registry = ToolRegistry()

        assert registry._tools == {}
        assert registry._categories == {}
        assert registry._capabilities == {}
        assert not registry._auto_discovered

    def test_get_tool_not_found(self):
        """Test getting a non-existent tool returns None."""
        registry = ToolRegistry()

        assert registry.get_tool("nonexistent") is None

    def test_is_tool_registered(self):
        """Test checking if tools are registered."""
        registry = ToolRegistry()

        assert not registry.is_tool_registered("test_tool")

        # Mock a tool
        mock_tool = Mock()
        mock_tool.name = "test_tool"
        registry._tools["test_tool"] = mock_tool

        assert registry.is_tool_registered("test_tool")

    def test_list_tool_names_empty(self):
        """Test listing tool names when registry is empty."""
        registry = ToolRegistry()

        assert registry.list_tool_names() == []

    def test_list_categories_empty(self):
        """Test listing categories when registry is empty."""
        registry = ToolRegistry()

        assert registry.list_categories() == []

    def test_list_capabilities_empty(self):
        """Test listing capabilities when registry is empty."""
        registry = ToolRegistry()

        assert registry.list_capabilities() == []

    @patch('src.core.tool.registry.importlib.import_module')
    @patch('src.core.tool.registry.Path')
    def test_auto_discover_tools(self, mock_path_class, mock_import):
        """Test auto-discovery of tools."""
        # Mock the tools directory
        mock_tools_dir = Mock()
        mock_tools_dir.exists.return_value = True
        mock_tools_dir.glob.return_value = [
            Mock(stem='test_tool')
        ]
        mock_path_class.return_value = mock_tools_dir

        # Mock a tool module
        mock_module = Mock()
        mock_func = Mock()
        mock_func.__name__ = "test_function"
        mock_func.__doc__ = "Test function.\n\nArgs:\n    param: A parameter\n\nReturns:\n    dict: Result"
        mock_func.__module__ = "src.agents.tools.test_tool"

        mock_import.return_value = mock_module

        # Mock inspect.getmembers to return our test function
        with patch('src.core.tool.registry.inspect.getmembers') as mock_getmembers:
            mock_getmembers.return_value = [("test_function", mock_func)]

            registry = ToolRegistry()
            registry.auto_discover_tools("/fake/path")

            assert registry._auto_discovered
            assert "test_function" in registry._tools

    def test_get_tools_by_category(self):
        """Test filtering tools by category."""
        registry = ToolRegistry()

        # Create mock tools
        mock_tool1 = Mock(spec=ToolInfo)
        mock_tool1.name = "tool1"
        mock_tool2 = Mock(spec=ToolInfo)
        mock_tool2.name = "tool2"

        registry._tools = {"tool1": mock_tool1, "tool2": mock_tool2}
        registry._categories = {ToolCategory.FILE_SYSTEM: {"tool1", "tool2"}}

        tools = registry.get_tools_by_category(ToolCategory.FILE_SYSTEM)

        assert len(tools) == 2
        assert mock_tool1 in tools
        assert mock_tool2 in tools

    def test_get_tools_by_capability(self):
        """Test filtering tools by capability."""
        registry = ToolRegistry()

        # Create mock tools
        mock_tool1 = Mock(spec=ToolInfo)
        mock_tool1.name = "tool1"

        registry._tools = {"tool1": mock_tool1}
        registry._capabilities = {ToolCapability.READ_FILES: {"tool1"}}

        tools = registry.get_tools_by_capability(ToolCapability.READ_FILES)

        assert len(tools) == 1
        assert mock_tool1 in tools

    def test_find_tools_by_name_pattern(self):
        """Test finding tools by name pattern."""
        registry = ToolRegistry()

        # Create mock tools
        mock_tool1 = Mock(spec=ToolInfo)
        mock_tool1.name = "read_tool"
        mock_tool2 = Mock(spec=ToolInfo)
        mock_tool2.name = "write_tool"
        mock_tool3 = Mock(spec=ToolInfo)
        mock_tool3.name = "grep_tool"

        registry._tools = {
            "read_tool": mock_tool1,
            "write_tool": mock_tool2,
            "grep_tool": mock_tool3
        }

        # Test pattern matching
        tools = registry.find_tools_by_name_pattern("tool")
        assert len(tools) == 3

        tools = registry.find_tools_by_name_pattern("read")
        assert len(tools) == 1
        assert mock_tool1 in tools

    def test_get_tools_by_multiple_capabilities(self):
        """Test getting tools that have multiple capabilities."""
        registry = ToolRegistry()

        # Create mock tools
        mock_tool1 = Mock(spec=ToolInfo)
        mock_tool1.name = "tool1"
        mock_tool2 = Mock(spec=ToolInfo)
        mock_tool2.name = "tool2"

        registry._tools = {"tool1": mock_tool1, "tool2": mock_tool2}
        registry._capabilities = {
            ToolCapability.READ_FILES: {"tool1", "tool2"},
            ToolCapability.WRITE_FILES: {"tool1"}
        }

        # Tool1 has both capabilities, tool2 has only READ_FILES
        tools = registry.get_tools_by_multiple_capabilities([
            ToolCapability.READ_FILES,
            ToolCapability.WRITE_FILES
        ])

        assert len(tools) == 1
        assert mock_tool1 in tools

    def test_get_tools_by_any_capability(self):
        """Test getting tools that have any of the specified capabilities."""
        registry = ToolRegistry()

        # Create mock tools
        mock_tool1 = Mock(spec=ToolInfo)
        mock_tool1.name = "tool1"
        mock_tool2 = Mock(spec=ToolInfo)
        mock_tool2.name = "tool2"
        mock_tool3 = Mock(spec=ToolInfo)
        mock_tool3.name = "tool3"

        registry._tools = {"tool1": mock_tool1, "tool2": mock_tool2, "tool3": mock_tool3}
        registry._capabilities = {
            ToolCapability.READ_FILES: {"tool1"},
            ToolCapability.WRITE_FILES: {"tool2"}
        }

        tools = registry.get_tools_by_any_capability([
            ToolCapability.READ_FILES,
            ToolCapability.WRITE_FILES
        ])

        assert len(tools) == 2
        assert mock_tool1 in tools
        assert mock_tool2 in tools

    def test_get_session_aware_tools(self):
        """Test getting session-aware tools."""
        registry = ToolRegistry()

        # Create mock tools
        mock_tool1 = Mock(spec=ToolInfo)
        mock_tool1.name = "tool1"
        mock_tool1.requires_session = True

        mock_tool2 = Mock(spec=ToolInfo)
        mock_tool2.name = "tool2"
        mock_tool2.requires_session = False

        registry._tools = {"tool1": mock_tool1, "tool2": mock_tool2}

        session_tools = registry.get_session_aware_tools()

        assert len(session_tools) == 1
        assert mock_tool1 in session_tools

    def test_get_async_tools(self):
        """Test getting async tools."""
        registry = ToolRegistry()

        # Create mock tools
        mock_tool1 = Mock(spec=ToolInfo)
        mock_tool1.name = "tool1"
        mock_tool1.is_async = True

        mock_tool2 = Mock(spec=ToolInfo)
        mock_tool2.name = "tool2"
        mock_tool2.is_async = False

        registry._tools = {"tool1": mock_tool1, "tool2": mock_tool2}

        async_tools = registry.get_async_tools()

        assert len(async_tools) == 1
        assert mock_tool1 in async_tools


class TestGlobalRegistry:
    """Test cases for global registry functions."""

    @patch('src.core.tool.registry._registry')
    def test_get_registry(self, mock_registry):
        """Test getting the global registry instance."""
        result = get_registry()
        assert result == mock_registry

    @patch('src.core.tool.registry._registry')
    def test_auto_discover_tools_global(self, mock_registry):
        """Test global auto-discover function."""
        auto_discover_tools("/fake/path")
        mock_registry.auto_discover_tools.assert_called_once_with("/fake/path")