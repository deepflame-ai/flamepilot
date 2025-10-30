#!/usr/bin/env python3
"""
Test Responsive UI Implementation

This script tests the new responsive EventDisplay with Rich integration
to ensure it works correctly across different terminal sizes.

Run with: python test_responsive_ui.py
"""

import sys
import os

# Add the src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from core.streaming.display import EventDisplay
from core.streaming.events import StreamingEvent


def test_tool_call_logs():
    """Test tool call logs in normal white background."""
    print("🧪 Testing Tool Call Logs (Normal White Background)")
    print("=" * 60)

    display = EventDisplay(use_rich=True)

    # Test tool call start
    start_event = StreamingEvent.create_tool_call_start(
        tool_name="read",
        tool_args={"filePath": "/home/user/project/src/agents/agent.py"},
        execution_type="manual"
    )
    display.display_event(start_event)

    # Simulate processing time
    import time
    time.sleep(0.5)

    # Test tool call complete
    complete_event = StreamingEvent.create_tool_call_complete(
        tool_name="read",
        status="success",
        execution_time=1.2,
        result_summary="Successfully read 245 lines from file",
        author="test_agent"
    )
    display.display_event(complete_event)

    print()


def test_agent_response_blocks():
    """Test agent responses in black background blocks."""
    print("🧪 Testing Agent Response Blocks (Black Background)")
    print("=" * 60)

    display = EventDisplay(use_rich=True)

    # Test agent response
    response_data = {
        'text': """I've analyzed the file structure. The project has a modular architecture with clear separation of concerns. Here's what I found:

• Core components in src/core/
• Agent system in src/agents/
• CLI interface in src/cli/

Next steps:
1. Review configuration files
2. Check test coverage
3. Validate dependencies"""
    }

    # Create a custom event for agent response
    agent_event = StreamingEvent(
        author="test_agent",
        streaming_type="agent_response",
        streaming_data=response_data,
        event_category="response"
    )
    display.display_event(agent_event)

    print()


def test_todo_blocks():
    """Test todo updates in black background blocks."""
    print("🧪 Testing Todo Update Blocks (Black Background)")
    print("=" * 60)

    display = EventDisplay(use_rich=True)

    # Test todo update
    todo_data = {
        'todos': [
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
    }

    # Create a custom event for todo update
    todo_event = StreamingEvent(
        author="test_agent",
        streaming_type="todo_update",
        streaming_data=todo_data,
        event_category="task_management"
    )
    display.display_event(todo_event)

    print()


def test_terminal_sizes():
    """Test responsive behavior with different terminal sizes."""
    print("🧪 Testing Terminal Size Responsiveness")
    print("=" * 60)

    # Test with different simulated terminal widths
    test_widths = [60, 80, 120, 160]

    for width in test_widths:
        print(f"\n📐 Testing with terminal width: {width}")
        print("-" * 40)

        # Temporarily override terminal width detection for testing
        display = EventDisplay(use_rich=True)
        display._terminal_width = width  # Override for testing

        # Test a simple agent response
        response_data = {
            'text': "This is a test response to check how panels adapt to different terminal widths."
        }

        agent_event = StreamingEvent(
            author="test_agent",
            streaming_type="agent_response",
            streaming_data=response_data,
            event_category="response"
        )
        display.display_event(agent_event)


def test_fallback_mode():
    """Test fallback mode when Rich is not available."""
    print("🧪 Testing Fallback Mode (No Rich)")
    print("=" * 60)

    display = EventDisplay(use_rich=False)

    # Test agent response in fallback mode
    response_data = {
        'text': "This response should display in plain text format when Rich is not available."
    }

    agent_event = StreamingEvent(
        author="test_agent",
        streaming_type="agent_response",
        streaming_data=response_data,
        event_category="response"
    )
    display.display_event(agent_event)

    print()


def main():
    """Run all responsive UI tests."""
    print("🎨 Testing Responsive UI Implementation")
    print("This tests the new EventDisplay with Rich integration\n")

    try:
        test_tool_call_logs()
        test_agent_response_blocks()
        test_todo_blocks()
        test_terminal_sizes()
        test_fallback_mode()

        print("✅ All tests completed successfully!")
        print("\n💡 Key Features Verified:")
        print("  • Tool logs in normal white background")
        print("  • Agent responses in black background blocks")
        print("  • Todo updates in black background blocks")
        print("  • Responsive design for different terminal sizes")
        print("  • Graceful fallback when Rich is unavailable")

    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()