#!/usr/bin/env python3
"""
Terminal Resizing Test

This script demonstrates the difference between fixed-width panels
and responsive panels when the terminal is resized.

Run with: python terminal_resizing_test.py
"""

import shutil
from rich.console import Console
from rich.panel import Panel
from rich.table import Table


def get_terminal_size():
    """Get current terminal dimensions."""
    try:
        size = shutil.get_terminal_size()
        return size.columns, size.lines
    except (OSError, AttributeError):
        return 80, 24


def create_fixed_panel(content: str, title: str) -> Panel:
    """Create a fixed-width panel (problematic approach)."""
    return Panel(
        content,
        title=title,
        title_align="left",
        border_style="white",
        padding=(1, 2),
        width=120,  # Fixed width - will break on smaller terminals!
        style="black on white"
    )


def create_responsive_panel(content: str, title: str) -> Panel:
    """Create a responsive panel (recommended approach)."""
    width, height = get_terminal_size()
    responsive_width = max(60, int(width * 0.9))  # 90% of terminal width, min 60

    return Panel(
        content,
        title=title,
        title_align="left",
        border_style="white",
        padding=(1, 2) if width > 80 else (0, 1),  # Responsive padding
        width=responsive_width,
        style="black on white"
    )


def main():
    """Demonstrate terminal resizing behavior."""
    console = Console()

    console.print("\n[bold cyan]🔧 Terminal Resizing Test[/bold cyan]")
    console.print("[dim]Compare fixed vs responsive panel behavior[/dim]\n")

    # Get current terminal size
    width, height = get_terminal_size()
    console.print(f"Current terminal size: {width}x{height}\n")

    test_content = """This is a test panel to demonstrate terminal resizing behavior.

When you resize your terminal window, fixed-width panels will break or overflow,
while responsive panels automatically adjust to fit the new dimensions.

Try resizing your VSCode terminal window and running this script again to see the difference!"""

    # Show fixed-width panel (problematic)
    console.print("[bold red]❌ Fixed-Width Panel (breaks on resize):[/bold red]")
    fixed_panel = create_fixed_panel(test_content, "Fixed Width Panel")
    console.print(fixed_panel)
    console.print()

    # Show responsive panel (recommended)
    console.print("[bold green]✅ Responsive Panel (adapts to resize):[/bold green]")
    responsive_panel = create_responsive_panel(test_content, "Responsive Panel")
    console.print(responsive_panel)
    console.print()

    # Show sizing info
    console.print("[bold yellow]📊 Panel Sizing Info:[/bold yellow]")
    info_table = Table(show_header=True)
    info_table.add_column("Panel Type", style="cyan")
    info_table.add_column("Width Strategy", style="white")
    info_table.add_column("Resize Behavior", style="white")

    info_table.add_row(
        "Fixed Width",
        "Always 120 characters",
        "Breaks/overflows on smaller terminals"
    )
    info_table.add_row(
        "Responsive",
        f"90% of terminal width (min 60, current: {max(60, int(width * 0.9))})",
        "Automatically adapts to terminal size"
    )

    console.print(info_table)
    console.print("\n[dim]💡 Tip: Resize your terminal and run this script again to see the difference![/dim]")


if __name__ == "__main__":
    main()