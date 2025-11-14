#!/usr/bin/env python3
"""
Mock UI Demo for CLI Improvements Plan

This script demonstrates the proposed UI design with:
- Tool call logs in normal white background
- Agent responses and todo results in black background blocks with white text

Includes responsive design solutions for terminal resizing issues.

Run with: python ui_mock_demo.py
"""

import time
import sys
import shutil
from typing import Dict, Any, Union
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.table import Table
from rich.live import Live
from rich.spinner import Spinner
from rich.columns import Columns
from rich.align import Align
from rich.layout import Layout
from rich.padding import Padding


class MockEventDisplay:
    """Mock display class demonstrating the proposed UI design with responsive features."""

    def __init__(self):
        self.console = Console()
        self.live = None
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

    def _create_responsive_panel(self, content: Any, title: str = "", **kwargs) -> Panel:
        """Create a panel that adapts to terminal size."""
        width = self._get_responsive_panel_width()

        # Adjust padding based on terminal size
        padding = (1, 2) if self._terminal_width > 80 else (0, 1)

        return Panel(
            content,
            title=title,
            title_align="left",
            border_style="white",
            padding=padding,
            width=width,
            style="black on white",
            **kwargs
        )

    def _create_compact_panel(self, content: Any, title: str = "", **kwargs) -> Panel:
        """Create a compact panel for small terminals."""
        return Panel(
            content,
            title=title,
            title_align="left",
            border_style="white",
            padding=(0, 1),
            style="black on white",
            **kwargs
        )

    def simulate_tool_call_start(self, tool_name: str, args: Dict[str, Any]):
        """Display tool call start with normal white background."""
        self.console.print(f"🔧 [TOOL] {tool_name}", style="bold blue")

        # Show arguments
        if args:
            args_str = ", ".join(f"{k}={v}" for k, v in args.items())
            self.console.print(f"   Args: {args_str}", style="dim")

        # Show status
        self.console.print("   Status: Running... (estimated: 1-5s)", end="")

    def simulate_tool_call_complete(self, tool_name: str, status: str, duration: float, result: str = ""):
        """Display tool call completion with normal white background."""
        # Clear the running status line and show completion
        self.console.print("\r\x1b[K", end="")  # Clear line

        if status == "success":
            self.console.print(f"✅ [TOOL] {tool_name} completed in {duration:.2f}s", style="green")
            if result:
                self.console.print(f"   Result: {result}", style="dim")
        else:
            self.console.print(f"❌ [TOOL] {tool_name} failed in {duration:.2f}s", style="red")
            if result:
                self.console.print(f"   Error: {result}", style="red dim")

    def simulate_agent_response(self, response_text: str, title: str = "Agent Response"):
        """Display agent response in black background block with white text."""
        # Use responsive panel that adapts to terminal size
        if self._should_use_compact_layout():
            panel = self._create_compact_panel(response_text, title)
        else:
            panel = self._create_responsive_panel(response_text, title)

        self.console.print(panel)
        self.console.print()  # Add spacing

    def simulate_todo_update(self, todos: list):
        """Display todo list update in black background block with white text."""
        # Create a table for the todo items
        table = Table(show_header=False, show_edge=False, pad_edge=False)
        table.add_column("", style="white", no_wrap=True)
        table.add_column("", style="white")

        for todo in todos:
            status_icon = {
                "completed": "✅",
                "in_progress": "🔄",
                "pending": "⏳"
            }.get(todo["status"], "❓")

            status_text = f"{todo['status']}"
            if "duration" in todo:
                status_text += f" ({todo['duration']})"
            if "priority" in todo:
                status_text += f" - {todo['priority']}"

            table.add_row(f"{status_icon} {todo['content']}", status_text)

        # Use responsive panel that adapts to terminal size
        if self._should_use_compact_layout():
            panel = self._create_compact_panel(table, "Todo List Update")
        else:
            panel = self._create_responsive_panel(table, "Todo List Update")

        self.console.print(panel)
        self.console.print()  # Add spacing

    def simulate_progress_indicator(self, operation: str, duration: float = 2.0):
        """Simulate a progress indicator for long operations."""
        with self.console.status(f"[bold green]{operation}...[/bold green]") as status:
            time.sleep(duration)
        self.console.print(f"✅ {operation} completed", style="green")

    def demonstrate_responsive_behavior(self):
        """Demonstrate how the UI adapts to different terminal sizes."""
        self.console.print("\n[bold cyan]🔧 Responsive Design Demo[/bold cyan]")
        self.console.print(f"Current terminal size: {self._terminal_width}x{self._terminal_height}")
        self.console.print(f"Using {'compact' if self._should_use_compact_layout() else 'full'} layout\n")

        # Show how panels adapt
        test_content = "This is a test panel that demonstrates responsive behavior. The width and padding adjust based on your terminal size."

        if self._should_use_compact_layout():
            panel = self._create_compact_panel(test_content, "Responsive Panel")
        else:
            panel = self._create_responsive_panel(test_content, "Responsive Panel")

        self.console.print(panel)
        self.console.print()

    def show_terminal_resizing_solutions(self):
        """Show different approaches to handle terminal resizing."""
        self.console.print("\n[bold yellow]💡 Terminal Resizing Solutions[/bold yellow]")

        solutions = [
            ("Responsive Panels", "Panels automatically adjust width based on terminal size"),
            ("Compact Mode", "Simplified layout for terminals < 100 columns"),
            ("Fixed Width Fallback", "Use reasonable fixed widths as fallback"),
            ("Live Updates", "Use Rich Live() for dynamic content updates"),
            ("Graceful Degradation", "Fall back to simple text when Rich fails")
        ]

        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Solution", style="cyan", no_wrap=True)
        table.add_column("Description", style="white")

        for solution, desc in solutions:
            table.add_row(solution, desc)

        self.console.print(table)
        self.console.print()


