#!/usr/bin/env python3
"""
Debug script for testing agent calling logic in DeepFlame CFD Agent System.
Extracts the main agent interaction code for isolated debugging and testing.
"""
import logging

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(name)s - %(message)s'
)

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
from cli.agent_integration import call_agent_async, get_session_service
from agents.agent import root_agent

# Constants
APP_NAME = "DeepFlame Agent CLI"
USER_ID = "debug_user"
session_id = "debug_session_001"

async def setup_runner():
    """Setup session and runner for debugging."""
    session_service = get_session_service()
    new_session = await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=session_id,
    )
    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service,
    )
    return runner

async def test_agent_call(user_input: str):
    """Test agent call with given input."""
    print(f"Testing agent call with input: {user_input}")
    try:
        runner = await setup_runner()
        response = await call_agent_async(runner, USER_ID, session_id, user_input)
        print(f"Agent Response: {response}")
        return response
    except Exception as e:
        print(f"Error: {e}")
        return None

async def main():
    """Main debug function."""
    print("DeepFlame Agent Debug Script")
    print("=" * 40)

    # Test cases
    test_inputs = [
        "Hello, what can you help me with?",
        "I need help with OpenFOAM code analysis.",
        "What is CFD?",
        "How do I set up a simulation?",
    ]

    for i, test_input in enumerate(test_inputs, 1):
        print(f"\n--- Test {i} ---")
        await test_agent_call(test_input)
        print()

if __name__ == "__main__":
    asyncio.run(main())