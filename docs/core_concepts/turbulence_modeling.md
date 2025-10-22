# Turbulence Modeling in DeepFlame

**Overview:** Understanding turbulence models and their interaction with combustion in DeepFlame CFD simulations, including RANS, LES, and combustion-specific models.

**Related Topics:**
- [Combustion Physics](../core_concepts/combustion_physics.md) - Turbulent combustion effects
- [Boundary Conditions](../simulation_setup/configuration_reference.md#boundary-conditions) - Turbulence inlet conditions
- [Convergence Issues](../troubleshooting/convergence_issues.md) - Turbulence-related convergence problems

**Prerequisites:**
- Basic fluid dynamics and turbulence concepts
- Understanding of Reynolds-averaged equations
- Familiarity with CFD turbulence modeling

**Quick Reference:**
- RANS models: k-ε, k-ω, SST - steady-state, computationally efficient
- LES models: Dynamic Smagorinsky, WALE - unsteady, more accurate
- Combustion models: EDC, PaSR, PDF - turbulence-chemistry interaction
- Wall functions: Standard, scalable, automatic near-wall treatment

## Detailed Content

### Turbulence Modeling Hierarchy

DeepFlame supports multiple levels of turbulence modeling:

#### RANS (Reynolds-Averaged Navier-Stokes)
- Time-averaged equations, steady-state solutions
- Computationally efficient for engineering applications
- Suitable for many combustion systems

#### LES (Large Eddy Simulation)
- Spatially filtered equations, unsteady solutions
- Captures large-scale turbulent structures
- More accurate for complex flows but expensive

#### DNS (Direct Numerical Simulation)
- Resolves all turbulent scales
- Only feasible for simple geometries
- Reference for model development

### Standard RANS Models

#### k-ε Model Family
**Standard k-ε:**
- Two-equation model (k + ε)
- Robust and widely used
- Good for free shear flows
- Constants: C_μ = 0.09, C_ε1 = 1.44, C_ε2 = 1.92

**RNG k-ε:**
- Renormalization group theory
- Better for swirling flows
- Improved near-wall treatment
- Modified ε equation with extra terms

**Realizable k-ε:**
- Improved numerical stability
- Better for separated flows
- Modified eddy viscosity formulation

#### k-ω Model Family
**Standard k-ω:**
- Two-equation model (k + ω)
- Better near-wall behavior
- No wall functions needed
- Sensitive to inlet conditions

**SST k-ω:**
- Shear Stress Transport model
- Combines k-ω near walls, k-ε away from walls
- Excellent for adverse pressure gradients
- Recommended for aerodynamic applications

### LES Models

#### Smagorinsky Model
- Eddy viscosity based on local strain rate
- Constant Smagorinsky coefficient C_s ≈ 0.1-0.2
- Simple but dissipative

#### Dynamic Smagorinsky
- Coefficient computed locally
- Less dissipative than constant coefficient
- Better for complex flows

#### WALE Model
- Wall-Adapting Local Eddy-viscosity
- Reduces eddy viscosity near walls
- Good for wall-bounded flows

### Combustion-Turbulence Interaction

#### Eddy Dissipation Concept (EDC)
- Turbulence controls reaction rates
- Fast chemistry assumption
- Good for hydrocarbon flames
- Model constant C_EDC ≈ 4.0

#### Partially Stirred Reactor (PaSR)
- Stochastic approach
- Accounts for mixing limitations
- Suitable for detailed chemistry
- Requires particle tracking

#### Probability Density Function (PDF)
- Transported joint PDF
- Exact turbulence-chemistry coupling
- Most accurate but expensive
- Available in DeepFlame with Cantera integration

### Wall Treatment

#### Wall Functions
**Standard Wall Functions:**
- Logarithmic velocity profile
- y+ > 30 required
- Efficient but less accurate

**Scalable Wall Functions:**
- Automatic switching based on y+
- Works from viscous to log layer
- Recommended for general use

**Automatic Wall Treatment:**
- Smooth transition across y+ values
- No manual switching needed
- Best for complex geometries

### Model Selection Guidelines

#### For Premixed Combustion
- Use EDC or PaSR models
- SST k-ω for turbulence
- Focus on flame surface area prediction

#### For Non-Premixed Combustion
- PDF methods preferred
- Steady flamelet models
- k-ε family acceptable

#### For Spray Combustion
- Consider evaporation effects
- Use Lagrangian particle tracking
- EDC with spray corrections

## Common Issues

### Incorrect Turbulent Flame Speed
**Symptoms:** Flame propagation too fast or slow
**Causes:** Wrong turbulence-chemistry interaction model
**Solutions:**
1. Validate model against experimental flame speeds
2. Adjust model constants based on target conditions
3. Consider multi-regime combustion models

### Near-Wall Treatment Problems
**Symptoms:** Unphysical velocity gradients near walls
**Causes:** Inappropriate wall function selection
**Solutions:**
1. Check y+ values (should be 1 < y+ < 100)
2. Use automatic wall treatment
3. Refine mesh near walls if needed

### Inlet Turbulence Specification
**Symptoms:** Rapid turbulence decay from inlet
**Causes:** Incorrect inlet turbulence profiles
**Solutions:**
1. Specify realistic turbulence intensity (1-10%)
2. Set appropriate length scales
3. Use experimental inlet profiles when available

## Best Practices

### Model Selection
- Start with SST k-ω for complex flows
- Use LES for fundamental studies
- Validate against experimental data
- Consider computational cost vs accuracy

### Numerical Setup
- Ensure adequate mesh resolution
- Use appropriate time stepping for unsteady models
- Set proper boundary conditions
- Monitor turbulence quantities convergence

### Validation Approaches
- Compare mean velocity profiles
- Check turbulence kinetic energy levels
- Validate Reynolds stresses
- Assess turbulent mixing rates

## Validation Checklist

Before using turbulence models in production simulations:
- [ ] Turbulence model appropriate for flow regime
- [ ] Mesh resolution adequate for model requirements
- [ ] Inlet turbulence conditions physically realistic
- [ ] Wall treatment suitable for y+ range
- [ ] Boundary conditions properly specified
- [ ] Model validated against experimental data

## References

- Wilcox, D. C. (2006). Turbulence Modeling for CFD (3rd ed.)
- Pope, S. B. (2000). Turbulent Flows
- OpenFOAM Turbulence Modeling Guide
- DeepFlame Turbulence Model Documentation

**Next Steps:**
- [Setting Boundary Conditions](../simulation_setup/configuration_reference.md#boundary-conditions) - Applying turbulence models
- [Running Turbulence Validation](../tools_and_utilities/solvers_overview.md#dfLowMachFoam) - Testing model performance
- [Troubleshooting Convergence](../troubleshooting/convergence_issues.md) - Resolving turbulence issues

---

**File:** docs/core_concepts/turbulence_modeling.md
**Last Updated:** October 18, 2025
**Agent Version:** DeepFlame Agent v1.0+
**Review Status:** Agent generated