## Comprehensive Plan: OpenFOAM Setup Skill & Configuration Integration

Based on analysis of the current DeepFlame agent system, here's the detailed
implementation plan for adding OpenFOAM setup skill and configuration paths:

### Current System Analysis

Skill System Architecture:

• Skills stored in skills/ directory with SKILL.md files
• YAML frontmatter with name and description fields
• Registry-based discovery and dynamic docstring updates
• Progressive loading capability (currently Level 1 only)

Configuration Structure:

• config.yaml contains paths for deepflame and openfoam sections
• DeepFlame: bashrc_path, bins array
• OpenFOAM: bashrc_path, bins array

Decision Logic:

• Currently manual skill activation via skills_tool
• No automatic routing based on query content
• DeepFlame skill is referenced in agent prompts

### Implementation Plan

#### 1. Create OpenFOAM Setup Skill

File Structure:

skills/openfoam_setup/
├── SKILL.md (main skill documentation)
├── templates/
│   ├── controlDict.template
│   ├── fvSchemes.template
│   └── fvSolution.template
└── scripts/
    └── validate_case.py

SKILL.md Content Structure:

---
name: OpenFOAM Case Setup
description: Set up complete OpenFOAM CFD cases with proper boundary conditions, solver
configuration, and physics modeling. Use for non-reacting flows, incompressible flows, and
general CFD simulations.
---

Key Content Areas:

• Standard OpenFOAM case structure (0/, constant/, system/)
• Solver selection guidance (simpleFoam, pimpleFoam, etc.)
• Turbulence model configuration
• Boundary condition setup
• Mesh generation workflows
• Example case adaptation strategies

#### 2. Add Configuration Paths for Examples/Tutorials

Enhanced config.yaml:

deepflame:
  bashrc_path: /home/xk/Software/1_Deepflame/dfv1.3_0102/deepflame-dev/bashrc
  bins: [/home/xk/Software/1_Deepflame/dfv1.
3_0102/deepflame-dev/platforms/linux64GccDPInt32Opt/bin]
  examples_path: /home/xk/Software/1_Deepflame/dfv1.3_0102/deepflame-dev/examples  # NEW

openfoam:
  bashrc_path: /opt/openfoam10/etc/bashrc
  bins: [/opt/openfoam10/bin, /opt/openfoam10/platforms/linux64GccDPInt32Opt/bin]
  tutorials_path: /opt/openfoam10/tutorials  # NEW

Path Resolution Logic:

• DeepFlame examples: dirname(deepflame.bashrc_path) + "/examples"
• OpenFOAM tutorials: dirname(openfoam.bashrc_path) + "/../tutorials" or direct config

#### 3. Implement Skill Selection Logic

Enhanced Agent Decision System:

• Add query analysis for combustion vs non-combustion keywords
• Automatic skill activation based on detected physics
• Override capability for explicit solver requests

Keywords for Detection:

• DeepFlame triggers: combustion, flame, reacting, chemistry, fuel, ignition, species
• OpenFOAM triggers: incompressible, non-reacting, heat transfer, multiphase, turbulence
• Explicit overrides: "use OpenFOAM", "simpleFoam", "pimpleFoam", etc.

#### 4. Integrate Example/Tutorial Search

Enhanced Skills Content:

• Add sections in both skills for example-based setup
• Include grep-based search workflows for finding relevant examples
• Template copying and adaptation guidance

Grep Integration Pattern:

# In skill documentation
"When selecting a turbulence model, search OpenFOAM tutorials:
grep(pattern='kEpsilon', path=config.openfoam.tutorials_path, include='*')
Then examine the found cases for configuration patterns."

#### 5. Update Agent Prompts and Logic

Enhanced prompt.py:

• Add OpenFOAM skill references alongside DeepFlame
• Include decision guidance for skill selection
• Update workflow recommendations

Skill Activation Logic:

def select_skill_for_query(query: str) -> str:
    """Determine which skill to activate based on query content."""
    query_lower = query.lower()

    # Explicit overrides
    if any(solver in query_lower for solver in ['simplefoam', 'pimplefoam', 'icofoam']):
        return 'openfoam_setup'
    if any(solver in query_lower for solver in ['dflowmachfoam', 'dfhighspeedfoam']):
        return 'deepflame_setup'

    # Physics-based detection
    combustion_keywords = ['combustion', 'flame', 'reacting', 'chemistry', 'fuel']
    if any(kw in query_lower for kw in combustion_keywords):
        return 'deepflame_setup'

    # Default to OpenFOAM for general CFD
    return 'openfoam_setup'

#### 6. Testing and Validation

Test Cases:

1. Combustion query → DeepFlame skill activation
2. Explicit OpenFOAM solver → OpenFOAM skill activation
3. General CFD query → OpenFOAM skill activation
4. Example search functionality
5. Configuration path resolution

Integration Testing:

• End-to-end skill activation workflows
• Example case discovery and adaptation
• Cross-skill consistency validation

### Implementation Priority

Phase 1: Core Infrastructure

1. Create OpenFOAM skill structure and content
2. Add configuration paths for examples/tutorials
3. Update config loading to handle new paths

Phase 2: Decision Logic

1. Implement query analysis for automatic skill selection
2. Update agent prompts with OpenFOAM references
3. Add skill activation logic

Phase 3: Example Integration

1. Enhance both skills with example search workflows
2. Add template copying guidance
3. Integrate grep-based example discovery

Phase 4: Testing & Refinement

1. Comprehensive testing of skill selection logic
2. Validation of example search functionality
3. User experience optimization

### Benefits

Improved User Experience:

• Automatic skill selection based on physics
• Comprehensive example-based guidance
• Clear decision boundaries between DeepFlame/OpenFOAM

Enhanced Functionality:

• Example discovery through grep searches
• Template-based case setup
• Cross-platform CFD workflow support

Maintainability:

• Modular skill system
• Configuration-driven paths
• Progressive enhancement capability

This plan provides a robust framework for extending the agent with OpenFOAM capabilities
while maintaining the existing DeepFlame functionality and adding intelligent skill
selection based on user queries.