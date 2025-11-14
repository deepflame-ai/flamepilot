"""
Unit tests for tutorial search functionality using OpenFOAM tools.
Tests the ability to locate and analyze tutorial cases based on user queries.
"""

import pytest
from dflagentic.agents.tools.list_tool import list
from dflagentic.agents.tools.grep_tool import grep


class TestTutorialSearch:
    """Test tutorial search and analysis functionality."""

    @pytest.mark.skipif(
        not pytest.importorskip("pathlib", reason="Path operations required"),
        reason="Test requires file system access"
    )
    def test_oblique_shock_case_search(self):
        """Test searching for obliqueShock case in rhoCentralFoam tutorials."""
        # This test requires OpenFOAM to be installed at /opt/openfoam10
        # Skip if not available
        import pathlib
        tutorials_path = pathlib.Path("/opt/openfoam10/tutorials")
        if not tutorials_path.exists():
            pytest.skip("OpenFOAM tutorials not found at /opt/openfoam10/tutorials")

        rho_path = tutorials_path / "compressible" / "rhoCentralFoam"

        # Step 1: List rhoCentralFoam cases
        result = list(str(rho_path), [])
        assert result["status"] == "success"

        # Parse case names from output
        output_lines = result["output"].split('\n')
        case_names = []
        for line in output_lines[1:]:  # Skip root path
            line = line.strip()
            if line and not line.startswith(' ') and line.endswith('/'):
                case_name = line.rstrip('/')
                if case_name and case_name not in ['constant', 'system', '0', '0.orig']:
                    case_names.append(case_name)

        # Verify obliqueShock is found
        assert "obliqueShock" in case_names

        # Step 2: Verify case structure
        case_path = rho_path / "obliqueShock"
        case_result = list(str(case_path), [])
        assert case_result["status"] == "success"

        # Parse directory structure
        output_lines = case_result["output"].split('\n')
        found_dirs = []
        for line in output_lines[1:]:
            line = line.strip()
            if line and line.endswith('/'):
                found_dirs.append(line)

        required_dirs = ["0/", "constant/", "system/"]
        for required_dir in required_dirs:
            assert any(required_dir == found_dir for found_dir in found_dirs)

        # Step 3: Verify solver
        system_path = case_path / "system"
        solver_result = grep("application.*rhoCentralFoam", str(system_path), "controlDict", False)
        assert solver_result["status"] == "success"
        assert solver_result["metadata"]["matches"] > 0

        # Step 4: Check mesh dimensions (2D)
        mesh_result = grep(r"\(60 30 1\)", str(system_path), "blockMeshDict", False)
        assert mesh_result["status"] == "success"
        assert mesh_result["metadata"]["matches"] > 0

        # Step 5: Check turbulence model (laminar)
        constant_path = case_path / "constant"
        turb_result = grep("simulationType", str(constant_path), "momentumTransport", False)
        assert turb_result["status"] == "success"
        assert turb_result["metadata"]["matches"] > 0
        assert "laminar" in turb_result["output"]

    def test_tutorial_search_tools_integration(self):
        """Test that tutorial search tools work together properly."""
        # Test basic tool integration without external dependencies

        # Mock a simple directory structure
        import tempfile
        import os

        with tempfile.TemporaryDirectory() as temp_dir:
            # Create mock tutorial structure
            tutorials_dir = os.path.join(temp_dir, "tutorials")
            compressible_dir = os.path.join(tutorials_dir, "compressible")
            rho_dir = os.path.join(compressible_dir, "rhoCentralFoam")
            case_dir = os.path.join(rho_dir, "testCase")

            os.makedirs(os.path.join(case_dir, "system"))
            os.makedirs(os.path.join(case_dir, "constant"))
            os.makedirs(os.path.join(case_dir, "0"))

            # Create mock controlDict
            control_dict_path = os.path.join(case_dir, "system", "controlDict")
            with open(control_dict_path, 'w') as f:
                f.write("application     rhoCentralFoam;\n")

            # Test listing
            result = list(rho_dir, [])
            assert result["status"] == "success"
            assert "testCase/" in result["output"]

            # Test grep
            grep_result = grep("rhoCentralFoam", os.path.join(case_dir, "system"), "controlDict", False)
            assert grep_result["status"] == "success"
            assert grep_result["metadata"]["matches"] > 0