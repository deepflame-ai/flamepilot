#!/usr/bin/env python3
"""
Test script to simulate CLI streaming behavior and verify fixes.
"""
import asyncio
import sys
import os

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(os.getcwd()), 'src'))

# Load environment
from dotenv import load_dotenv
load_dotenv()

# CLI and agent imports
from src.cli.cli import OpenFOAMCLI

async def test_cli_streaming():
    """Test CLI with streaming enabled."""
    print("🧪 Testing CLI Streaming Behavior")
    print("=" * 50)

    # Create CLI with streaming enabled
    cli = OpenFOAMCLI(streaming_enabled=True)

    # Initialize session
    await cli.initialize_session()

    # Test query that should trigger delegation and tool calls
    test_query = "I need help with OpenFOAM code analysis."

    print(f"Query: {test_query}")
    print("CLI Response:")
    print("-" * 30)

    # Process the query (this will show streaming output)
    response = await cli.handle_agent_query(test_query)

    print("-" * 30)
    print(f"Final response length: {len(response)} characters")

    # Check for issues
    issues = []

    # Check for duplicate iterations
    iteration_count = response.count("[ITERATION")
    if iteration_count > 1:
        issues.append(f"❌ Found {iteration_count} [ITERATION] markers (should be 1)")

    # Check for incomplete tool calls
    tool_starts = response.count("🔧 [TOOL]")
    tool_completes = response.count("✅ Completed in")
    if tool_starts != tool_completes:
        issues.append(f"❌ Tool calls: {tool_starts} starts, {tool_completes} completions")

    if not issues:
        print("✅ No streaming issues detected!")
    else:
        print("❌ Issues found:")
        for issue in issues:
            print(f"   {issue}")

if __name__ == "__main__":
    asyncio.run(test_cli_streaming())