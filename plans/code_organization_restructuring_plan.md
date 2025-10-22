# Code Organization Restructuring Plan

## Overview
Based on analysis of OpenCode's superior modular architecture, this plan outlines comprehensive restructuring of the codebase for better maintainability, extensibility, and organization. The current monolithic structure with mixed concerns will be transformed into a clean, modular architecture inspired by OpenCode's design patterns.

### Current Issues
- **Monolithic Files**: `cli.py` (481 lines) and `agent_integration.py` (845 lines) handle too many responsibilities
- **Mixed Concerns**: CLI interface, agent calling, streaming, tool processing all mixed together
- **Import Errors**: Multiple circular import and missing module issues
- **Poor Separation**: Business logic mixed with presentation logic
- **No Schema Validation**: No type safety for inputs/outputs
- **Limited Error Handling**: Basic exception handling without proper error types

### OpenCode's Superior Architecture
- **Modular Design**: Clear separation by functionality (session, provider, tool, agent, etc.)
- **Type Safety**: Full TypeScript with Zod schemas
- **Plugin System**: Extensible architecture
- **Proper Abstractions**: Provider, Tool, Session registries
- **Streaming Pipeline**: Well-structured event processing
- **Error Handling**: Named errors with proper context

## Phase 1: Core Architecture Refactoring (2-3 weeks)

#### 🔄 1. Create Modular Package Structure
**Objective**: Establish new package hierarchy with clear separation of concerns

**Components**:
- `src/agents/`: Agent definitions and management
- `src/cli/`: CLI interface (simplified)
- `src/core/`: Core business logic
- `src/config/`: Configuration management
- `src/types/`: Type definitions and schemas

#### 🔄 2. Extract Session Processing Core
**Objective**: Move session processing logic to dedicated core module (inspired by OpenCode's prompt.ts)

**Components**:
- `src/core/session/processor.py`: Main session processing logic
- `src/core/session/manager.py`: Session state management
- `src/core/session/types.py`: Session-related type definitions

#### 🔄 3. Implement Provider Abstraction
**Objective**: Create provider abstraction layer for unified model management

**Components**:
- `src/core/provider/registry.py`: Provider registry system
- `src/core/provider/base.py`: Base provider interface
- `src/core/provider/models_dev.py`: Models.dev API client
- `src/core/provider/openai.py`, `anthropic.py`, etc.: Specific provider implementations

#### 🔄 4. Create Tool Registry System
**Objective**: Implement tool registry pattern for extensible tool management

**Components**:
- `src/core/tool/registry.py`: Tool registration and discovery
- `src/core/tool/executor.py`: Tool execution with error handling
- `src/core/tool/types.py`: Tool schemas and validation

#### 🔄 5. Message Processing Pipeline
**Objective**: Create structured message processing system

**Components**:
- `src/core/message/processor.py`: Message parsing and validation
- `src/core/message/formatter.py`: Message formatting and display
- `src/core/message/types.py`: Message schemas

#### 🔄 6. Streaming Event System
**Objective**: Implement proper streaming event architecture

**Components**:
- `src/core/streaming/events.py`: Event definitions and processing
- `src/core/streaming/pipeline.py`: Streaming pipeline management
- `src/core/streaming/display.py`: Event display logic

## Phase 2: CLI Simplification (1-2 weeks)

#### 🔄 7. Simplify CLI Interface
**Objective**: Remove business logic from CLI, keep only interface and routing

**Components**:
- Refactor `src/cli/cli.py`: Remove agent calling, tool processing logic
- Implement dependency injection for components
- Add proper command routing

#### 🔄 8. Command Handler Modularization
**Objective**: Create modular command system

**Components**:
- `src/cli/commands/base.py`: Base command interface
- `src/cli/commands/agent.py`: Agent-related commands
- `src/cli/commands/session.py`: Session management commands
- `src/cli/commands/model.py`: Model switching commands
- `src/cli/commands/registry.py`: Command registration

#### 🔄 9. Configuration Management
**Objective**: Centralized configuration system

**Components**:
- `src/config/schema.py`: Configuration validation schemas
- `src/config/loader.py`: Configuration loading and merging
- `src/config/defaults.py`: Default configurations

## Phase 3: Type Safety & Validation (1 week)

#### 🔄 10. Add Type Definitions
**Objective**: Implement comprehensive type system

**Components**:
- `src/types/common.py`: Common type definitions
- `src/types/api.py`: API request/response types
- `src/types/events.py`: Event type definitions
- Pydantic/Zod-like validation throughout

#### 🔄 11. Error Handling System
**Objective**: Proper error handling with custom error types

**Components**:
- `src/core/error/types.py`: Custom error classes
- `src/core/error/handlers.py`: Error processing and formatting
- `src/core/error/logging.py`: Structured logging

## Phase 4: Testing & Documentation (1 week)

#### 🔄 12. Add Comprehensive Tests
**Objective**: Ensure reliability with thorough testing

**Components**:
- Unit tests for all new modules
- Integration tests for core functionality
- Mock implementations for external dependencies

#### 🔄 13. Documentation Updates
**Objective**: Update documentation for new architecture

**Components**:
- Update README with new architecture
- Add module documentation
- Create contribution guidelines

## Migration Strategy

### Step-by-Step Migration
1. **Create new package structure** (non-breaking)
2. **Extract session processing** to new core module
3. **Move provider logic** to provider abstraction
4. **Refactor tool system** to registry pattern
5. **Simplify CLI** by removing business logic
6. **Update imports** and fix circular dependencies
7. **Add type safety** throughout
8. **Comprehensive testing**

### Benefits of New Architecture
- **Maintainability**: Clear separation of concerns
- **Extensibility**: Easy to add new providers, tools, commands
- **Testability**: Modular design enables better testing
- **Type Safety**: Pydantic schemas prevent runtime errors
- **Error Handling**: Proper error types and context
- **Performance**: Better caching and async patterns
- **Developer Experience**: Clear module boundaries and documentation

### Success Criteria
- ✅ All import errors resolved
- ✅ Test coverage > 80%
- ✅ No circular dependencies
- ✅ Type checking passes
- ✅ Backward compatibility maintained
- ✅ Performance improved or maintained
- ✅ Documentation updated

### Timeline Estimate
4-6 weeks for complete restructuring with testing.

### Status Legend
- 🔄 **Pending**: Not yet started
- 🚧 **In Progress**: Currently working on
- ✅ **Completed**: Finished and tested
- ❌ **Blocked**: Issues preventing progress