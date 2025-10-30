"""Event display and formatting for streaming events.

This module handles the display and formatting of streaming events for user interfaces,
including CLI output, progress indicators, and status updates.
"""

import sys
import time
import shutil
from typing import Any, Dict, Optional, Callable, Union
from datetime import datetime

from .events import StreamingEvent, EventType

# Rich imports - optional for graceful fallback
try:
    from rich.console import Console as RichConsole
    from rich.panel import Panel as RichPanel
    from rich.table import Table as RichTable
    from rich.text import Text as RichText
    RICH_AVAILABLE = True
except ImportError:
    RichConsole = None
    RichPanel = None
    RichTable = None
    RichText = None
    RICH_AVAILABLE = False


class EventDisplay:
    """Handles display and formatting of streaming events with responsive design."""

    def __init__(self, output_stream=None, show_timestamps: bool = False, dev_mode: bool = False, use_rich: bool = True):
        self.output_stream = output_stream or sys.stdout
        self.show_timestamps = show_timestamps
        self.dev_mode = dev_mode
        self.use_rich = use_rich and RICH_AVAILABLE
        self.last_tool_status = {}  # Track tool execution status
        self.spinner_chars = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
        self.spinner_index = 0

        # Initialize Rich console if available
        if self.use_rich and RichConsole:
            self.console = RichConsole(file=self.output_stream)
        else:
            self.console = None

        # Terminal size tracking
        self._terminal_width = self._get_terminal_width()
        self._terminal_height = self._get_terminal_height()

    def _get_terminal_width(self) -> int:
        """Get current terminal width."""
        try:
            return shutil.get_terminal_size().columns
        except (OSError, AttributeError):
            return 80  # Default fallback

    def _get_terminal_height(self) -> int:
        """Get current terminal height."""
        try:
            return shutil.get_terminal_size().lines
        except (OSError, AttributeError):
            return 24  # Default fallback

    def _get_responsive_panel_width(self, max_width_percent: float = 0.9) -> int:
        """Calculate responsive panel width based on terminal size."""
        return max(60, int(self._terminal_width * max_width_percent))

    def _should_use_compact_layout(self) -> bool:
        """Determine if we should use compact layout for small terminals."""
        return self._terminal_width < 100

    def _create_responsive_panel(self, content: Any, title: str = "", **kwargs) -> Any:
        """Create a panel that adapts to terminal size."""
        if not self.use_rich or not RichPanel:
            # Fallback to plain text
            return f"\n{'='*50}\n{title}\n{'='*50}\n{content}\n{'='*50}"

        width = self._get_responsive_panel_width()

        # Adjust padding based on terminal size
        padding = (1, 2) if self._terminal_width > 80 else (0, 1)

        return RichPanel(
            content,
            title=title,
            title_align="left",
            border_style="white",
            padding=padding,
            width=width,
            style="black on white",
            **kwargs
        )

    def _create_compact_panel(self, content: Any, title: str = "", **kwargs) -> Any:
        """Create a compact panel for small terminals."""
        if not self.use_rich or not RichPanel:
            # Fallback to plain text
            return f"\n{title}:\n{content}"

        return RichPanel(
            content,
            title=title,
            title_align="left",
            border_style="white",
            padding=(0, 1),
            style="black on white",
            **kwargs
        )

    def display_event(self, event: StreamingEvent):
        """Display a streaming event."""
        if isinstance(event, dict):
            # Handle dict format for backward compatibility
            event_type = event.get('type')
            data = event.get('data', {})
        else:
            event_type = event.streaming_type
            data = event.data

        if self.dev_mode:
            self._display_dev_info(event)

        # Route to appropriate display method
        if event_type == 'tool_call_start':
            self._display_tool_call_start(event)
        elif event_type == 'tool_call_complete':
            self._display_tool_call_complete(event)
        elif event_type == 'tool_call_progress':
            self._display_tool_call_progress(event)
        elif event_type == 'iteration_start':
            self._display_iteration_start(data)
        elif event_type == 'iteration_complete':
            self._display_iteration_complete(data)
        elif event_type == 'error':
            self._display_error(event)
        elif event_type == 'response_chunk':
            self._display_response_chunk(data)
        elif event_type == 'final_response':
            self._display_final_response(data)
        elif event_type == 'agent_response':
            self._display_agent_response(data)
        elif event_type == 'todo_update':
            self._display_todo_update(data)
        elif event_type == 'system_status':
            self._display_system_status(data)
        else:
            self._display_generic_event(event_type or "unknown", data)

    def _display_dev_info(self, event):
        """Display developer information."""
        print(f"\n[DEV] Event: {event}\n", file=self.output_stream)
        
        if hasattr(event, 'content') and event.content and event.content.parts:
            for part in event.content.parts:
                if hasattr(part, 'text') and part.text:
                    print(f"\n[DEV] {part.text = }\n", file=self.output_stream)

    def _display_tool_call_start(self, event):
        """Display tool call start using computed properties."""
        tool_name = event.tool_name or 'unknown_tool'
        complexity = event.streaming_data.get('estimated_complexity', 'medium') if event.streaming_data else 'medium'
        tool_args = event.tool_args or {}
        execution_type = event.streaming_data.get('execution_type', 'manual') if event.streaming_data else 'manual'

        # Clear any previous status line
        self._clear_line()

        # Show execution source
        source_indicator = "🤖" if execution_type == 'model' else "🔧"

        print(f"\n{source_indicator} [TOOL] {tool_name}", end='', file=self.output_stream)

        # Show arguments preview
        args_preview = self._format_tool_args_preview(tool_args, tool_name)
        if args_preview:
            if tool_name in ['bash', 'openfoam_bash', 'deepflame_bash']:
                print(f"\n   Command: {args_preview}", end='', file=self.output_stream)
            else:
                print(f"\n   Args: {args_preview}", end='', file=self.output_stream)

        # Show status with ETA
        eta_text = self._get_eta_text(complexity)
        print(f"\n   Status: Running... (estimated: {eta_text})", end='', flush=True, file=self.output_stream)

        # Track this tool
        self.last_tool_status[tool_name] = {
            'start_time': time.time(),
            'complexity': complexity,
            'execution_type': execution_type
        }

    def _display_tool_call_complete(self, event):
        """Display tool call completion using computed properties."""
        tool_name = event.tool_name or 'unknown_tool'
        status = event.streaming_data.get('status', 'unknown') if event.streaming_data else 'unknown'
        execution_time = event.streaming_data.get('execution_time', 0.0) if event.streaming_data else 0.0
        result_summary = event.streaming_data.get('result_summary', '') if event.streaming_data else ''
        execution_type = event.streaming_data.get('execution_type', 'manual') if event.streaming_data else 'manual'

        # Clear the running status line
        self._clear_line()

        # Show completion status
        source_indicator = "🤖" if execution_type == 'model' else "🔧"

        if status == 'error':
            print(f"\n{source_indicator} [TOOL] {tool_name} ❌ Failed in {execution_time:.2f}s", file=self.output_stream)
            error_details = event.streaming_data.get('error', 'Unknown error') if event.streaming_data else 'Unknown error'
            print(f"   Error: {error_details}", file=self.output_stream)
        else:
            print(f"\n{source_indicator} [TOOL] {tool_name} ✅ Completed in {execution_time:.2f}s", file=self.output_stream)

        # Show result summary if available
        if result_summary and len(result_summary) < 200:  # Don't show very long summaries
            print(f"   Result: {result_summary}", file=self.output_stream)

        # Clean up tracking
        if tool_name in self.last_tool_status:
            del self.last_tool_status[tool_name]

    def _display_tool_call_progress(self, event):
        """Display tool call progress using computed properties."""
        tool_name = event.tool_name or 'unknown_tool'
        progress = event.streaming_data.get('progress', 0) if event.streaming_data else 0
        message = event.streaming_data.get('message', '') if event.streaming_data else ''

        # Update progress indicator
        if tool_name in self.last_tool_status:
            spinner = self.spinner_chars[self.spinner_index % len(self.spinner_chars)]
            self.spinner_index += 1

            self._clear_line()
            print(f"\r   {spinner} {message} ({progress}%)", end='', flush=True, file=self.output_stream)

    def _display_iteration_start(self, data: Dict[str, Any]):
        """Display iteration start."""
        iteration = data.get('iteration', 0)
        max_iterations = data.get('max_iterations', 0)
        agent_name = data.get('agent_name', 'unknown')

        print(f"\n🔄 [ITERATION] Starting iteration {iteration}/{max_iterations} with {agent_name}", file=self.output_stream)

    def _display_iteration_complete(self, data: Dict[str, Any]):
        """Display iteration completion."""
        iteration = data.get('iteration', 0)
        total_time = data.get('total_time', 0.0)
        had_error = data.get('had_error', False)

        status_icon = "❌" if had_error else "✅"
        print(f"\n{status_icon} [ITERATION] Completed iteration {iteration} in {total_time:.2f}s", file=self.output_stream)

    def _display_error(self, event):
        """Display error event using ADK error fields."""
        error_message = getattr(event, 'error_message', None) or 'Unknown error'
        error_code = getattr(event, 'error_code', None) or 'UNKNOWN_ERROR'
        recoverable = event.streaming_data.get('recoverable', False) if event.streaming_data else False
        suggested_action = event.streaming_data.get('suggested_action') if event.streaming_data else None

        print(f"\n❌ [ERROR] {error_message}", file=self.output_stream)
        if error_code != 'UNKNOWN_ERROR':
            print(f"   Code: {error_code}", file=self.output_stream)

        if suggested_action:
            print(f"💡 Suggested action: {suggested_action}", file=self.output_stream)

    def _display_response_chunk(self, data: Dict[str, Any]):
        """Display response chunk."""
        text = data.get('text', '')
        is_final = data.get('is_final', False)

        # For streaming responses, just print the text
        print(f"\n🤖 [AGENT] {text}\n", end='', flush=True, file=self.output_stream)

        if is_final:
            print(file=self.output_stream)  # Add newline at end

    def _display_final_response(self, data: Dict[str, Any]):
        """Display final response in black background block."""
        text = data.get('text', '')
        self._display_content_block(text, "Agent Response")

    def _display_agent_response(self, data: Dict[str, Any]):
        """Display agent response in black background block."""
        text = data.get('text', '')
        title = data.get('title', 'Agent Response')
        self._display_content_block(text, title)

    def _display_todo_update(self, data: Dict[str, Any]):
        """Display todo list update in black background block."""
        todos = data.get('todos', [])

        if not RichTable or not self.use_rich:
            # Fallback to plain text
            print(f"\nTodo List Update:", file=self.output_stream)
            for todo in todos:
                status_icon = {
                    "completed": "✅",
                    "in_progress": "🔄",
                    "pending": "⏳"
                }.get(todo.get("status"), "❓")
                content = todo.get("content", "")
                status = todo.get("status", "")
                duration = todo.get("duration", "")
                priority = todo.get("priority", "")
                print(f"  {status_icon} {content} ({status}{f' - {duration}' if duration else ''}{f' - {priority}' if priority else ''})", file=self.output_stream)
            print(file=self.output_stream)
            return

        # Create a table for the todo items
        table = RichTable(show_header=False, show_edge=False, pad_edge=False)
        table.add_column("", style="white", no_wrap=True)
        table.add_column("", style="white")

        for todo in todos:
            status_icon = {
                "completed": "✅",
                "in_progress": "🔄",
                "pending": "⏳"
            }.get(todo.get("status"), "❓")

            status_text = todo.get("status", "")
            if "duration" in todo:
                status_text += f" ({todo['duration']})"
            if "priority" in todo:
                status_text += f" - {todo['priority']}"

            table.add_row(f"{status_icon} {todo.get('content', '')}", status_text)

        # Use responsive panel
        if self._should_use_compact_layout():
            panel = self._create_compact_panel(table, "Todo List Update")
        else:
            panel = self._create_responsive_panel(table, "Todo List Update")

        if self.console:
            self.console.print(panel)
        else:
            print(panel, file=self.output_stream)
        print(file=self.output_stream)  # Add spacing

    def _display_content_block(self, content: str, title: str = ""):
        """Display content in a black background block."""
        if self._should_use_compact_layout():
            panel = self._create_compact_panel(content, title)
        else:
            panel = self._create_responsive_panel(content, title)

        if self.console:
            self.console.print(panel)
        else:
            print(panel, file=self.output_stream)
        print(file=self.output_stream)  # Add spacing

    def _display_system_status(self, data: Dict[str, Any]):
        """Display system status."""
        status = data.get('status', 'unknown')
        message = data.get('message', '')
        category = data.get('category', 'system')

        icon = {
            'info': 'ℹ️',
            'warning': '⚠️',
            'error': '❌',
            'success': '✅'
        }.get(status, 'ℹ️')

        print(f"\n{icon} [{category.upper()}] {message}", file=self.output_stream)

    def _display_generic_event(self, event_type: str, data: Dict[str, Any]):
        """Display generic event."""
        print(f"\n[EVENT] {event_type}: {data}", file=self.output_stream)

    def _format_tool_args_preview(self, tool_args: Dict[str, Any], tool_name: str) -> str:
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

    def _get_eta_text(self, complexity: str) -> str:
        """Get estimated time text based on complexity."""
        eta_map = {
            'low': '< 1s',
            'medium': '1-5s',
            'high': '5-30s',
            'very_high': '30s+'
        }
        return eta_map.get(complexity, 'unknown')

    def _clear_line(self):
        """Clear the current line."""
        print('\r\x1b[K', end='', file=self.output_stream)

    def show_progress_summary(self):
        """Show a summary of current progress."""
        if self.last_tool_status:
            print(f"\n📊 Active tools: {len(self.last_tool_status)}", file=self.output_stream)
            for tool_name, status in self.last_tool_status.items():
                elapsed = time.time() - status['start_time']
                print(f"   • {tool_name}: {elapsed:.1f}s elapsed", file=self.output_stream)

    def create_display_handler(self) -> Callable[[StreamingEvent], None]:
        """Create a display handler function for use with consumers."""
        def handler(event: StreamingEvent):
            self.display_event(event)
        return handler


