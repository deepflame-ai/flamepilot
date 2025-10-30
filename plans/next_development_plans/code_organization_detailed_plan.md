# Code Organization Restructuring - Detailed Phase 1 & 2 Plan

## Overview
This document provides detailed step-by-step implementation plans for Phase 1 (Core Architecture Refactoring) and Phase 2 (CLI Simplification) of the code organization restructuring. Each step includes specific tasks, testing plans, and validation criteria to ensure the restructuring doesn't break existing functionality.

## Phase 1: Core Architecture Refactoring - Detailed Steps

### Step 1.1: Create Modular Package Structure ✅
**Duration**: 2-3 days

**Detailed Tasks**:
1. Create directory structure: `src/core/`, `src/types/`, `src/config/`
2. Move existing `src/agents/` to maintain agent definitions
3. Create `__init__.py` files for all new packages
4. Update `pyproject.toml` with any new dependencies (pydantic, httpx)
5. Create placeholder files with basic imports

**Testing Plan**:
- ✅ **Import Test**: Run `python -c "import src.core; import src.types; import src.config"` - should not fail
- ✅ **Structure Test**: Run `find src/ -name "__init__.py" | wc -l` - should show expected count
- ✅ **Build Test**: Run `pip install -e .` - should complete without errors

### Step 1.2: Extract Session Processing Core ✅
**Duration**: 4-5 days

**Detailed Tasks**:
1. Create `src/core/session/processor.py` with agent calling logic from `agent_integration.py`
2. Create `src/core/session/manager.py` with session state management
3. Create `src/core/session/types.py` with session-related Pydantic models
4. Move `call_agent_async`, `call_agent_async_streaming` to processor
5. Extract `ToolProcessor` class to `src/core/tool/executor.py`
6. Update imports in affected files

**Testing Plan**:
- ✅ **Unit Test**: Create `tests/unit/core/test_session_processor.py` - test agent calling functions
- ✅ **Integration Test**: Create `tests/integration/test_session_processing.py` - test full session flow
- ✅ **Import Test**: Run `python -c "from src.core.session.processor import call_agent_async"` - should work
- ✅ **CLI Test**: Run `df-agent --help` - should still work (backward compatibility)

### Step 1.3: Implement Provider Abstraction ✅
**Duration**: 3-4 days

**Detailed Tasks**:
1. Create `src/core/provider/base.py` with abstract provider interface
2. Create `src/core/provider/registry.py` with provider registration system
3. Create `src/core/provider/models_dev.py` with Models.dev API client
4. Create `src/core/provider/openai.py` and `anthropic.py` with specific implementations
5. Move credential loading logic from `agent.py` to provider system

**Testing Plan**:
- ✅ **Unit Test**: `tests/unit/core/provider/test_registry.py` - test provider registration
- ✅ **API Test**: `tests/unit/core/provider/test_models_dev.py` - test Models.dev client (with mocks)
- ✅ **Integration Test**: `tests/integration/test_provider_loading.py` - test provider instantiation
- ✅ **Credential Test**: Verify existing credential loading still works

### Step 1.4: Create Tool Registry System ✅
**Duration**: 3-4 days

**Detailed Tasks**:
1. Create `src/core/tool/registry.py` with tool registration and discovery
2. Create `src/core/tool/executor.py` with tool execution logic (moved from Step 1.2)
3. Create `src/core/tool/types.py` with tool schemas and validation
4. Refactor existing tool functions to use registry pattern
5. Update tool imports throughout codebase

**Testing Plan**:
- ✅ **Unit Test**: `tests/unit/core/tool/test_registry.py` - test tool registration/discovery
- ✅ **Execution Test**: `tests/unit/core/tool/test_executor.py` - test tool execution with mocks
- ✅ **Integration Test**: `tests/integration/test_tool_system.py` - test full tool pipeline
- ✅ **Backward Compatibility**: Ensure existing tool calls still work

### Step 1.5: Message Processing Pipeline ✅
**Duration**: 2-3 days

**Detailed Tasks**:
1. Create `src/core/message/types.py` with message Pydantic models
2. Create `src/core/message/processor.py` with message parsing/validation
3. Create `src/core/message/formatter.py` with message formatting logic
4. Extract message processing from CLI and agent integration
5. Implement proper message validation

**Testing Plan**:
- ✅ **Unit Test**: `tests/unit/core/message/test_processor.py` - test message parsing
- ✅ **Validation Test**: `tests/unit/core/message/test_validation.py` - test schema validation
- ✅ **Format Test**: `tests/unit/core/message/test_formatter.py` - test message formatting
- ✅ **Integration Test**: Verify message flow in agent calls still works

### Step 1.6: Streaming Event System ✅
**Duration**: 2-3 days

**Detailed Tasks**:
1. Create `src/core/streaming/events.py` with event definitions and processing
2. Create `src/core/streaming/pipeline.py` with streaming pipeline management
3. Create `src/core/streaming/display.py` with event display logic
4. Move `StreamingEvent` class and display logic from `agent_integration.py`
5. Implement proper event validation and processing

