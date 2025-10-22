# Advanced Combustion Models in DeepFlame

**Overview:** Comprehensive guide to advanced combustion modeling capabilities in DeepFlame, including Flamelet Generated Manifold (FGM), Eddy Dissipation Concept (EDC), and multi-regime combustion approaches.

**Related Topics:**
- [Combustion Physics](combustion_physics.md) - Fundamental combustion principles
- [Chemical Mechanisms](chemical_mechanisms.md) - Reaction mechanisms and kinetics
- [Turbulence Modeling](turbulence_modeling.md) - Turbulence-combustion interaction

**Prerequisites:**
- Understanding of basic combustion physics
- Familiarity with CFD combustion modeling
- Knowledge of OpenFOAM case structure

**Key Concepts:**
- **FGM (Flamelet Generated Manifold)**: Table-based combustion modeling with neural network enhancement
- **EDC (Eddy Dissipation Concept)**: Detailed chemistry in turbulent flows
- **PaSR (Partially Stirred Reactor)**: Mixed combustion regimes
- **Multi-regime combustion**: Adaptive model selection based on flow conditions

## Flamelet Generated Manifold (FGM)

### Overview

The Flamelet Generated Manifold (FGM) approach reduces the dimensionality of combustion chemistry by pre-computing flamelet solutions and storing them in lookup tables. DeepFlame supports both traditional FGM tables and neural network-enhanced FGM (DeePFGM).

### Traditional FGM (flareFGM)

#### Model Description

Traditional FGM uses pre-computed flamelet libraries stored in multi-dimensional tables. The combustion state is described by a reduced set of control variables:

- **Mixture fraction (Z)**: Local fuel-oxidizer ratio
- **Progress variable (c)**: Combustion progress indicator
- **Variance terms**: Turbulence-chemistry interaction

#### Configuration

```foam
combustionModel  flareFGM;

flareFGMCoeffs
{
    nOmega_Yis        1;           // Number of progress variables
    omega_YiNames     ("CO");      // Species for progress variable
    scaledPV          true;        // Scale progress variable
    combustion        true;        // Enable combustion
    solveEnthalpy     true;        // Solve enthalpy equation
    flameletT         false;       // Read temperature from table
    relaxation        false;       // Relaxation iteration
    DpDt              false;       // Include material derivatives
    buffer            false;       // Buffer time for ignition
    Sct               0.7;         // Turbulent Schmidt number
    tablePath         "flare_CH4_SandiaD_4D.tbl";  // FGM table file
}
```

#### Table Format

FGM tables contain pre-computed flamelet solutions with dimensions:
- Mixture fraction (Z)
- Progress variable (c)
- Variance terms (Zvar, cvar)
- Enthalpy (Ha) - optional

#### Example Case: 2D Sandia Flame D

Based on DeepFlame example `dfLowMachFoam/fgm/twoD_SandiaD_flareFGM/`:

**Operating Conditions:**
- Fuel: CH4/air mixture
- Equivalence ratio: 1.0
- Pressure: 1 atm
- Domain: 2D computational domain

**Key Features:**
- 4D FGM table (Z, c, Zvar, cvar)
- Progress variable based on CO mass fraction
- Turbulent combustion with presumed PDF approach

### Neural Network-Enhanced FGM (DeePFGM)

#### Model Description

DeePFGM replaces traditional FGM table lookup with neural networks, offering:
- **Reduced memory requirements**: No large table storage
- **Improved accuracy**: Better interpolation of complex manifolds
- **Enhanced flexibility**: Adaptive to different operating conditions

#### Configuration

