# Agent Guidelines for DeepFlame CFD Agent System

## Build/Test Commands
- Install in development mode: `pip install -e .`
- Run CLI: `df-agent` (after installation)
- Run tests: `pytest` (single test: `pytest tests/test_file.py::test_function`)
- No linting tools configured - follow PEP 8 style guidelines

## Code Style Guidelines
- **Imports**: Group imports: standard lib, third-party, local modules
- **Formatting**: 4-space indentation, max line length 88 chars
- **Types**: Use type hints for all function parameters and returns
- **Naming**: snake_case for functions/variables, PascalCase for classes
- **Error handling**: Return dicts with 'status' and 'error_message' keys
- **Docstrings**: Use Google-style docstrings with Args/Returns sections
- **Agent structure**: Follow existing pattern with model, name, description, instruction, tools

## Project Structure
- Unified agentic system with direct access to tools for CFD analysis and file operations
- Package located in `src/agents/`, CLI in `src/cli/`
- Tools defined as functions with typed parameters and dict returns
- Use LiteLlm model "deepseek/deepseek-chat" for the agent

## Key Conventions
- Keep functions simple unless composable/reusable
- Avoid unnecessary destructuring, else statements, try/except blocks
- Prefer single-word variable names where possible
- Avoid `Any` type, use specific types
- Agent instructions in separate prompt.py files
- Tool functions return status dicts, log execution with print statements
- **IMPORTANT**: Never use default parameter values in tool function signatures - Google AI schema validation prohibits defaults

## Tools

### Read Tool
The read tool provides secure file access for agents with the following features:

**Parameters:**
- `filePath` (str): Absolute or relative path to the file to read
- `offset` (int): Line number to start reading from (0-based)
- `limit` (int): Maximum number of lines to read
- `skip_headers` (bool): Skip OpenFOAM-style copyright headers if detected

**Security Features:**
- External path access: Allows access to files outside project directory (with warnings)
- Binary file detection: Automatically rejects binary/image files
- Content-based binary detection: Scans for null bytes and high non-printable character ratios

**Features:**
- Line number formatting: Cat -n style with 5-digit padding
- Long line truncation: Lines > 2000 chars are truncated with "..."
- Pagination: Shows "has_more" flag and continuation hints
- File suggestions: When file not found, suggests similar filenames in the same directory

**Usage Examples:**
```python
# Read entire file
result = read("src/agents/agent.py")

# Read specific lines
result = read("src/agents/agent.py", offset=10, limit=50, skip_headers=False)

# Handle errors
if result["status"] == "error":
    print(f"Error: {result['error_message']}")
else:
    print(result["output"])
```

**Best Practices:**
- Use absolute paths when possible for clarity
- Check `metadata["has_more"]` to determine if pagination is needed
- Use `offset` and `limit` for large files to avoid memory issues
- Handle file not found errors gracefully - suggestions are provided automatically

### Grep Tool
Fast content search tool that works with any codebase size using regex patterns.

**Parameters:**
- `pattern` (str): The regex pattern to search for in file contents
- `path` (str, optional): The directory to search in. Defaults to the current working directory.
- `include` (str, optional): File pattern to include in the search (e.g. "*.py", "*.{py,md}")

**Features:**
- Fast regex search using ripgrep (when available) or Python fallback
- Supports full regex syntax (e.g., "log.*Error", "function\s+\w+", etc.)
- File pattern filtering with include parameter
- Results sorted by file modification time (newest first)
- Result limiting (100 matches max) with truncation indicators
- External path support: Can search directories outside project (with warnings)
- Case-sensitive searches by default

**Usage Examples:**
```python
# Search for function definitions
result = grep("def \w+", include="*.py")

# Find import statements
result = grep("^import|^from", path="src/agents")

# Locate error handling
result = grep("except|catch|try:", include="*.py")

# Find configuration settings
result = grep("config|settings|parameters", include="*.yaml,*.json")

# Search with multiple file types
result = grep("TODO|FIXME", include="*.{py,js,ts}")
```

**Best Practices:**
- Use specific include patterns to limit search scope and improve performance
- For complex searches, consider using more specific paths
- Check `metadata["truncated"]` to see if results were limited
- Use regex anchors (^ and $) for line-start/end matching
- Escape special regex characters when searching for literal strings

### Glob Tool
Fast file pattern matching tool that works with any codebase size.

**Parameters:**
- `pattern` (str): The glob pattern to match files against
- `path` (str, optional): The directory to search in. If not specified, the current working directory will be used.

**Features:**
- Supports glob patterns like "**/*.js" or "src/**/*.ts"
- Returns matching file paths sorted by modification time
- Result limiting (100 files max) with truncation indicators
- External path support: Can search directories outside project (with warnings)
- Use this tool when you need to find files by name patterns
- When you are doing an open ended search that may require multiple rounds of globbing and grepping, use the Task tool instead

