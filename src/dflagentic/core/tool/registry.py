"""Tool registry system for centralized tool management.

This module provides a registry pattern for tool registration and discovery,
with auto-discovery from the tools directory.
"""

import importlib
import inspect
import os
from typing import Dict, Any, List, Optional, Callable, Set
from pathlib import Path

from .types import ToolCategory, ToolCapability, ToolSchema, ToolInfo, ToolParameter


class ToolRegistry:
    """Central registry for tool management and discovery."""

    def __init__(self):
        self._tools: Dict[str, ToolInfo] = {}
        self._categories: Dict[ToolCategory, Set[str]] = {}
        self._capabilities: Dict[ToolCapability, Set[str]] = {}
        self._auto_discovered = False

    def auto_discover_tools(self, tools_dir: Optional[str] = None) -> None:
        """Auto-discover and register tools from the tools directory.

        Args:
            tools_dir: Path to tools directory. Defaults to src/agents/tools/
        """
        if self._auto_discovered:
            return  # Already discovered

        if tools_dir is None:
            # Default to src/agents/tools relative to this file
            current_dir = Path(__file__).parent
            tools_dir = str(current_dir.parent.parent / "agents" / "tools")

        tools_path = Path(tools_dir)
        if not tools_path.exists():
            raise ValueError(f"Tools directory not found: {tools_path}")

        # Import all tool modules
        for py_file in tools_path.glob("*.py"):
            if py_file.name.startswith("__"):
                continue  # Skip __init__.py and __pycache__

            module_name = py_file.stem
            try:
                # Import the module
                module = importlib.import_module(f"dflagentic.agents.tools.{module_name}")

                # Find tool functions in the module
                for name, obj in inspect.getmembers(module):
                    if (inspect.isfunction(obj) and
                        not name.startswith("_") and
                        name != "main"):  # Skip private functions and main

                        # Only register functions that are actually defined in this module
                        if (hasattr(obj, '__module__') and
                            obj.__module__ == f"dflagentic.agents.tools.{module_name}" and
                            self._is_tool_function(obj)):
                            self._register_tool_function(obj, module_name)

            except Exception as e:
                print(f"Warning: Failed to import tool module {module_name}: {e}")
                continue

        self._auto_discovered = True

    def _is_tool_function(self, func: Callable) -> bool:
        """Check if a function looks like a tool function."""
        try:
            # Check signature - should have parameters and return Dict[str, Any]
            sig = inspect.signature(func)

            # Check return annotation if available
            if sig.return_annotation != inspect.Signature.empty:
                return_annotation = str(sig.return_annotation)
                if "Dict" in return_annotation or "dict" in return_annotation:
                    return True

            # Check docstring for tool-like patterns
            doc = func.__doc__ or ""
            if "Args:" in doc and ("Returns:" in doc or "Return:" in doc):
                return True

            # Check if function name is in known tool patterns
            known_tools = {
                'read', 'write', 'edit', 'bash', 'grep', 'glob', 'list',
                'todoread', 'todowrite', 'openfoam_bash', 'deepflame_bash'
            }
            if func.__name__ in known_tools:
                return True

            return False

        except Exception:
            return False

    def _register_tool_function(self, func: Callable, module_name: str) -> None:
        """Register a tool function with the registry."""
        tool_name = func.__name__

        # Create tool schema from function inspection
        schema = self._create_schema_from_function(func)

        # Create tool info
        tool_info = ToolInfo(
            name=tool_name,
            function=func,
            tool_schema=schema,
            module=module_name,
            is_async=inspect.iscoroutinefunction(func),
            requires_session=self._requires_session(func)
        )

        # Register the tool
        self._tools[tool_name] = tool_info

        # Update category and capability indices
        category = schema.category
        if category not in self._categories:
            self._categories[category] = set()
        self._categories[category].add(tool_name)

        for capability in schema.capabilities:
            if capability not in self._capabilities:
                self._capabilities[capability] = set()
            self._capabilities[capability].add(tool_name)

    def _create_schema_from_function(self, func: Callable) -> ToolSchema:
        """Create a ToolSchema from function inspection."""
        sig = inspect.signature(func)
        doc = func.__doc__ or ""

        # Extract description from docstring
        description = self._extract_description_from_docstring(doc)

        # Determine category and capabilities based on function name and parameters
        category, capabilities = self._infer_category_and_capabilities(func)

        # Create parameters from function signature
        parameters = {}
        for param_name, param in sig.parameters.items():
            if param_name == 'self':  # Skip self parameter for methods
                continue

            param_schema = ToolParameter(
                name=param_name,
                type=self._map_param_type(param.annotation),
                description=self._extract_param_description(doc, param_name),
                required=param.default == inspect.Parameter.empty
            )

            if param.default != inspect.Parameter.empty:
                param_schema.default = param.default

            parameters[param_name] = param_schema

        return ToolSchema(
            name=func.__name__,
            description=description,
            category=category,
            capabilities=capabilities,
            parameters=parameters
        )

    def _extract_description_from_docstring(self, docstring: str) -> str:
        """Extract description from function docstring."""
        if not docstring:
            return "No description available"

        lines = docstring.strip().split('\n')
        description_lines = []

        for line in lines:
            line = line.strip()
            if line.startswith(('Args:', 'Returns:', 'Return:', 'Raises:', 'Note:', 'Notes:')):
                break
            if line:
                description_lines.append(line)

        return ' '.join(description_lines) if description_lines else "No description available"

    def _extract_param_description(self, docstring: str, param_name: str) -> str:
        """Extract parameter description from docstring."""
        if not docstring:
            return f"Parameter {param_name}"

        lines = docstring.split('\n')
        in_args = False

        for line in lines:
            line = line.strip()
            if line.startswith('Args:'):
                in_args = True
                continue
            elif line.startswith(('Returns:', 'Return:', 'Raises:', 'Note:')):
                in_args = False
                continue

            if in_args and line.startswith(f'{param_name}:'):
                return line.split(':', 1)[1].strip()

        return f"Parameter {param_name}"

    def _infer_category_and_capabilities(self, func: Callable) -> tuple[ToolCategory, List[ToolCapability]]:
        """Infer category and capabilities from function name and signature."""
        name = func.__name__.lower()

        # File system tools
        if name in ['read', 'write', 'edit', 'list']:
            return ToolCategory.FILE_SYSTEM, [ToolCapability.READ_FILES, ToolCapability.WRITE_FILES]

        # Code analysis tools
        elif name in ['grep', 'glob']:
            return ToolCategory.CODE_ANALYSIS, [ToolCapability.SEARCH_CONTENT]

        # System tools
        elif name in ['bash', 'openfoam_bash', 'deepflame_bash']:
            capabilities = [ToolCapability.EXECUTE_COMMANDS]
            if 'openfoam' in name:
                capabilities.append(ToolCapability.RUN_SIMULATIONS)
            if 'deepflame' in name:
                capabilities.append(ToolCapability.RUN_SIMULATIONS)
            return ToolCategory.CFD_SIMULATION, capabilities

        # Session management tools
        elif 'todo' in name:
            return ToolCategory.SESSION_MANAGEMENT, [ToolCapability.MANAGE_SESSIONS]

        # Utility tools
        elif name in ['list_openfoam_utils', 'list_deepflame_utils']:
            return ToolCategory.UTILITY, [ToolCapability.SYSTEM_INFO]

        # Default
        else:
            return ToolCategory.UTILITY, []

    def _map_param_type(self, annotation) -> str:
        """Map Python type annotation to string type."""
        if annotation == inspect.Parameter.empty:
            return "string"

        type_str = str(annotation).lower()

        if 'str' in type_str:
            return "string"
        elif 'int' in type_str:
            return "integer"
        elif 'bool' in type_str:
            return "boolean"
        elif 'list' in type_str or 'dict' in type_str:
            return "array" if 'list' in type_str else "object"
        elif 'float' in type_str:
            return "number"
        else:
            return "string"

    def _requires_session(self, func: Callable) -> bool:
        """Check if function requires session context."""
        return func.__name__ in ['todoread', 'todowrite']

    def get_tool(self, name: str) -> Optional[ToolInfo]:
        """Get a tool by name."""
        return self._tools.get(name)

    def get_all_tools(self) -> Dict[str, ToolInfo]:
        """Get all registered tools."""
        return self._tools.copy()

    def get_tools_by_category(self, category: ToolCategory) -> List[ToolInfo]:
        """Get tools by category."""
        tool_names = self._categories.get(category, set())
        return [self._tools[name] for name in tool_names if name in self._tools]

    def get_tools_by_capability(self, capability: ToolCapability) -> List[ToolInfo]:
        """Get tools by capability."""
        tool_names = self._capabilities.get(capability, set())
        return [self._tools[name] for name in tool_names if name in self._tools]

    def list_tool_names(self) -> List[str]:
        """List all registered tool names."""
        return list(self._tools.keys())

    def list_categories(self) -> List[ToolCategory]:
        """List all categories with registered tools."""
        return list(self._categories.keys())

    def list_capabilities(self) -> List[ToolCapability]:
        """List all capabilities with registered tools."""
        return list(self._capabilities.keys())

    def is_tool_registered(self, name: str) -> bool:
        """Check if a tool is registered."""
        return name in self._tools

    def find_tools_by_name_pattern(self, pattern: str) -> List[ToolInfo]:
        """Find tools whose names match the given pattern (case-insensitive)."""
        pattern_lower = pattern.lower()
        return [tool for name, tool in self._tools.items()
                if pattern_lower in name.lower()]

    def get_tools_by_multiple_capabilities(self, capabilities: List[ToolCapability]) -> List[ToolInfo]:
        """Get tools that have all the specified capabilities."""
        if not capabilities:
            return []

        # Start with tools that have the first capability
        tool_names = self._capabilities.get(capabilities[0], set())

        # Intersect with tools that have each additional capability
        for capability in capabilities[1:]:
            capability_tools = self._capabilities.get(capability, set())
            tool_names = tool_names.intersection(capability_tools)

        return [self._tools[name] for name in tool_names if name in self._tools]

    def get_tools_by_any_capability(self, capabilities: List[ToolCapability]) -> List[ToolInfo]:
        """Get tools that have at least one of the specified capabilities."""
        tool_names = set()
        for capability in capabilities:
            tool_names.update(self._capabilities.get(capability, set()))

        return [self._tools[name] for name in tool_names if name in self._tools]

    def get_session_aware_tools(self) -> List[ToolInfo]:
        """Get tools that require session context."""
        return [tool for tool in self._tools.values() if tool.requires_session]

    def get_async_tools(self) -> List[ToolInfo]:
        """Get tools that are async."""
        return [tool for tool in self._tools.values() if tool.is_async]


# Global registry instance
_registry = ToolRegistry()


def get_registry() -> ToolRegistry:
    """Get the global tool registry instance."""
    return _registry


def auto_discover_tools(tools_dir: Optional[str] = None) -> None:
    """Auto-discover tools from the tools directory."""
    _registry.auto_discover_tools(tools_dir)


__all__ = [
    "ToolRegistry",
    "get_registry",
    "auto_discover_tools"
]