**Testing Plan**:
- ✅ **Unit Test**: `tests/unit/core/streaming/test_events.py` - test event creation/validation
- ✅ **Pipeline Test**: `tests/unit/core/streaming/test_pipeline.py` - test event processing
- ✅ **Display Test**: `tests/unit/core/streaming/test_display.py` - test event formatting
- ✅ **Integration Test**: `tests/integration/test_streaming.py` - test full streaming flow
- ✅ **Import Updates**: All StreamingEvent imports updated throughout codebase

## Phase 3: Unified Model Provider System - Detailed Steps

### Overview
Implement a unified model provider system inspired by OpenCode's architecture, replacing the current LiteLLM-based approach with Models.dev API integration for 75+ providers, dynamic model discovery, and enhanced provider management.

### Step 3.1: Models.dev API Integration 🔄
**Duration**: 2-3 days

**Detailed Tasks**:
1. Create `src/core/provider/models_dev_client.py` with HTTP client for Models.dev API
2. Create `src/core/provider/models.py` with Pydantic schemas for Model/Provider data
3. Create `src/core/provider/cache.py` with 15-minute TTL caching system
4. Implement provider logo fetching from /logos/{provider}.svg
5. Add error handling, retry logic, and background cache warming

**Testing Plan**:
- ✅ **API Test**: `tests/unit/core/provider/test_models_dev_client.py` - test API calls with mocks
- ✅ **Cache Test**: `tests/unit/core/provider/test_cache.py` - test caching and invalidation
- ✅ **Schema Test**: `tests/unit/core/provider/test_models.py` - test Pydantic validation
- ✅ **Integration Test**: `tests/integration/test_models_dev_integration.py` - test full API flow

### Step 3.2: Provider Registry System 🔄
**Duration**: 2-3 days

**Detailed Tasks**:
1. Create `src/core/provider/registry.py` with provider registration/discovery
2. Create `src/core/provider/base.py` with abstract provider interface
3. Create `src/core/provider/loaders/` with specific provider implementations:
   - `anthropic.py` for Anthropic models
   - `openai.py` for OpenAI models
   - `deepseek.py` for DeepSeek models
   - `other.py` for custom providers
4. Create `src/core/provider/factory.py` with unified model instantiation
5. Move credential loading logic from `agent.py` to provider system

**Testing Plan**:
- ✅ **Registry Test**: `tests/unit/core/provider/test_registry.py` - test provider registration
- ✅ **Factory Test**: `tests/unit/core/provider/test_factory.py` - test model instantiation
- ✅ **Loader Test**: `tests/unit/core/provider/test_loaders.py` - test specific provider implementations
- ✅ **Integration Test**: `tests/integration/test_provider_system.py` - test full provider flow

### Step 3.3: Enhanced Credential Integration 🔄
**Duration**: 1-2 days

**Detailed Tasks**:
1. Enhance `src/agents/credential_manager.py` for Models.dev provider requirements
2. Add support for multiple auth methods per provider
3. Implement credential validation and health checks
4. Create `src/core/provider/config.py` with provider configurations
5. Add runtime configuration updates and model selection

**Testing Plan**:
- ✅ **Credential Test**: `tests/unit/core/provider/test_credentials.py` - test credential loading/validation
- ✅ **Config Test**: `tests/unit/core/provider/test_config.py` - test provider configurations
- ✅ **Health Test**: `tests/unit/core/provider/test_health.py` - test provider health checks
- ✅ **Integration Test**: `tests/integration/test_credential_flow.py` - test credential integration

### Step 3.4: Model Discovery & Selection 🔄
**Duration**: 1-2 days

**Detailed Tasks**:
1. Create `src/core/provider/discovery.py` with dynamic model discovery
2. Add model filtering by capabilities (tool calling, reasoning, vision, etc.)
3. Implement provider-based model listing with metadata enrichment
4. Update CLI model commands (`/models`, `/switch`) with dynamic discovery
5. Add provider status and health indicators

**Testing Plan**:
- ✅ **Discovery Test**: `tests/unit/core/provider/test_discovery.py` - test model discovery
- ✅ **Filter Test**: `tests/unit/core/provider/test_filters.py` - test capability filtering
- ✅ **CLI Test**: `tests/unit/cli/test_model_commands.py` - test enhanced CLI commands
- ✅ **Integration Test**: `tests/integration/test_model_discovery.py` - test full discovery flow

### Success Criteria for Phase 3
- ✅ Models.dev API integration with full data fetching and caching
- ✅ Provider registry supporting 75+ providers with custom loader support
- ✅ Unified model instantiation working across all major providers
- ✅ Enhanced CLI with dynamic model discovery and provider health indicators
- ✅ Backward compatibility with existing LiteLLM setup
- ✅ Comprehensive test coverage (80%+) for all provider components
- ✅ Performance: Async API calls, intelligent caching, lazy loading
- ✅ Security: Credential validation, no secrets in logs

### Technical Approach for Phase 3
- **Libraries**: httpx for API calls, pydantic for schemas, cachetools for caching
- **Architecture**: Registry pattern for providers, factory pattern for models
- **Error Handling**: Graceful fallbacks, detailed error messages
- **Performance**: Async API calls, intelligent caching, lazy loading
- **Security**: Credential validation, no secrets in logs