**Usage Examples:**
```python
# Find all Python files in the project
result = glob("**/*.py")

# Find configuration files
result = glob("*.{yaml,yml,json,toml}")

# Search specific directory
result = glob("*.py", path="src/agents")

# Find documentation files
result = glob("**/*.{md,txt}")
```

**Best Practices:**
- Use `**/` for recursive directory traversal
- Combine with specific extensions for targeted searches
- Check `metadata["truncated"]` to see if results were limited
- Use relative paths for better readability in results

### Edit Tool
File editing tool that performs exact string replacements in files.

**Parameters:**
- `filePath` (str): Absolute path to the file to modify
- `oldString` (str): The text to replace
- `newString` (str): The text to replace it with
- `replaceAll` (bool): Replace all occurrences (default: false)

**Features:**
- Exact string matching with context preservation
- Optional replace-all functionality
- File validation and error handling
- Preserves file permissions and encoding

**Usage Examples:**
```python
# Replace single occurrence
result = edit("src/agents/agent.py", "old_text", "new_text")

# Replace all occurrences
result = edit("config.py", "DEBUG", "PRODUCTION", replaceAll=True)
```

**Best Practices:**
- Use unique strings to avoid unintended replacements
- Test replacements on backup files first
- Use replaceAll carefully to avoid over-replacement

### List Tool
Directory listing tool with glob pattern filtering.

**Parameters:**
- `path` (str): Absolute path to the directory to list
- `ignore` (array): List of glob patterns to ignore

**Features:**
- Glob pattern filtering for selective listing
- Sorted results by name
- Directory vs file type indication
- Configurable ignore patterns

**Usage Examples:**
```python
# List all files in directory
result = list("/home/user/project")

# List Python files only
result = list("/home/user/project", ignore=["*.pyc", "__pycache__"])

# List with custom ignore patterns
result = list("/home/user/project", ignore=["*.log", "*.tmp", ".git"])
```

**Best Practices:**
- Use absolute paths for consistency
- Combine with ignore patterns to filter unwanted files
- Check result status for error handling

### OpenFOAM Bash Tool
Execute OpenFOAM utilities with proper environment sourcing.

**Parameters:**
- `command` (str): OpenFOAM utility command to execute
- `timeout` (int): Execution timeout in milliseconds
- `description` (str): Description of the command being executed

**Features:**
- Automatic OpenFOAM environment sourcing
- Timeout protection for long-running commands
- Proper working directory management
- Command execution logging

**Usage Examples:**
```python
# Run blockMesh
result = openfoam_bash("blockMesh", 30000, "Generate mesh from blockMeshDict")

# Run simpleFoam solver
result = openfoam_bash("simpleFoam", 300000, "Run steady-state solver")

# Check mesh quality
result = openfoam_bash("checkMesh", 10000, "Validate mesh quality")
```

**Best Practices:**
- Always specify reasonable timeouts
- Use descriptive command descriptions
- Verify utility availability before execution

### DeepFlame Bash Tool
Execute DeepFlame utilities with proper environment sourcing.

**Parameters:**
- `command` (str): DeepFlame utility command to execute
- `timeout` (int): Execution timeout in milliseconds
- `description` (str): Description of the command being executed

**Features:**
- Automatic OpenFOAM + DeepFlame environment sourcing
- Timeout protection for combustion simulations
- Proper working directory management
- Command execution logging

**Usage Examples:**
```python
# Run combustion solver
result = deepflame_bash("dfLowMachFoam", 600000, "Run combustion simulation")

# Run particle tracking
result = deepflame_bash("dfSprayFoam", 600000, "Run spray combustion simulation")
```

**Best Practices:**
- Use longer timeouts for simulation runs
- Monitor resource usage for large cases
- Validate case setup before execution

### List OpenFOAM Utils Tool
Discover available OpenFOAM utilities in configured directories.

**Parameters:**
None required.

**Features:**
- Automatic discovery of OpenFOAM installations
- Lists all available utilities and solvers
- Version detection and validation
- Path configuration awareness

**Usage Examples:**
```python
# Discover available utilities
result = list_openfoam_utils()

# Check for specific solver availability
if "simpleFoam" in result["utilities"]:
    print("simpleFoam is available")
```

**Best Practices:**
- Run before attempting utility execution
- Cache results for performance
- Use for dynamic workflow adaptation

### List DeepFlame Utils Tool
Discover available DeepFlame utilities in configured directories.

**Parameters:**
None required.

**Features:**
- Automatic discovery of DeepFlame installations
- Lists combustion-specific utilities and solvers
- Integration with OpenFOAM base
- Path configuration awareness

**Usage Examples:**
```python
# Discover available combustion utilities
result = list_deepflame_utils()

# Check for combustion solvers
if "dfLowMachFoam" in result["utilities"]:
    print("Combustion solver available")
```

**Best Practices:**
- Run before combustion simulations
- Verify OpenFOAM compatibility
- Use for workflow validation