def main():
    """Run the mock UI demonstration."""
    console = Console()
    display = MockEventDisplay()

    console.print("\n[bold cyan]🖥️  CLI UI Improvements - Mock Demonstration[/bold cyan]")
    console.print("[dim]Demonstrating the proposed design with tool logs and content blocks[/dim]")
    console.print("[dim]Includes responsive design solutions for terminal resizing[/dim]\n")

    # Show responsive behavior first
    display.demonstrate_responsive_behavior()
    display.show_terminal_resizing_solutions()

    # Simulate a typical workflow
    console.print("[bold yellow]📋 Workflow: Analyze Project Structure[/bold yellow]\n")

    # Tool call: read file
    display.simulate_tool_call_start("read", {"filePath": "/home/user/project/src/agents/agent.py"})
    time.sleep(0.5)  # Simulate processing time
    display.simulate_tool_call_complete("read", "success", 1.2, "Successfully read 245 lines from file")

    # Tool call: grep search
    display.simulate_tool_call_start("grep", {"pattern": "class.*Agent", "include": "*.py"})
    time.sleep(0.8)
    display.simulate_tool_call_complete("grep", "success", 0.8, "Found 3 matches in 2 files")

    # Agent response
    agent_response = """I've analyzed the file structure. The project has a modular architecture with clear separation of concerns. Here's what I found:

• Core components in src/core/
• Agent system in src/agents/
• CLI interface in src/cli/

Next steps:
1. Review configuration files
2. Check test coverage
3. Validate dependencies"""
    display.simulate_agent_response(agent_response)

    # Todo update
    todos = [
        {
            "content": "analyze_project_structure",
            "status": "completed",
            "duration": "2.3s"
        },
        {
            "content": "review_configuration",
            "status": "in_progress",
            "priority": "high"
        },
        {
            "content": "validate_dependencies",
            "status": "pending",
            "priority": "medium"
        }
    ]
    display.simulate_todo_update(todos)

    # Another tool call with error
    display.simulate_tool_call_start("list", {"path": "/nonexistent/path"})
    time.sleep(0.3)
    display.simulate_tool_call_complete("list", "error", 0.3, "Path does not exist")

    # Final agent response
    final_response = """The analysis is complete. I found some issues with the project structure that need attention:

⚠️  Missing configuration validation
⚠️  Incomplete test coverage in some modules
✅ Dependencies are properly managed

I recommend addressing the configuration issues first, then improving test coverage."""
    display.simulate_agent_response(final_response, "Analysis Summary")

    console.print("[bold green]✨ Demo completed! This shows the contrast between tool logs and content blocks.[/bold green]")


if __name__ == "__main__":
    main()