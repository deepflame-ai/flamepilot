# DeepFlame Agentic System

> **Inspired by [opencode](https://github.com/sst/opencode)** - This project builds upon the excellent foundation and concepts from the opencode project, adapting them specifically for CFD workflows.

An agentic system for combustion CFD simulations using DeepFlame and OpenFOAM, featuring an interactive CLI with direct tool access for CFD workflows.

## Features

- **Agentic Architecture**: Unified agent with direct access to specialized tools for CFD tasks
- **Interactive CLI**: Command-line interface with session management and streaming responses
- **Google ADK Integration**: Full integration with Google Agent Development Kit for advanced agent capabilities
- **Event-based Streaming System**: Real-time streaming responses with Google ADK Event inheritance for enhanced content handling
- **Schema-compliant Tool System**: All tools validated for Google AI schema requirements with proper parameter handling
- **Skills Foundation**: Claude Skills-inspired system for CFD workflow guidance (future capability)
- **Dynamic Agent Discovery**: AGENT_REGISTRY system for automatic agent registration and loading
- **Modular Architecture**: Organized into core/, config/, types/ packages for better separation of concerns
- **Comprehensive Test Suite**: Organized test structure with unit, integration, and end-to-end testing
- **Secure Tool System**: Sandboxed tools for file operations, search, and task management
- **Extensible Design**: Easy to add new tools following established patterns

## Installation

```bash
pip install -e .
```

## Configuration

### Model Configuration
The system uses **deepseek/deepseek-chat** via LiteLlm for the agent model. Configuration is managed through `config.yaml`:

```yaml
model:
  provider: deepseek  # Model provider
  name: deepseek-chat  # Model name

openfoam:
  bins:  # List of OpenFOAM bin directories
    - /opt/openfoam7/bin
    - /opt/openfoam7/platforms/linux64GccDPInt32Opt/bin
  bashrc_path: /opt/openfoam7/etc/bashrc  # Path to OpenFOAM bashrc

deepflame:
  bins:  # List of DeepFlame bin directories
    - /home/xk/Software/1_Deepflame/dfv1.3_0102/deepflame-dev/platforms/linux64GccDPInt32Opt/bin
  bashrc_path: /home/xk/Software/1_Deepflame/dfv1.3_0102/deepflame-dev/bashrc  # Path to DeepFlame bashrc

tools:
  timeout: 120000  # Default timeout in milliseconds for tools
  require_absolute_paths: true  # Require absolute paths in bash commands

cli:
  streaming:
    enable_response_streaming: true  # Enable incremental response streaming
    chunk_display_delay: 0.0  # Delay between chunks in seconds (0 = immediate)
    enable_deduplication: true  # Enable deduplication of response chunks across iterations
    deduplication_method: hash  # Method for deduplication: 'hash' or 'exact'
```

### Environment Setup
- **OpenFOAM**: Configure bin directories and bashrc path in `config.yaml`
- **DeepFlame**: Configure bin directories and bashrc path for combustion simulations
- **Absolute Paths**: Required for security and reliability in CFD operations
- **Timeout Settings**: Default 120000ms (2 minutes) for tool operations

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
- **deepflame_agent** (default): Main coordination agent for CFD workflows

## Development

### Testing
```bash
pytest
```

### Development Workflow
- **Todo System**: Use `todowrite` and `todoread` tools for managing complex multi-step tasks
- **Test-Driven Development**: Comprehensive test coverage with unit, integration, and e2e tests
- **Code Quality**: Automated validation and schema compliance checks
- **Event System**: Leverage Google ADK Event inheritance for robust content handling

### Code Style
- Follow PEP 8 guidelines
- Use type hints for all functions
- Google-style docstrings
- 4-space indentation, 88 char line length

## Project Structure

```
src/
├── agents/                 # Agent definitions and specialized CFD tools
│   ├── agent.py           # Agent configuration and registry
│   ├── prompt.py          # Agent instructions and prompts
│   └── tools/             # Tool implementations for CFD workflows
├── cli/                   # Command-line interface system
│   ├── agent_integration.py  # Agent integration and streaming events
│   ├── cli.py            # Main CLI application
│   ├── cli_utils.py       # CLI utilities and helpers
│   ├── command_handlers.py # Command processing and routing
│   ├── file_manager.py    # File operations and context management
│   └── session_manager.py # Session persistence and management
├── core/                  # Core system components
│   ├── message/           # Message processing and formatting
│   ├── provider/          # Model provider integrations
│   ├── session/           # Session handling and types
│   ├── streaming/         # Real-time streaming functionality
│   └── tool/              # Tool execution and registry system
├── config/                # Configuration management
│   ├── __init__.py
│   └── loader.py          # Configuration loading utilities
├── types/                 # Type definitions and interfaces
│   ├── __init__.py
│   └── common.py          # Common type definitions
└── config.py              # Main configuration module
tests/                     # Comprehensive test suite
├── unit/                  # Individual component tests
│   ├── tools/            # Tool-specific unit tests
│   ├── agents/           # Agent-specific unit tests
│   ├── core/             # Core component tests
│   └── config/           # Configuration tests
├── integration/           # Component interaction tests
│   ├── streaming/        # Streaming functionality tests
│   ├── cli/              # CLI integration tests
│   └── tools/            # Tool integration tests
├── e2e/                   # End-to-end workflow tests
└── fixtures/             # Test fixtures and utilities
```
src/
├── agents/                 # Agentic system core
│   ├── agent.py           # Agent configuration
│   ├── prompt.py          # Agent instructions
│   └── tools/             # Tool implementations
├── cli/                   # Command-line interface
│   ├── agent_integration.py  # Agent integration and streaming events
│   ├── cli.py            # Main CLI application
│   ├── cli_utils.py      # CLI utilities
│   ├── command_handlers.py # Command processing
│   ├── file_manager.py   # File operations
│   ├── session_manager.py # Session management
│   └── ...               # Additional CLI components
├── config.py             # Configuration management
tests/                    # Test suite organized by scope
├── unit/                 # Individual component tests
│   ├── tools/            # Tool-specific unit tests
│   ├── agents/           # Agent-specific unit tests
│   └── config/           # Configuration tests
├── integration/          # Component interaction tests
│   ├── streaming/        # Streaming functionality tests
│   ├── cli/              # CLI integration tests
│   └── tools/            # Tool integration tests
├── e2e/                  # End-to-end workflow tests
└── fixtures/             # Test fixtures and utilities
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

## Recent Enhancements

### Agent Registry System
- **Dynamic Agent Discovery**: AGENT_REGISTRY enables centralized agent management and automatic registration
- **Circular Import Resolution**: Registry-based loading eliminates CLI/agent integration dependencies
- **Extensible Architecture**: Foundation for seamless addition of new agents and capabilities

### Skills Foundation Exploration
- **Claude Skills Integration**: Conceptual foundation for progressive disclosure architecture in CFD workflows
- **Domain Expertise Packaging**: Framework for modular capabilities specialized for combustion modeling
- **Future Workflow Specialization**: Architecture designed for on-demand skill loading and context management

### Modular Architecture Restructuring
- **Package Reorganization**: Code structured into core/, config/, types/ packages for better separation of concerns
- **Enhanced Maintainability**: Logical component organization with clear responsibilities
- **Scalable Design**: Foundation for future feature additions and system extensions

### StreamingEvent System
- **Google ADK Event Inheritance**: StreamingEvent now inherits from Google ADK Event class for proper content structure
- **Automatic Field Copying**: `from_event()` method enables seamless Event object conversion
- **Dynamic Author Assignment**: Agent names extracted automatically from runner context
- **Enhanced Content Handling**: Leverages Event's structured content system for better text and multimedia support

### Directory Reorganization
- **Clean Test Structure**: Tests organized into logical subdirectories (unit/, integration/, e2e/)
- **Improved Maintainability**: Better separation of concerns and easier test discovery
- **Comprehensive Coverage**: All components tested with appropriate test types

### Schema Compliance
- **Google AI Validation**: All tool functions comply with Google AI schema requirements
- **Parameter Validation**: Explicit parameter handling without prohibited default values
- **Robust Error Handling**: Enhanced validation and error reporting throughout the system

## Project Status

This is a mature, actively developed agentic system with comprehensive testing, full Google ADK integration, and extensive CFD tool support. The system features a modular architecture with skills foundation exploration and dynamic agent discovery. Currently focused on CLI simplification while building toward skills-based CFD workflow specialization.

See [AGENTS.md](AGENTS.md) for detailed tool documentation and development guidelines.