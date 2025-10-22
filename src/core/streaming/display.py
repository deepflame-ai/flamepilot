"""Event display and formatting for streaming events.

This module handles the display and formatting of streaming events for user interfaces,
including CLI output, progress indicators, and status updates.
"""

import sys
import time
from typing import Any, Dict, Optional, Callable
from datetime import datetime

from .events import StreamingEvent, EventType


class EventDisplay:
    """Handles display and formatting of streaming events."""

    def __init__(self, output_stream=None, show_timestamps: bool = False, dev_mode: bool = False):
        self.output_stream = output_stream or sys.stdout
        self.show_timestamps = show_timestamps
        self.dev_mode = dev_mode
        self.last_tool_status = {}  # Track tool execution status
        self.spinner_chars = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
        self.spinner_index = 0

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
            self._display_tool_call_start(data)
        elif event_type == 'tool_call_complete':
            self._display_tool_call_complete(data)
        elif event_type == 'tool_call_progress':
            self._display_tool_call_progress(data)
        elif event_type == 'iteration_start':
            self._display_iteration_start(data)
        elif event_type == 'iteration_complete':
            self._display_iteration_complete(data)
        elif event_type == 'error':
            self._display_error(data)
        elif event_type == 'response_chunk':
            self._display_response_chunk(data)
        elif event_type == 'final_response':
            self._display_final_response(data)
        elif event_type == 'system_status':
            self._display_system_status(data)
        else:
            self._display_generic_event(event_type, data)

    def _display_dev_info(self, event):
        """Display developer information."""
        print(f"\n[DEV] Event: {event}", file=self.output_stream)

    def _display_tool_call_start(self, data: Dict[str, Any]):
        """Display tool call start."""
        tool_name = data.get('tool_name', 'unknown_tool')
        complexity = data.get('estimated_complexity', 'medium')
        tool_args = data.get('tool_args', {})
        execution_type = data.get('execution_type', 'manual')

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

    def _display_tool_call_complete(self, data: Dict[str, Any]):
        """Display tool call completion."""
        tool_name = data.get('tool_name', 'unknown_tool')
        status = data.get('status', 'unknown')
        execution_time = data.get('execution_time', 0.0)
        result_summary = data.get('result_summary', '')
        execution_type = data.get('execution_type', 'manual')

        # Clear the running status line
        self._clear_line()

        # Show completion status
        source_indicator = "🤖" if execution_type == 'model' else "🔧"

        if status == 'error':
            print(f"\n{source_indicator} [TOOL] {tool_name} ❌ Failed in {execution_time:.2f}s", file=self.output_stream)
            error_details = data.get('error', 'Unknown error')
            print(f"   Error: {error_details}", file=self.output_stream)
        else:
            print(f"\n{source_indicator} [TOOL] {tool_name} ✅ Completed in {execution_time:.2f}s", file=self.output_stream)

        # Show result summary if available
        if result_summary and len(result_summary) < 200:  # Don't show very long summaries
            print(f"   Result: {result_summary}", file=self.output_stream)

        # Clean up tracking
        if tool_name in self.last_tool_status:
            del self.last_tool_status[tool_name]

    def _display_tool_call_progress(self, data: Dict[str, Any]):
        """Display tool call progress."""
        tool_name = data.get('tool_name', 'unknown_tool')
        progress = data.get('progress', 0)
        message = data.get('message', '')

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

    def _display_error(self, data: Dict[str, Any]):
        """Display error event."""
        error_message = data.get('error_message', 'Unknown error')
        error_type = data.get('error_type', 'execution_error')
        recoverable = data.get('recoverable', False)
        suggested_action = data.get('suggested_action')

        print(f"\n❌ [ERROR] {error_message}", file=self.output_stream)

        if suggested_action:
            print(f"💡 Suggested action: {suggested_action}", file=self.output_stream)

    def _display_response_chunk(self, data: Dict[str, Any]):
        """Display response chunk."""
        text = data.get('text', '')
        is_final = data.get('is_final', False)

        # For streaming responses, just print the text
        print(text, end='', flush=True, file=self.output_stream)

        if is_final:
            print(file=self.output_stream)  # Add newline at end

    def _display_final_response(self, data: Dict[str, Any]):
        """Display final response."""
        text = data.get('text', '')
        print(f"\n{text}", file=self.output_stream)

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