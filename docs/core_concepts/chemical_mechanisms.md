# Chemical Mechanisms in DeepFlame

**Overview:** Understanding chemical reaction mechanisms, their format, validation, and integration with DeepFlame simulations for accurate combustion modeling.

**Related Topics:**
- [Combustion Physics](../core_concepts/combustion_physics.md) - Physical principles of reactions
- [CanteraTorchProperties](../simulation_setup/case_structure.md#constantcanteratorchproperties) - Integration configuration
- [Chemistry Errors](../tools_and_utilities/troubleshooting.md#chemistry-errors) - Common mechanism issues

**Prerequisites:**
- Basic understanding of chemical kinetics
- Familiarity with species and reactions
- Knowledge of Cantera mechanism format

**Quick Reference:**
- Mechanism file: YAML format with species, reactions, thermo data
- Transport properties: Required for CFD coupling
- Validation: Check against experimental flame speeds/temperatures
- Integration: Absolute paths in CanteraTorchProperties

## Detailed Content

### Mechanism File Structure

DeepFlame uses Cantera YAML format for chemical mechanisms:

```yaml
description: Methane oxidation mechanism
generator: ck2yaml
input-files: [chem.inp, thermo.dat, tran.dat]
cantera-version: 3.0.0
date: Fri, 01 Jan 2021 00:00:00

phases:
- name: gas
  thermo: ideal-gas
  elements: [O, H, C, N, Ar]
  species: [H2, H, O2, O, OH, H2O, HO2, H2O2, CH4, CH3, CH2O, CO, CO2, N2, AR]
  kinetics: gas
  reactions: [all]
  transport: mixture-averaged

species:
- name: CH4
  composition: {C:1, H:4}
  thermo:
    model: NASA7
    temperature-ranges: [300.0, 1000.0, 5000.0]
    data:
    - [2.493061, 0.0, 0.0, 0.0, 0.0, -1.01779e+04, -4.638488]
    - [0.778741, 0.018896, 0.0, 0.0, 0.0, -9.179351e+03, 6.566062]
  transport:
    model: gas
    geometry: nonlinear
    well-depth: 141.4
    diameter: 3.746
    rotational-relaxation: 13.0
    dipole-moment: 0.0

reactions:
- equation: CH4 + H <=> CH3 + H2
  rate-constant: {A: 1.26e+04, b: 3.0, Ea: 8000.0}
  type: elementary
```

### Key Components

#### Species Definition
- **Composition**: Atomic composition (C, H, O, N, etc.)
- **Thermodynamics**: NASA polynomials for Cp, H, S vs T
- **Transport**: Collision parameters for viscosity/diffusivity

#### Reaction Rates
- **Arrhenius form**: k = A * T^b * exp(-Ea/RT)
- **Rate constants**: Pre-exponential A, temperature exponent b, activation energy Ea
- **Reaction types**: Elementary, three-body, falloff, pressure-dependent

#### Transport Properties
- **Mixture-averaged**: Default for most CFD applications
- **Multi-component**: More accurate but computationally expensive
- **Parameters**: Lennard-Jones potential, dipole moment, rotational relaxation

### Mechanism Validation

#### Experimental Validation
- **Laminar flame speeds**: Compare with experimental data
- **Adiabatic flame temperatures**: Verify thermodynamic consistency
- **Ignition delay times**: Validate autoignition predictions
- **Species profiles**: Check intermediate species concentrations

#### Numerical Validation
- **Mass conservation**: Check element balances
- **Thermodynamic consistency**: Verify Cp, H, S relationships
- **Reaction path analysis**: Identify dominant pathways
- **Sensitivity analysis**: Determine important reactions

### Integration with DeepFlame

#### CanteraTorchProperties Configuration
```foam
CanteraMechanismFile "/absolute/path/to/mechanism.yaml";
CanteraTorchDevice cpu;  // or cuda
chemistrySolver ode;
odeSolver cvode;
```

#### Species Field Setup
- **Mass fractions**: Y_CH4, Y_O2, Y_CO2, etc.
- **Default field**: Ydefault for unspecified species
- **Boundary conditions**: Inlet compositions, outlet gradients

#### Chemistry Solver Settings
- **ODE solver**: cvode (recommended), radau5
- **Time stepping**: Adaptive based on chemical time scales
- **Tolerance**: Absolute/relative error tolerances

## Common Issues

### Mechanism File Not Found
**Symptoms:** "Cannot open file" errors during initialization
**Causes:** Incorrect path in CanteraTorchProperties
**Solutions:**
1. Use absolute paths only
2. Verify file permissions and existence
3. Check YAML syntax validity

### Invalid Thermodynamics
**Symptoms:** Negative temperatures or unphysical properties
**Causes:** Incorrect NASA polynomial coefficients
**Solutions:**
1. Validate against known thermodynamic data
2. Check temperature ranges for polynomials
3. Use established mechanism databases

### Transport Property Errors
**Symptoms:** Convergence issues or unrealistic diffusivities
**Causes:** Missing or incorrect transport parameters
**Solutions:**
1. Include transport data in mechanism file
2. Use mixture-averaged transport model
3. Validate against experimental transport properties

## Best Practices

### Mechanism Selection
- Choose mechanisms validated against target conditions
- Prefer smaller mechanisms for faster computation
- Include all major species for accurate predictions
- Consider pressure/temperature ranges of application

### File Management
- Store mechanisms in dedicated directory
- Use version control for mechanism files
- Document mechanism source and validation
- Backup working mechanisms

### Performance Optimization
- Reduce mechanism size by removing unimportant species
- Use skeletal mechanisms for complex chemistry
- Optimize ODE solver tolerances
- Consider chemistry tabulation for large cases

## Validation Checklist

Before using a chemical mechanism in DeepFlame:
- [ ] Mechanism file is valid YAML format
- [ ] All required species are defined
- [ ] Thermodynamic data covers temperature range
- [ ] Transport properties are included
- [ ] Mechanism validated against experimental data
- [ ] Absolute path specified in CanteraTorchProperties
- [ ] Species fields properly initialized

## References

- Cantera Documentation: Mechanism file format and validation
- Curran, H. J. (2019). A combustion chemistry overview
- DeepFlame Documentation: Chemistry integration and solvers
- Mechanism databases: combustion.com, combustiontools.com

**Next Steps:**
- [Setting Boundary Conditions](../simulation_setup/configuration_reference.md#boundary-conditions) - Applying mechanism to case setup
- [Running Chemistry Validation](../tools_and_utilities/solvers_overview.md#utilities) - Testing mechanism integration
- [Troubleshooting Chemistry Errors](../tools_and_utilities/troubleshooting.md#chemistry-errors) - Resolving common issues

---

**File:** docs/core_concepts/chemical_mechanisms.md
**Last Updated:** October 18, 2025
**Agent Version:** DeepFlame Agent v1.0+
**Review Status:** Agent generated