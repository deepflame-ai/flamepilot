#!/usr/bin/env python3
"""Quick validation script for critical functionality."""

import sys
from pathlib import Path

# Add src to path for imports
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))


def test_agent_import():
    """Test agent imports without errors."""
    try:
        from agents.agent import root_agent
        assert root_agent.name == "openfoam_agent", f"Expected agent name 'openfoam_agent', got {root_agent.name}"
        assert len(root_agent.tools) == 5, f"Expected 5 tools, got {len(root_agent.tools)}"
        print("✅ Agent import test passed")
        return True
    except Exception as e:
        print(f"❌ Agent import test failed: {e}")
        return False


def test_cli_import():
    """Test CLI imports without errors."""
    try:
        from cli.cli import OpenFOAMCLI
        print("✅ CLI import test passed")
        return True
    except Exception as e:
        print(f"❌ CLI import test failed: {e}")
        return False


def test_tools():
    """Test basic tool functionality."""
    try:
        from agents.tools.read_tool import read
        result = read("README.md")
        assert isinstance(result, dict), "Read should return dict"
        assert "status" in result, "Result should have status"

        from agents.tools.glob_tool import glob
        result = glob("*.md")
        assert isinstance(result, dict), "Glob should return dict"

        from agents.tools.grep_tool import grep
        result = grep("agent", include="*.md")
        assert isinstance(result, dict), "Grep should return dict"

        print("✅ Tools test passed")
        return True
    except Exception as e:
        print(f"❌ Tools test failed: {e}")
        return False


if __name__ == "__main__":
    print("Running basic validation tests...")
    print("=" * 40)

    results = []
    results.append(test_agent_import())
    results.append(test_cli_import())
    results.append(test_tools())

    print("=" * 40)
    if all(results):
        print("🎉 All basic tests passed!")
        sys.exit(0)
    else:
        print(f"⚠️ {len(results) - sum(results)} test(s) failed")
        sys.exit(1)