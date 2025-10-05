#!/usr/bin/env python3
"""
Test script for tool call streaming functionality.
"""
import asyncio
import sys
import os

# Add src directory to path
sys.path.insert(0, os.path.join(os.getcwd(), 'src'))

# Load environment
from dotenv import load_dotenv
load_dotenv()

# Agent-related imports
from google.adk.runners import Runner
from cli.agent_integration import call_agent_async_streaming, get_session_service
from agents.agent import root_agent

# Constants
APP_NAME = "DeepFlame Agent CLI"
USER_ID = "test_user"
session_id = "test_tool_streaming_session"

async def test_tool_streaming():
    """Test tool call streaming with a query that should trigger tools."""
    print("🔧 Testing Tool Call Streaming")
    print("=" * 50)

    session_service = get_session_service()
    await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=session_id,
    )

    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service,
    )

    # Query that should trigger knowledge search
    query = "What are the basic principles of CFD?"
    print(f"Query: {query}")
    print("Streaming events:")

    event_count = 0
    tool_calls_seen = 0
    final_response = None

    async for event in call_agent_async_streaming(runner, USER_ID, session_id, query):
        event_count += 1
        print(f"Event {event_count}: {event['type']}")

        if event['type'] == 'tool_call_start':
            tool_name = event['data']['tool_name']
            args = event['data'].get('tool_args', {})
            complexity = event['data'].get('estimated_complexity', 'unknown')
            print(f"  → Tool: {tool_name}")
            print(f"  → Args: {args}")
            print(f"  → Complexity: {complexity}")
            tool_calls_seen += 1

        elif event['type'] == 'tool_call_complete':
            tool_name = event['data']['tool_name']
            status = event['data']['status']
            execution_time = event['data']['execution_time']
            result_summary = event['data']['result_summary']
            print(f"  → Completed: {tool_name} ({execution_time:.2f}s)")
            print(f"  → Status: {status}")
            if result_summary:
                print(f"  → Result: {result_summary[:100]}...")

        elif event['type'] == 'final_response':
            final_response = event['data']['text']
            print(f"  → Final Response: {final_response[:150]}...")
            break

        elif event['type'] == 'error':
            print(f"  → Error: {event['data']['message']}")

    print(f"\n📊 Summary:")
    print(f"  Total events: {event_count}")
    print(f"  Tool calls observed: {tool_calls_seen}")
    print(f"  Final response received: {'Yes' if final_response else 'No'}")

if __name__ == "__main__":
    asyncio.run(test_tool_streaming())