### Risks & Mitigations for Phase 3
- **API Dependency**: Models.dev downtime → Local cache + manual provider config fallback
- **Schema Changes**: Models.dev API changes → Version pinning + migration logic
- **Provider Compatibility**: New provider requirements → Extensible loader system

### Timeline Estimate for Phase 3
6-10 days for complete implementation with testing.

## Phase 2: CLI Simplification - Detailed Steps

### Step 2.1: Simplify CLI Interface 🚧
**Duration**: 3-4 days

**Detailed Tasks**:
1. Remove agent calling logic from `src/cli/cli.py` (delegate to core modules)
2. Remove tool processing logic (delegate to core tool system)
3. Implement dependency injection for session processor, tool executor, etc.
4. Keep only CLI interface, command routing, and display logic
5. Add proper error handling for CLI operations

**Testing Plan**:
- 🚧 **Unit Test**: `tests/unit/cli/test_cli_interface.py` - test CLI command parsing
- 🚧 **Integration Test**: `tests/integration/test_cli_flow.py` - test full CLI interaction
- 🚧 **Command Test**: Test all CLI commands (`/help`, `/use`, `/session`, etc.) still work
- 🚧 **Error Test**: Test CLI error handling and user feedback

### Step 2.2: Command Handler Modularization 🔄
**Duration**: 3-4 days

**Detailed Tasks**:
1. Create `src/cli/commands/base.py` with base command interface
2. Create `src/cli/commands/agent.py` for agent-related commands (`/use`, `/agents`)
3. Create `src/cli/commands/session.py` for session commands (`/session`, `/load`)
4. Create `src/cli/commands/model.py` for model commands (`/models`, `/switch`)
5. Create `src/cli/commands/registry.py` for command registration
6. Update CLI to use new command system

**Testing Plan**:
- ✅ **Unit Test**: `tests/unit/cli/commands/test_base.py` - test command interface
- ✅ **Command Test**: `tests/unit/cli/commands/test_agent.py` - test agent commands
- ✅ **Session Test**: `tests/unit/cli/commands/test_session.py` - test session commands
- ✅ **Model Test**: `tests/unit/cli/commands/test_model.py` - test model commands
- ✅ **Integration Test**: `tests/integration/test_command_system.py` - test full command flow

### Step 2.3: Configuration Management 🔄
**Duration**: 2-3 days

**Detailed Tasks**:
1. Create `src/config/schema.py` with configuration Pydantic schemas
2. Create `src/config/loader.py` with configuration loading and merging logic
3. Create `src/config/defaults.py` with default configuration values
4. Move configuration loading from various files to centralized system
5. Add configuration validation and error handling

**Testing Plan**:
- ✅ **Unit Test**: `tests/unit/config/test_schema.py` - test configuration validation
- ✅ **Loader Test**: `tests/unit/config/test_loader.py` - test config loading/merging
- ✅ **Integration Test**: `tests/integration/test_config_system.py` - test full config flow
- ✅ **Backward Compatibility**: Ensure existing config loading still works

## Testing Strategy for Each Phase

### Continuous Integration Testing
- **Pre-commit**: Run import tests, type checking, linting
- **Post-step**: Run relevant unit tests for modified components
- **Daily**: Run full integration test suite
- **Pre-merge**: Run all tests, check coverage > 80%

### Regression Testing
- **CLI Compatibility**: Test all CLI commands work as before
- **Agent Functionality**: Test agent calling and responses
- **Tool Execution**: Test all tools execute correctly
- **Session Management**: Test session loading/saving
- **Streaming**: Test real-time response streaming

### Performance Testing
- **Startup Time**: CLI startup should not increase > 10%
- **Response Time**: Agent response time should not increase > 5%
- **Memory Usage**: Monitor for memory leaks in new architecture

### Migration Validation
- **Import Resolution**: All import errors resolved
- **Circular Dependencies**: No circular imports detected
- **Type Checking**: `mypy` passes on all modules
- **Test Coverage**: Maintain > 80% coverage

## Implementation Guidelines

### Code Quality Standards
- **Type Hints**: All functions must have proper type hints
- **Docstrings**: Google-style docstrings for all modules/classes/functions
- **Error Handling**: Custom exceptions with proper error messages
- **Logging**: Structured logging with appropriate log levels
- **Testing**: 80%+ test coverage for all new code

### Backward Compatibility
- **API Preservation**: Existing CLI commands and functionality must work
- **Import Compatibility**: Public APIs should remain importable
- **Configuration**: Existing configuration files should continue to work
- **Data Formats**: Session data and tool results should maintain compatibility

### Rollback Strategy
- **Feature Flags**: Use feature flags to enable/disable new architecture
- **Gradual Migration**: Migrate components incrementally
- **Backup Plans**: Keep old implementations as fallbacks
- **Monitoring**: Monitor for performance regressions and errors

This detailed plan ensures each step is thoroughly tested to prevent breaking changes during the restructuring process.