```foam
combustionModel  DeePFGM;

flareFGMCoeffs
{
    buffer            true;        // Buffer time enabled
    scaledPV          true;        // Scaled progress variables
    combustion        true;        // Combustion enabled
    ignition          true;        // Ignition enabled
    solveEnthalpy     false;       // Enthalpy not solved
    flameletT         false;       // Temperature from neural network
    relaxation        false;       // No relaxation iteration
    DpDt              false;       // No material derivatives
    ignBeginTime      0.2;         // Ignition start time
    ignDurationTime   1e-4;        // Ignition duration
    x0                0.0;         // Ignition center x-coordinate
    y0                0.0;         // Ignition center y-coordinate
    z0                0.005;       // Ignition center z-coordinate
    R0                0.004;       // Ignition region radius
    Sct               0.7;         // Turbulent Schmidt number
    bufferTime        0.4;         // Buffer time duration
    speciesName       ("CO");      // Progress variable species
}

DeePFGMCoeffs
{
    buffer            true;        // Buffer time enabled
    scaledPV          true;        // Scaled progress variables
    combustion        true;        // Combustion enabled
    ignition          true;        // Ignition enabled
    solveEnthalpy     false;       // Enthalpy not solved
    flameletT         false;       // Temperature from neural network
    relaxation        false;       // No relaxation iteration
    DpDt              false;       // No material derivatives
    ignBeginTime      0.2;         // Ignition start time
    ignDurationTime   1e-4;        // Ignition duration
    x0                0.0;         // Ignition center x-coordinate
    y0                0.0;         // Ignition center y-coordinate
    z0                0.005;       // Ignition center z-coordinate
    R0                0.004;       // Ignition region radius
    Sct               0.7;         // Turbulent Schmidt number
    bufferTime        0.4;         // Buffer time duration
    speciesName       ("CO");      // Progress variable species
}
```

#### Configuration Example: DeePFGM Setup

**Key Differences from Traditional FGM:**
- Neural network replaces table lookup
- Ignition parameters for controlled flame initiation
- Buffer time for numerical stability
- No external table file required

*Note: Specific DeePFGM example case not available in current assets*

## Eddy Dissipation Concept (EDC)

### Model Description

The Eddy Dissipation Concept (EDC) assumes that reaction occurs in small turbulent structures (fine scales) within the flow. Chemistry is solved in these fine-scale regions while the bulk flow sees only mixing.

### Configuration

```foam
combustionModel  EDC;

EDCCoeffs
{
    version v2005;  // EDC model version
}
```

### EDC Implementation Notes

*Note: Specific EDC example case not available in current assets. EDC can be configured using the combustionProperties settings shown above.*

## Partially Stirred Reactor (PaSR)

### Model Description

PaSR combines the eddy dissipation concept with detailed chemistry by assuming that fluid particles spend part of their time in well-mixed regions and part in reactive fine-scale structures.

### Configuration

```foam
combustionModel  PaSR;

PaSRCoeffs
{
    mixingScale
    {
        type            globalScale;
        globalScaleCoeffs
        {
            Cmix        0.01;
        }
    }

    chemistryScale
    {
        type            formationRate;
        formationRateCoeffs
        {
            // Formation rate parameters
        }
    }
}
```

### Chemistry Scale Options

#### Formation Rate
```foam
chemistryScale
{
    type  formationRate;
    formationRateCoeffs
    {
        // Parameters for formation rate scaling
    }
}
```

#### Global Conversion
```foam
chemistryScale
{
    type  globalConvertion;
    globalConvertionCoeffs
    {
        fuel      CH4;
        oxidizer  O2;
    }
}
```

### Mixing Scale Options

#### Global Scale
```foam
mixingScale
{
    type  globalScale;
    globalScaleCoeffs
    {
        Cmix  0.01;
    }
}
```

#### Kolmogorov Scale
```foam
mixingScale
{
    type  kolmogorovScale;
    kolmogorovScaleCoeffs
    {
        // Kolmogorov scale parameters
    }
}
```

#### Geometric Mean Scale
```foam
mixingScale
{
    type  geometriMeanScale;
    geometriMeanScaleCoeffs
    {
        // Geometric mean scale parameters
    }
}
```

