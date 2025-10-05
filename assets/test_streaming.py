#!/usr/bin/env python3
"""
Test script for streaming agent functionality.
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
session_id = "test_streaming_session"

async def test_streaming():
    """Test streaming functionality."""
    print("Testing streaming agent functionality...")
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

    query = "Hello, can you help me with OpenFOAM?"
    print(f"Query: {query}")
    print("Streaming response:")

    event_count = 0
    async for event in call_agent_async_streaming(runner, USER_ID, session_id, query):
        event_count += 1
        print(f"Event {event_count}: {event['type']}")

        if event['type'] == 'tool_call_start':
            print(f"  Tool Start: {event['data']['tool_name']}")
        elif event['type'] == 'tool_call_complete':
            print(f"  Tool Complete: {event['data']['tool_name']} ({event['data']['execution_time']:.2f}s)")
        elif event['type'] == 'final_response':
            print(f"  Final: {event['data']['text'][:100]}...")
            break
        elif event['type'] == 'error':
            print(f"  Error: {event['data']['message']}")
            break

    print(f"\nTotal events received: {event_count}")

if __name__ == "__main__":
    asyncio.run(test_streaming())