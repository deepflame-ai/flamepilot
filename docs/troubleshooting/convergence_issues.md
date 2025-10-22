# Convergence Issues in DeepFlame

**Overview:** Common convergence problems in DeepFlame CFD simulations, their causes, and systematic troubleshooting approaches for stable combustion calculations.

**Related Topics:**
- [Combustion Physics](../core_concepts/combustion_physics.md) - Understanding flame dynamics
- [Case Structure](../simulation_setup/case_structure.md) - Proper setup verification
- [Boundary Conditions](../simulation_setup/configuration_reference.md#boundary-conditions) - BC influence on convergence

**Prerequisites:**
- Basic CFD convergence concepts
- Understanding of combustion instabilities
- Familiarity with OpenFOAM solver settings

**Quick Reference:**
- Convergence criteria: Residuals < 1e-6 for steady, < 1e-3 for transient
- Time stepping: CFL < 1 for explicit, chemistry time scales for implicit
- Under-relaxation: 0.1-0.5 for momentum/energy, 0.9-1.0 for pressure
- Chemistry: Stiff ODE solvers (cvode) with adaptive time stepping

## Detailed Content

### Convergence Fundamentals

#### Residual Definitions
- **Continuity**: Mass conservation (pressure correction)
- **Momentum**: Velocity field convergence
- **Energy**: Temperature field convergence
- **Species**: Chemical species mass fractions
- **Turbulence**: k-ε or k-ω equations

#### Time Step Criteria
- **CFL condition**: u*Δt/Δx < 1 (explicit schemes)
- **Chemistry time scale**: Δt << τ_chemistry
- **Diffusion time scale**: Δt << Δx²/α
- **Acoustic time scale**: Δt << Δx/c (compressible flows)

### Common Convergence Problems

#### Excessive Heat Release
**Symptoms:** Temperature spikes, negative species, solver divergence
**Causes:** Too aggressive chemistry time stepping, incorrect mechanism
**Solutions:**
1. Reduce initial time step by factor of 10-100
2. Use chemistry under-relaxation (chemistryRelaxation 0.1)
3. Verify mechanism against known flame conditions
4. Check thermodynamic data consistency

#### Pressure-Velocity Coupling Issues
**Symptoms:** Oscillating pressure field, checkerboard patterns
**Causes:** Inappropriate pressure-velocity coupling scheme
**Solutions:**
1. Switch to PIMPLE algorithm for transient cases
2. Adjust momentum predictor settings
3. Use consistent discretization schemes
4. Check boundary condition consistency

#### Boundary Condition Conflicts
**Symptoms:** Unphysical values at boundaries, recirculation zones
**Causes:** Inconsistent inlet/outlet conditions, improper thermal BCs
**Solutions:**
1. Verify mass flow balance (Σinlet = Σoutlet)
2. Use appropriate thermal boundary conditions
3. Check turbulence boundary conditions
4. Ensure species BCs sum to 1.0

#### Mesh Quality Problems
**Symptoms:** Local divergence, high aspect ratio cells
**Causes:** Poor mesh quality, inadequate resolution in flame regions
**Solutions:**
1. Check mesh with `checkMesh` utility
2. Ensure y+ < 1 in boundary layers
3. Refine mesh in reaction zones
4. Use appropriate numerical schemes for poor quality cells

### Chemistry-Specific Issues

#### Stiff Chemistry Systems
**Symptoms:** ODE solver failures, excessive CPU time
**Causes:** Wide range of chemical time scales
**Solutions:**
1. Use cvode solver with adaptive time stepping
2. Implement chemistry load balancing
3. Consider chemistry tabulation (ILDM, FGM)
4. Reduce mechanism size for initial studies

#### Species Transport Problems
**Symptoms:** Negative mass fractions, numerical diffusion
**Causes:** Inadequate discretization, boundary condition issues
**Solutions:**
1. Use bounded discretization schemes (vanLeer, limitedLinear)
2. Implement species clipping (Y > 0, Y < 1)
3. Check flux consistency at boundaries
4. Verify diffusion coefficient calculations

### Turbulence-Chemistry Interaction

#### Incorrect Turbulence Modeling
**Symptoms:** Wrong flame propagation speed, poor extinction prediction
**Causes:** Inappropriate turbulence model for combustion
**Solutions:**
1. Use EDC or PaSR models for detailed chemistry
2. Validate turbulence model against non-reacting flows
3. Check turbulent flame speed correlations
4. Adjust model constants for target conditions

#### Combustion Model Mismatch
**Symptoms:** Unphysical flame structures, convergence oscillations
**Causes:** Wrong combustion regime assumptions
**Solutions:**
1. Identify combustion regime (premixed/non-premixed/partially-premixed)
2. Select appropriate combustion model
3. Validate model against experimental data
4. Consider multi-regime combustion models

## Systematic Troubleshooting

### Step-by-Step Approach

#### Step 1: Pre-Simulation Checks
1. Run `checkMesh` for mesh quality
2. Verify boundary conditions with `checkYPlus`
3. Test chemistry setup with small time steps
4. Check initial conditions for physical reasonableness

#### Step 2: Cold Flow Simulation
1. Run without chemistry (combustionProperties off)
2. Establish stable fluid dynamics
3. Verify turbulence model performance
4. Check numerical scheme stability

#### Step 3: Chemistry Introduction
1. Enable chemistry with small heat release
2. Use chemistry under-relaxation
3. Gradually increase reaction rates
4. Monitor species conservation

#### Step 4: Full Combustion Simulation
1. Remove under-relaxation factors
2. Optimize time stepping
3. Implement adaptive algorithms
4. Validate against experimental data

### Diagnostic Tools

#### OpenFOAM Utilities
- `checkMesh`: Mesh quality assessment
- `foamLog`: Residual monitoring and plotting
- `paraFoam`: Visual inspection of flow fields
- `postProcess`: Extract field data for analysis

#### DeepFlame-Specific Tools
- Chemistry monitoring functions
- Flame front tracking utilities
- Performance profiling tools
- Validation against canonical flames

## Best Practices

### Solver Configuration
- Use PIMPLE for compressible combustion
- Implement residual control for steady simulations
- Set appropriate convergence tolerances
- Use adaptive time stepping for chemistry

### Numerical Schemes
- Second-order accurate schemes for production runs
- Bounded schemes for species transport
- Consistent pressure-velocity coupling
- Appropriate turbulence discretization

### Case Setup
- Start with validated baseline cases
- Use dimensional consistency checks
- Implement proper scaling for large domains
- Document convergence history and settings

## Validation Checklist

Before concluding convergence issues are resolved:
- [ ] Residuals meet target criteria for all equations
- [ ] Mass, momentum, energy conservation satisfied
- [ ] Species mass fractions remain physical (0 ≤ Y ≤ 1)
- [ ] Temperature field is bounded and realistic
- [ ] Solution independent of mesh/time step refinement
- [ ] Results match experimental trends and magnitudes

## References

- Ferziger, J. H., & Perić, M. (2002). Computational Methods for Fluid Dynamics
- Pope, S. B. (2000). Turbulent Flows
- OpenFOAM User Guide: Solver convergence and troubleshooting
- DeepFlame Documentation: Combustion solver convergence

**Next Steps:**
- [Chemistry Error Troubleshooting](../tools_and_utilities/troubleshooting.md#chemistry-errors) - Chemical mechanism issues
- [Mesh Problem Resolution](../tools_and_utilities/troubleshooting.md#mesh-problems) - Mesh-related convergence issues
- [Running dfLowMachFoam](../tools_and_utilities/solvers_overview.md#dfLowMachFoam) - Production simulation setup

---

**File:** docs/troubleshooting/convergence_issues.md
**Last Updated:** October 18, 2025
**Agent Version:** DeepFlame Agent v1.0+
**Review Status:** Agent generated