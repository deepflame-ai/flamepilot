# Combustion Physics in DeepFlame

**Overview:** Understanding the fundamental physics of combustion processes simulated in DeepFlame, including reaction kinetics, heat release, and flame propagation.

**Related Topics:**
- [Chemical Mechanisms](../core_concepts/chemical_mechanisms.md) - Reaction pathways and species
- [Turbulence Modeling](../core_concepts/turbulence_modeling.md) - Turbulent combustion effects
- [Boundary Conditions](../simulation_setup/configuration_reference.md#boundary-conditions) - Combustion inlet/outlet conditions

**Prerequisites:**
- Basic fluid dynamics and thermodynamics
- Understanding of chemical reactions

**Quick Reference:**
- Combustion regimes: Premixed, non-premixed, partially premixed
- Key parameters: Equivalence ratio, adiabatic flame temperature, laminar flame speed
- DeepFlame focus: Turbulent combustion with detailed chemistry

## Detailed Content

### Combustion Regimes

DeepFlame supports multiple combustion regimes:

#### Premixed Combustion
- Fuel and oxidizer mixed before ignition
- Flame propagates as a reaction wave
- Example: Spark-ignited engines, Bunsen burners

#### Non-Premixed Combustion
- Fuel and oxidizer meet at the flame front
- Mixing and reaction occur simultaneously
- Example: Diesel engines, gas turbine combustors

#### Partially Premixed Combustion
- Combination of premixed and non-premixed characteristics
- Common in practical combustion systems

### Key Physical Processes

#### Reaction Kinetics
- Chemical reactions occur at molecular level
- Rate depends on temperature, pressure, species concentrations
- Arrhenius-type rate expressions: `k = A * T^β * exp(-E_a/RT)`

#### Heat Release and Flame Temperature
- Combustion releases chemical energy as heat
- Adiabatic flame temperature: Maximum possible temperature
- Actual temperature reduced by heat losses

#### Flame Propagation
- Laminar flame speed: Propagation speed in quiescent mixture
- Turbulent flame speed: Enhanced by turbulence
- Flame stabilization: Balance between flow and reaction rates

### Turbulent Combustion Effects

#### Turbulence-Chemistry Interaction
- Turbulence affects reaction rates through mixing
- Small-scale turbulence can enhance or suppress reactions
- DeepFlame models this using transported PDF methods

#### Flame Surface Area
- Turbulence wrinkles the flame, increasing surface area
- Enhanced heat release and reaction rates
- Modeled through flame surface density transport

## Common Issues

### Unphysical Flame Speeds
**Symptoms:** Flame propagates too fast or too slow
**Causes:** Incorrect turbulence-chemistry interaction modeling
**Solutions:**
1. Verify turbulence model parameters
2. Check chemical mechanism validity
3. Adjust combustion model constants

### Incorrect Heat Release
**Symptoms:** Temperature profiles don't match experimental data
**Causes:** Incomplete chemical mechanism or wrong thermodynamic data
**Solutions:**
1. Validate chemical mechanism against known flames
2. Check thermodynamic property calculations
3. Verify heat loss boundary conditions

## Best Practices

### Model Selection
- Use premixed combustion models for spark-ignited systems
- Apply non-premixed models for diffusion flames
- Consider partially premixed models for complex systems

### Validation Approaches
- Compare laminar flame speeds with experimental data
- Validate adiabatic flame temperatures
- Check extinction strain rates

### Numerical Considerations
- Ensure adequate mesh resolution in flame regions
- Use appropriate time stepping for chemical time scales
- Monitor conservation of energy and species

## Validation Checklist

Before running combustion simulations, verify:
- [ ] Chemical mechanism includes all major species
- [ ] Thermodynamic data is consistent
- [ ] Boundary conditions match experimental setup
- [ ] Mesh resolution captures flame thickness
- [ ] Initial conditions are physically reasonable

## References

- Turns, S. R. (2012). An Introduction to Combustion (3rd ed.)
- Poinsot, T., & Veynante, D. (2012). Theoretical and Numerical Combustion (2nd ed.)
- DeepFlame documentation: Combustion model theory

**Next Steps:**
- [Setting up Chemical Mechanisms](../core_concepts/chemical_mechanisms.md)
- [Configuring Turbulence Models](../core_concepts/turbulence_modeling.md)
- [Creating a Premixed Flame Case](../examples/industrial_applications.md#premixed-flames)

---

**File:** docs/core_concepts/combustion_physics.md
**Last Updated:** October 18, 2025
**Agent Version:** DeepFlame Agent v1.0+
**Review Status:** Human reviewed</content>
</xai:function_call/><xai:function_call name="write">
<parameter name="filePath">docs/core_concepts/chemical_mechanisms.md