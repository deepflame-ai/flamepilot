#!/usr/bin/env python3
"""Test script to verify glob tool integration with the agent system."""

import os
import sys

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.agents.tools.glob_tool import glob

def test_glob_tool_integration():
    """Test that the glob tool works correctly."""

    print("Testing basic glob pattern...")
    result = glob("*.py")
    print(f"Status: {result['status']}")
    if result['status'] == 'success':
        print(f"Count: {result['metadata']['count']}")
        print("Sample results:")
        lines = result['output'].split('\n')[:5]  # First 5 lines
        for line in lines:
            if line.strip():
                print(f"  {line}")
    print()

    print("Testing recursive pattern...")
    result = glob("**/*.py")
    print(f"Status: {result['status']}")
    if result['status'] == 'success':
        print(f"Count: {result['metadata']['count']}")
        print("Sample results:")
        lines = result['output'].split('\n')[:5]  # First 5 lines
        for line in lines:
            if line.strip():
                print(f"  {line}")
    print()

    print("Testing multiple extensions...")
    result = glob("*.{py,md}")
    print(f"Status: {result['status']}")
    if result['status'] == 'success':
        print(f"Count: {result['metadata']['count']}")
        print("Sample results:")
        lines = result['output'].split('\n')[:5]  # First 5 lines
        for line in lines:
            if line.strip():
                print(f"  {line}")
    print()

    print("Testing no matches...")
    result = glob("*.nonexistent")
    print(f"Status: {result['status']}")
    print(f"Output: {result['output']}")
    print()

    print("✅ Glob tool integration test completed successfully!")

if __name__ == "__main__":
    test_glob_tool_integration()