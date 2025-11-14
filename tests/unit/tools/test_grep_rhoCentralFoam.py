#!/usr/bin/env python3
"""
Test script for grep tool: Search for rhoCentralFoam in OpenFOAM tutorials
"""

import sys
import os
sys.path.insert(0, 'src')

from dflagentic.agents.tools.grep_tool import grep

def test_grep_rhoCentralFoam():
    """Test grep tool searching for rhoCentralFoam in tutorials."""

    # Test parameters
    pattern = "rhoCentralFoam"
    search_path = "/opt/openfoam10/tutorials"
    include_pattern = "*"  # Search all files, or use "*.dict" for controlDict files only

    print(f"Searching for '{pattern}' in {search_path} (include: {include_pattern})")

    # Execute grep with required include parameter
    result = grep(pattern=pattern, path=search_path, include=include_pattern)

    # Analyze results
    if result["status"] == "success":
        match_count = result["metadata"]["matches"]
        print(f"Found {match_count} matches")

        if match_count > 0:
            print("Output preview:")
            print(result["output"][:500] + "..." if len(result["output"]) > 500 else result["output"])

        # Verify expected behavior - rhoCentralFoam should exist in OpenFOAM tutorials
        assert match_count > 0, "Should find at least one rhoCentralFoam reference"

        # Check that output contains controlDict references
        if 'controlDict' in result["output"]:
            print("✓ Found references in controlDict files")
        else:
            print("⚠ No controlDict references found in output")

    else:
        print(f"Grep failed: {result.get('error_message', 'Unknown error')}")
        return False

    return True

if __name__ == "__main__":
    success = test_grep_rhoCentralFoam()
    print(f"Test {'PASSED' if success else 'FAILED'}")
    sys.exit(0 if success else 1)