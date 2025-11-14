# DeepFlame CFD Agent Documentation

**Version:** 1.0.0
**Last Updated:** October 18, 2025
**Agent Compatibility:** DeepFlame Agent v1.0+

## Overview

This documentation serves as a comprehensive knowledge base for DeepFlame CFD simulations, designed to support both human engineers and AI agents in understanding and troubleshooting combustion CFD workflows.

## Documentation Structure

### Core Concepts
Fundamental knowledge required for DeepFlame CFD simulations.

- **[Combustion Physics](core_concepts/combustion_physics.md)**: Physical principles of combustion
- **[Chemical Mechanisms](core_concepts/chemical_mechanisms.md)**: Reaction mechanisms and species
- **[Advanced Combustion Models](core_concepts/advanced_combustion_models.md)**: FGM, EDC, PaSR models

- **[DNN Integration](core_concepts/dnn_integration.md)**: PyTorch and PaddlePaddle frameworks
- **[Turbulence Modeling](core_concepts/turbulence_modeling.md)**: Turbulence models in CFD

### Simulation Setup
Step-by-step guides for configuring DeepFlame cases.

- **[Installation](simulation_setup/installation.md)**: Complete DeepFlame installation guide
- **[Case Structure](simulation_setup/case_structure.md)**: OpenFOAM/DeepFlame directory organization
- **[Configuration Reference](simulation_setup/configuration_reference.md)**: Complete parameter guide
- **[Boundary Conditions](simulation_setup/configuration_reference.md#boundary-conditions)**: BC configuration for combustion
- **[Initial Conditions](simulation_setup/case_structure.md#initial-conditions)**: Setting up initial fields

### Tools and Utilities
DeepFlame and OpenFOAM utility documentation.

- **[Solvers Overview](tools_and_utilities/solvers_overview.md)**: Complete guide to all DeepFlame solvers

- **[Solver Capability Matrix](tools_and_utilities/solver_capability_matrix.md)**: Feature comparison across all solvers

- **[Performance Optimization](tools_and_utilities/performance_optimization.md)**: GPU acceleration and tuning strategies

- **[Troubleshooting](tools_and_utilities/troubleshooting.md)**: Common issues and solutions

- **[dfLowMachFoam](tools_and_utilities/solvers_overview.md#dfLowMachFoam)**: Low Mach number combustion solver
- **[canteraToFoam](tools_and_utilities/solvers_overview.md#utilities)**: Chemistry conversion utilities
- **[Post Processing](tools_and_utilities/solvers_overview.md#post-processing)**: Result analysis tools

### Troubleshooting
Common issues and their solutions.

- **[Convergence Issues](troubleshooting/convergence_issues.md)**: Solver convergence problems
- **[Chemistry Errors](tools_and_utilities/troubleshooting.md#chemistry-errors)**: Chemical mechanism issues
- **[Mesh Problems](tools_and_utilities/troubleshooting.md#mesh-problems)**: Mesh-related errors

### Examples
Complete working examples.

- **[Premixed Flame](examples/industrial_applications.md#premixed-flames)**: Basic premixed combustion case
- **[Spray Combustion](examples/industrial_applications.md#spray-combustion)**: Liquid fuel combustion example
- **[Industrial Applications](examples/industrial_applications.md)**: Aachen Bomb and Sydney Spray Burner cases

## Navigation Guide

### For Human Users
- Start with **Installation** to set up your environment
- Study **Core Concepts** to understand fundamentals
- Use **Simulation Setup** for case configuration
- Refer to **Troubleshooting** when encountering errors
- Study **Examples** for complete workflows

### For AI Agents
- Parse cross-references in navigation headers to explore related topics
- Use section-specific reading with offset/limit parameters
- Follow "Related Topics" and "Next Steps" links for contextual exploration
- Update documentation when discovering new solutions

## Quick Start

1. **First time user?** → Follow [Installation Guide](simulation_setup/installation.md)
2. **New to DeepFlame?** → Start with [Combustion Physics](core_concepts/combustion_physics.md)
3. **Setting up a case?** → Follow [Case Structure](simulation_setup/case_structure.md)
4. **Having issues?** → Check [Troubleshooting](tools_and_utilities/troubleshooting.md)
5. **Need examples?** → Browse [Examples](examples/industrial_applications.md)

## Contributing

This documentation is maintained by both human experts and AI agents. Agent-generated content is validated through quality control processes before publication.

**Last Documentation Update:** October 18, 2025
**Total Topics:** 15
**Cross-References:** 50+</content>
</xai:function_call/>
<xai:function_call name="write">
<parameter name="filePath">docs/templates/documentation_template.md