#### Dynamic Scale
```foam
mixingScale
{
    type  dynamicScale;
    dynamicScaleCoeffs
    {
        ChiType  algebraic;
        Cd1      1.1;
        Cd2      0.8;
        Cp1      0.9;
        Cp2      0.72;
    }
}
```

## Multi-Regime Combustion

### Overview

DeepFlame supports multiple combustion models that can be selected based on flow conditions and computational requirements.

### Model Selection Guidelines

| Model | Best For | Computational Cost | Accuracy |
|-------|----------|-------------------|----------|
| **laminar** | Simple flows, validation | Low | High (detailed chemistry) |
| **EDC** | Turbulent flows with detailed chemistry | Medium-High | High |
| **PaSR** | Turbulent flows, moderate cost | Medium | Medium-High |
| **flareFGM** | Turbulent flames, fast computation | Low | Medium |
| **DeePFGM** | Complex flames, memory efficient | Low-Medium | High |

### Switching Between Models

Models can be changed by modifying the `combustionModel` entry in `constant/combustionProperties`. Some models require specific configuration files or additional setup.

## Advanced Configuration Options

### Progress Variable Definition

#### Single Species Progress Variable
```foam
nOmega_Yis      1;
omega_YiNames   ("CO");
```

#### Multiple Species Progress Variables
```foam
nOmega_Yis      2;
omega_YiNames   ("CO" "H2O");
```

### Ignition Control

#### Manual Ignition
```foam
ignition         true;
ignBeginTime     0.1;
ignDurationTime  0.0;
x0               0.0;
y0               0.0;
z0               0.0;
R0               0.0;
```

#### Buffer Time
```foam
buffer           true;
bufferTime       0.4;
```

### Enthalpy Treatment

#### Solve Enthalpy Equation
```foam
solveEnthalpy    true;
```

#### Read from Table/Network
```foam
solveEnthalpy    false;
flameletT        true;
```

## Validation and Best Practices

### Model Validation

1. **Compare against experimental data** when available
2. **Use simple cases** (1D flames) for initial validation
3. **Check conservation** of mass, energy, and species
4. **Monitor flame structure** and propagation speed

### Performance Considerations

1. **FGM models** offer best performance for complex geometries
2. **EDC/PaSR** provide highest accuracy for detailed chemistry
3. **Choose appropriate grid resolution** for each model
4. **Consider memory requirements** for large FGM tables

### Common Issues

#### FGM Table Not Found
**Symptoms:** Simulation fails with table file error
**Solution:** Verify `tablePath` points to correct FGM table file

#### Progress Variable Issues
**Symptoms:** Unphysical progress variable values
**Solution:** Check species selection and scaling parameters

#### Ignition Problems
**Symptoms:** Flame fails to ignite or ignites incorrectly
**Solution:** Adjust ignition parameters (location, time, duration)

## References

### DeepFlame Examples
- `dfLowMachFoam/fgm/twoD_SandiaD_flareFGM/` - Traditional FGM
- *DeePFGM and EDC examples not available in current assets*

### Literature
- van Oijen, J.A., de Goey, L.P.H. (2000). Modelling of premixed laminar flames using flamelet-generated manifolds. Combustion Science and Technology
- Byggstoyl, S., Magnussen, B.F. (1987). A model for hydrocarbon oxidation at high temperatures. Symposium on Combustion

## Next Steps

- [Configure combustion models](../simulation_setup/case_structure.md)
- [Set up boundary conditions](../simulation_setup/configuration_reference.md#boundary-conditions)
- [Run combustion simulations](../tools_and_utilities/solvers_overview.md#dfLowMachFoam)

---

**File:** docs/core_concepts/advanced_combustion_models.md
**Last Updated:** October 18, 2025
**Agent Version:** DeepFlame Agent v1.0+
**Review Status:** Generated from DeepFlame examples and documentation</content>
</xai:function_call />

<xai:function_call name="edit">
<parameter name="filePath">docs/index.md