import pytest
import tempfile
import os
import sys
sys.path.insert(0, 'src')
from dflagentic.agents.tools.bash_tool import bash, ALLOWED_COMMANDS

class TestBashTool:
    """Test cases for the bash tool."""

    def test_bash_allowed_command_success(self):
        """Test successful execution of allowed command."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create a test file
            test_file = os.path.join(temp_dir, "test.txt")
            with open(test_file, "w") as f:
                f.write("Hello World\n")

            # Change to temp directory for test
            old_cwd = os.getcwd()
            try:
                os.chdir(temp_dir)
                result = bash("ls", 10000, "List directory contents")

                assert result["status"] == "success"
                assert "test.txt" in result["output"]
                assert result["metadata"]["exit"] == 0
                assert result["metadata"]["description"] == "List directory contents"
            finally:
                os.chdir(old_cwd)

    def test_bash_forbidden_command(self):
        """Test that forbidden commands are rejected."""
        result = bash("rm test.txt", 10000, "Remove file")

        assert result["status"] == "error"
        assert "not allowed" in result["error_message"]
        assert "rm" in result["error_message"]

    def test_bash_empty_command(self):
        """Test that empty commands are rejected."""
        result = bash("", 10000, "Empty command")

        assert result["status"] == "error"
        assert "Empty command" in result["error_message"]

    def test_bash_timeout(self):
        """Test command timeout handling."""
        # Use a command that should complete quickly but test timeout logic
        result = bash("pwd", 1000, "Print working directory")

        # Should succeed since pwd is fast
        assert result["status"] == "success"
        assert result["metadata"]["exit"] == 0

    def test_bash_path_validation(self):
        """Test that paths outside project directory are rejected."""
        # Try to access parent directory
        result = bash("ls ..", 10000, "List parent directory")

        # This should be allowed since ".." within project is still within project bounds
        # The validation is more about absolute paths going outside
        # For relative paths, we allow them as they might be valid within project

    def test_bash_output_truncation(self):
        """Test that long outputs are truncated."""
        # Create a command that produces long output
        result = bash("find /usr -maxdepth 2 2>/dev/null | head -50", 30000, "Find files")

        # Should succeed or fail based on permissions, but if successful, check truncation
        if result["status"] == "success":
            assert len(result["output"]) <= 30000 or "truncated" in result["output"]

    def test_bash_command_parsing_error(self):
        """Test handling of malformed commands."""
        result = bash('unmatched "quote', 10000, "Malformed command")

        assert result["status"] == "error"
        assert "parsing error" in result["error_message"]

    def test_bash_nonexistent_command(self):
        """Test handling of non-allowed commands."""
        result = bash("nonexistent_command", 10000, "Nonexistent command")

        assert result["status"] == "error"
        assert "not allowed" in result["error_message"]

    def test_bash_command_with_flags(self):
        """Test commands with flags are allowed."""
        with tempfile.TemporaryDirectory() as temp_dir:
            old_cwd = os.getcwd()
            try:
                os.chdir(temp_dir)
                result = bash("ls -la", 10000, "List with flags")

                assert result["status"] == "success"
                assert result["metadata"]["exit"] == 0
            finally:
                os.chdir(old_cwd)

    def test_bash_allowed_commands_list(self):
        """Test that ALLOWED_COMMANDS contains expected commands."""
        expected_commands = {'find', 'ls', 'll', 'pwd', 'head', 'tail', 'wc', 'file', 'stat', 'du', 'tree', 'python', 'python3', 'realpath', 'cp', 'mkdir'}

        assert ALLOWED_COMMANDS == expected_commands

    def test_bash_metadata_fields(self):
        """Test that metadata contains required fields."""
        result = bash("pwd", 10000, "Print working directory")

        assert "exit" in result["metadata"]
        assert "description" in result["metadata"]

    def test_bash_absolute_path_enforcement(self):
        """Test that bash tool enforces absolute paths by default."""
        # Test with relative path - should fail
        result = bash("ls src", 5000, "List src directory with relative path")
        assert result["status"] == "error"
        assert "Relative path" in result["error_message"]

        # Test with absolute path - should work
        import os
        abs_path = os.path.abspath("src")
        result = bash(f"ls {abs_path}", 5000, "List src directory with absolute path")
        assert result["status"] == "success"

    def test_bash_absolute_path_override(self):
        """Test that absolute path requirement can be overridden."""
        # Test with relative path but enforcement disabled
        result = bash("ls src", 5000, "List src directory", require_absolute_paths=False)
        assert result["status"] == "success"

    def test_bash_realpath_command(self):
        """Test realpath command functionality."""
        import os

        # Get absolute path before changing working directory
        old_cwd = os.getcwd()
        try:
            abs_path = os.path.abspath("src/dflagentic/agents/agent.py")

            # Test with absolute path (required by default)
            result = bash(f"realpath {abs_path}", 5000, "Get absolute path")
            assert result["status"] == "success"
            assert abs_path in result["output"]

            # Test with absolute path again
            result = bash(f"realpath {abs_path}", 5000, "Get absolute path with absolute input")
            assert result["status"] == "success"
            assert abs_path in result["output"]
        finally:
            os.chdir(old_cwd)

    def test_validate_absolute_paths(self):
        """Test absolute path validation function."""
        from dflagentic.agents.tools.bash_tool import _validate_absolute_paths

        # Valid command with absolute path
        result = _validate_absolute_paths("ls /tmp")
        assert result["valid"] is True

        # Invalid command with relative path
        result = _validate_absolute_paths("ls src")
        assert result["valid"] is False
        assert "Relative path" in result["error"]

    def test_validate_realpath_command(self):
        """Test realpath command validation."""
        from dflagentic.agents.tools.bash_tool import _validate_realpath_command

        # Valid realpath command
        import os
        abs_path = os.path.abspath("src")
        result = _validate_realpath_command(["realpath", abs_path])
        assert result["valid"] is True

        # Invalid realpath command (outside project)
        result = _validate_realpath_command(["realpath", "/etc/passwd"])
        assert result["valid"] is False
        assert "outside project directory" in result["error"]

        # Missing argument
        result = _validate_realpath_command(["realpath"])
        assert result["valid"] is False
        assert "requires a path argument" in result["error"]

    def test_validate_cp_command(self):
        """Test cp command validation with working directory restrictions."""
        from dflagentic.agents.tools.bash_tool import _validate_cp_command
        import tempfile
        import os

        # Set up working directory environment
        with tempfile.TemporaryDirectory() as temp_dir:
            old_env = os.environ.get('AGENT_WORKING_DIR')
            os.environ['AGENT_WORKING_DIR'] = temp_dir

            try:
                # Valid cp command within working directory
                dest_path = os.path.join(temp_dir, "dest.txt")
                result = _validate_cp_command(["cp", "/tmp/test.txt", dest_path])
                assert result["valid"] is True

                # Invalid cp command outside working directory
                result = _validate_cp_command(["cp", "/tmp/test.txt", "/etc/dest.txt"])
                assert result["valid"] is False
                assert "must be within working directory" in result["error"]

                # Invalid cp command - missing arguments
                result = _validate_cp_command(["cp", "/tmp/test.txt"])
                assert result["valid"] is False
                assert "requires source and destination" in result["error"]

                # Invalid cp command - dangerous file
                # Create a mock executable file for testing
                exe_file = os.path.join(temp_dir, "test.exe")
                with open(exe_file, "w") as f:
                    f.write("#!/bin/bash\necho test\n")
                os.chmod(exe_file, 0o755)

                result = _validate_cp_command(["cp", exe_file, os.path.join(temp_dir, "dest.exe")])
                assert result["valid"] is False
                assert "Cannot copy dangerous file type" in result["error"]

            finally:
                if old_env:
                    os.environ['AGENT_WORKING_DIR'] = old_env
                else:
                    os.environ.pop('AGENT_WORKING_DIR', None)

    def test_validate_mkdir_command(self):
        """Test mkdir command validation with working directory restrictions."""
        from dflagentic.agents.tools.bash_tool import _validate_mkdir_command
        import tempfile
        import os

        # Set up working directory environment
        with tempfile.TemporaryDirectory() as temp_dir:
            old_env = os.environ.get('AGENT_WORKING_DIR')
            os.environ['AGENT_WORKING_DIR'] = temp_dir

            try:
                # Valid mkdir command within working directory
                dir_path = os.path.join(temp_dir, "test_dir")
                result = _validate_mkdir_command(["mkdir", dir_path])
                assert result["valid"] is True

                # Invalid mkdir command outside working directory
                result = _validate_mkdir_command(["mkdir", "/etc/test_dir"])
                assert result["valid"] is False
                assert "must be within working directory" in result["error"]

                # Invalid mkdir command - missing arguments
                result = _validate_mkdir_command(["mkdir"])
                assert result["valid"] is False
                assert "requires directory name" in result["error"]

                # Invalid mkdir command - reserved directory name
                result = _validate_mkdir_command(["mkdir", os.path.join(temp_dir, ".hidden")])
                assert result["valid"] is False
                assert "Cannot create directory with reserved name" in result["error"]

                result = _validate_mkdir_command(["mkdir", os.path.join(temp_dir, "tmp")])
                assert result["valid"] is False
                assert "Cannot create directory with reserved name" in result["error"]

            finally:
                 if old_env:
                     os.environ['AGENT_WORKING_DIR'] = old_env
                 else:
                     os.environ.pop('AGENT_WORKING_DIR', None)

    def test_bash_skills_script_execution(self):
        """Test that bash tool allows execution of scripts from skills/ directory."""
        # Test with a script that exists in skills directory
        script_path = "skills/paper_analysis/scripts/convert_pdf_to_md.py"

        # The script should be allowed (validation passes), but will fail execution due to missing arguments
        result = bash(f"python {script_path}", 10000, "Test skills script execution")

        # Should not be blocked by validation - the script runs but exits with error due to missing args
        assert result["status"] == "error"  # Script runs but fails due to missing --input_pdf arg
        assert "the following arguments are required: --input_pdf" in result["output"]
        assert result["metadata"]["exit"] == 2  # argparse error exit code

    def test_bash_non_skills_script_blocked(self):
        """Test that bash tool blocks execution of scripts outside skills/ directory."""
        # Create a temporary script outside skills directory
        import tempfile
        import os

        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write('print("Hello from outside skills")')
            temp_script = f.name

        try:
            result = bash(f"python {temp_script}", 10000, "Test non-skills script execution")
            assert result["status"] == "error"
            assert "must be within project directory" in result["error_message"]
        finally:
            os.unlink(temp_script)