class ProgressTracker:
    """Tracks progress across multiple operations."""

    def __init__(self):
        self.operations = {}
        self.start_time = time.time()

    def start_operation(self, operation_id: str, description: str, total_steps: Optional[int] = None):
        """Start tracking an operation."""
        self.operations[operation_id] = {
            'description': description,
            'start_time': time.time(),
            'total_steps': total_steps,
            'current_step': 0,
            'status': 'running'
        }

    def update_operation(self, operation_id: str, current_step: Optional[int] = None, status: Optional[str] = None):
        """Update operation progress."""
        if operation_id in self.operations:
            op = self.operations[operation_id]
            if current_step is not None:
                op['current_step'] = current_step
            if status:
                op['status'] = status

    def complete_operation(self, operation_id: str, success: bool = True):
        """Mark operation as completed."""
        if operation_id in self.operations:
            op = self.operations[operation_id]
            op['status'] = 'completed' if success else 'failed'
            op['end_time'] = time.time()
            op['duration'] = op['end_time'] - op['start_time']

    def get_summary(self) -> Dict[str, Any]:
        """Get progress summary."""
        total_ops = len(self.operations)
        completed_ops = sum(1 for op in self.operations.values() if op['status'] == 'completed')
        failed_ops = sum(1 for op in self.operations.values() if op['status'] == 'failed')
        running_ops = sum(1 for op in self.operations.values() if op['status'] == 'running')

        return {
            'total_operations': total_ops,
            'completed': completed_ops,
            'failed': failed_ops,
            'running': running_ops,
            'total_time': time.time() - self.start_time,
            'operations': self.operations
        }


# Global display instance
_display = EventDisplay()


def get_event_display() -> EventDisplay:
    """Get the global event display instance."""
    return _display


def display_event(event: StreamingEvent):
    """Convenience function to display an event."""
    _display.display_event(event)


__all__ = [
    "EventDisplay",
    "ProgressTracker",
    "get_event_display",
    "display_event"
]