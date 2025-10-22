# Unified Model Provider System Implementation Plan

## Overview
Based on investigation of OpenCode's model system and Models.dev, this plan outlines implementation of a unified model provider system in our Python project to replace the current LiteLLM-based approach with OpenCode-level provider unification.

### Current Understanding
- **OpenCode Architecture**: Uses AI SDK + Models.dev API for 75+ providers, with provider configs in JSON and credentials in auth.json
- **Models.dev**: Open-source database providing unified model metadata, pricing, and capabilities via API
- **Our Current State**: LiteLLM-based system with manual provider configuration and credential loading

### Phase 1 Implementation Strategy

#### 🔄 1. Models.dev API Integration (2-3 days)
**Objective**: Create Python client for Models.dev API with caching and data structures

**Components**:
- **API Client** (`src/agents/models_dev_client.py`):
  - HTTP client for https://models.dev/api.json
  - Response caching (15min TTL like OpenCode)
  - Error handling and retry logic
  - Provider logo fetching from /logos/{provider}.svg

- **Data Models** (`src/agents/models.py`):
  - Pydantic models for Model, Provider, Pricing schemas
  - Zod-like validation (inspired by OpenCode's TypeScript schemas)
  - Model capabilities (tool calling, reasoning, vision, etc.)
  - Provider metadata (name, base URL, auth methods)

- **Caching System** (`src/agents/model_cache.py`):
  - Local JSON cache for model data
  - Cache invalidation and refresh logic
  - Background cache warming

#### 🔄 2. Provider Registry System (2-3 days)
**Objective**: Build extensible provider management with custom loaders

**Components**:
- **Provider Registry** (`src/agents/provider_registry.py`):
  - Registry pattern for provider implementations
  - Provider discovery from Models.dev data
  - Custom provider support (like OpenCode's "Other" option)

- **Provider Loaders** (`src/agents/providers/`):
  - Base provider interface
  - Specific loaders for major providers (Anthropic, OpenAI, DeepSeek, etc.)
  - Credential injection from our existing system
  - Provider-specific configurations (base URLs, headers, etc.)

- **Model Instantiation** (`src/agents/model_factory.py`):
  - Unified model creation from Models.dev data
  - Provider-agnostic model loading
  - Fallback and error handling

#### 🔄 3. Enhanced Credential Integration (1-2 days)
**Objective**: Extend existing credential system for unified providers

**Components**:
- **Credential Manager Enhancement** (`src/agents/credential_manager.py`):
  - Integration with Models.dev provider requirements
  - Support for multiple auth methods per provider
  - Credential validation and health checks

- **Configuration System** (`src/agents/model_config.py`):
  - Provider configurations (similar to OpenCode's opencode.json)
  - Model selection and defaults
  - Runtime configuration updates

#### 🔄 4. Model Discovery & Selection (1-2 days)
**Objective**: Implement dynamic model listing and selection

**Components**:
- **Model Discovery** (`src/agents/model_discovery.py`):
  - Filter models by capabilities (tool calling, reasoning, etc.)
  - Provider-based model listing
  - Model metadata enrichment

- **CLI Integration** (`src/cli/model_commands.py`):
  - Enhanced `/models` command with dynamic discovery
  - Model switching with validation
  - Provider status and health indicators

### Success Criteria for Phase 1
- ✅ Models.dev API integration with full data fetching
- ✅ Pydantic schemas for all model/provider data
- ✅ Provider registry with at least 5 major providers (Anthropic, OpenAI, DeepSeek, etc.)
- ✅ Unified model instantiation working
- ✅ Enhanced CLI model commands
- ✅ Backward compatibility with existing LiteLLM setup
- ✅ Comprehensive test coverage (80%+)

### Technical Approach
- **Libraries**: httpx for API calls, pydantic for schemas, cachetools for caching
- **Architecture**: Registry pattern for providers, factory pattern for models
- **Error Handling**: Graceful fallbacks, detailed error messages
- **Performance**: Async API calls, intelligent caching, lazy loading
- **Security**: Credential validation, no secrets in logs

### Risks & Mitigations
- **API Dependency**: Models.dev downtime → Local cache + manual provider config fallback
- **Schema Changes**: Models.dev API changes → Version pinning + migration logic
- **Provider Compatibility**: New provider requirements → Extensible loader system

### Timeline Estimate
6-10 days for complete Phase 1 implementation with testing.

### Status Legend
- 🔄 **Pending**: Not yet started
- 🚧 **In Progress**: Currently working on
- ✅ **Completed**: Finished and tested
- ❌ **Blocked**: Issues preventing progress