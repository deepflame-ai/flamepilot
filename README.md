# DeepFlame Agentic System

An agentic system for combustion CFD simulations using OpenFOAM, featuring an interactive CLI with direct tool access for CFD workflows.

## Features

- **Agentic Architecture**: Unified agent with direct access to specialized tools for CFD tasks
- **Interactive CLI**: Command-line interface with session management and streaming responses
- **Secure Tool System**: Sandboxed tools for file operations, search, and task management
- **Extensible Design**: Easy to add new tools following established patterns

## Installation

```bash
pip install -e .
```

## Usage

### CLI
```bash
df-agent
```

### Available Commands
- `/help`: Show available commands
- `/use <agent>`: Switch between agents
- `/session <name>`: Switch sessions
- `exit` or `quit`: Exit the CLI

### Agent
- **openfoam_agent** (default): Main coordination agent for CFD workflows

## Development

### Testing
```bash
pytest
```

### Code Style
- Follow PEP 8 guidelines
- Use type hints for all functions
- Google-style docstrings
- 4-space indentation, 88 char line length

## Project Structure

```
src/
├── agents/                 # Agentic system core
│   ├── agent.py           # Agent configuration
│   ├── prompt.py          # Agent instructions
│   └── tools/             # Tool implementations
└── cli/                   # Command-line interface
    ├── cli.py            # Main CLI application
    └── ...               # CLI components
```

## Tools

### Core Tools
- **read**: Secure file reading with pagination and security validation
- **grep**: Fast regex search across codebase with file filtering
- **glob**: Fast file pattern matching with glob patterns
- **edit**: File editing with search and replace operations
- **list**: Directory listing with glob pattern filtering
- **todowrite/todoread**: Task management for complex workflows

### CFD Tools
- **openfoam_bash**: Execute OpenFOAM utilities with proper environment
- **deepflame_bash**: Execute DeepFlame utilities with proper environment
- **list_openfoam_utils**: Discover available OpenFOAM utilities
- **list_deepflame_utils**: Discover available DeepFlame utilities

See [AGENTS.md](AGENTS.md) for detailed tool documentation and development guidelines.