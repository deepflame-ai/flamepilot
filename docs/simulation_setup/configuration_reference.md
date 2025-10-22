# Configuration Reference Guide

**Overview:** Complete reference for all DeepFlame configuration parameters across CanteraTorchProperties, combustionProperties, and related dictionaries.

**Related Topics:**
- [Installation](installation.md) - Environment setup
- [Case Structure](case_structure.md) - Directory organization
- [DNN Integration](../core_concepts/dnn_integration.md) - Neural network configuration
- [Advanced Combustion Models](../core_concepts/advanced_combustion_models.md) - Combustion model parameters

## CanteraTorchProperties Dictionary

The `CanteraTorchProperties` file controls chemistry integration, transport properties, and DNN settings.

### Core Chemistry Settings

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `chemistry` | switch | on | Enable/disable chemical reactions |
| `CanteraMechanismFile` | string | - | Path to Cantera mechanism file (.yaml) |
| `transportModel` | string | "Mix" | Transport model: "Mix", "UnityLewis", "Multi", "mixture-averaged" |
| `inertSpecie` | string | "N2" | Inert species for transport calculations |
| `splittingStrategy` | switch | off | Enable operator splitting for chemistry |

### ODE Solver Settings

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `odeCoeffs.relTol` | scalar | 1e-6 | Relative tolerance for ODE solver |
| `odeCoeffs.absTol` | scalar | 1e-10 | Absolute tolerance for ODE solver |

**Notes:**
- For DNN training comparisons: use `relTol = 1e-15`, `absTol = 1e-24`
- For production runs: `relTol = 1e-6`, `absTol = 1e-10` provides good balance

### TorchSettings Subdictionary

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `torch` | switch | off | Enable DNN acceleration |
| `GPU` | switch | off | Use GPU for inference |
| `log` | switch | off | Enable DNN logging |
| `torchModel` | string | "" | Path to trained DNN model file |
| `frozenTemperature` | scalar | - | Temperature below which chemistry is frozen (K) |
| `inferenceDeltaTime` | scalar | - | Time step for DNN inference (s) |
| `coresPerNode` | integer | 4 | CPU cores per node for load balancing |

**Notes:**
- `frozenTemperature`: Prevents chemistry in cold regions
- `inferenceDeltaTime`: Controls DNN evaluation frequency
- `coresPerNode`: Set to actual cores for single node, or cores-per-node for multi-node

### Load Balancing Settings

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `loadbalancing.active` | switch | false | Enable dynamic load balancing |
| `loadbalancing.log` | switch | false | Enable load balancing logging |
| `loadbalancing.algorithm` | string | allAverage | Algorithm: "allAverage", "headTail" |

### Zero-Dimensional Reactor Settings

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `zeroDReactor.constantProperty` | string | - | Property held constant: "pressure", "volume" |

## combustionProperties Dictionary

The `combustionProperties` file controls combustion model selection and parameters.

### Combustion Model Selection

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `combustionModel` | string | laminar | Model: "laminar", "EDC", "PaSR", "flareFGM", "DeePFGM", "infinitelyFastChemistry" |

## EDC Model Configuration

### EDCCoeffs Subdictionary

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `version` | string | v2005 | EDC model version |

## PaSR Model Configuration

### PaSRCoeffs Subdictionary

#### Mixing Scale Settings

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `mixingScale.type` | string | globalScale | Scale type: "globalScale", "kolmogorovScale", "geometriMeanScale", "dynamicScale" |

##### Global Scale Coefficients

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `globalScaleCoeffs.Cmix` | scalar | 0.01 | Mixing time scale coefficient |

##### Kolmogorov Scale Coefficients

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `kolmogorovScaleCoeffs.Cmix` | scalar | 0.01 | Kolmogorov mixing coefficient |

##### Geometric Mean Scale Coefficients

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `geometriMeanScaleCoeffs.Cmix` | scalar | 0.01 | Geometric mean mixing coefficient |

##### Dynamic Scale Coefficients

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `dynamicScaleCoeffs.ChiType` | string | algebraic | Chi calculation: "algebraic", "transport" |
| `dynamicScaleCoeffs.transportChi` | switch | false | Use transport equation for Chi |
| `dynamicScaleCoeffs.Cd1` | scalar | 1.1 | Dynamic constant 1 |
| `dynamicScaleCoeffs.Cd2` | scalar | 0.8 | Dynamic constant 2 |
| `dynamicScaleCoeffs.Cp1` | scalar | 0.9 | Progress variable constant 1 |
| `dynamicScaleCoeffs.Cp2` | scalar | 0.72 | Progress variable constant 2 |

#### Chemistry Scale Settings

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `chemistryScale.type` | string | globalConvertion | Scale type: "formationRate", "globalConvertion" |

##### Global Conversion Coefficients

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `globalConvertionCoeffs.fuel` | string | CH4 | Fuel species name |
| `globalConvertionCoeffs.oxidizer` | string | O2 | Oxidizer species name |

##### Formation Rate Coefficients

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `formationRateCoeffs` | dict | - | Formation rate parameters (typically empty) |

## FGM Model Configuration

### flareFGMCoeffs Subdictionary

#### Table and Variable Settings

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `nOmega_Yis` | integer | 1 | Number of progress variables |
| `omega_YiNames` | list | ("CO") | Species names for progress variables |
| `scaledPV` | switch | false | Use scaled progress variables |
| `tablePath` | string | - | Path to FGM lookup table file |

#### Combustion Control

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `combustion` | switch | false | Enable chemical reactions |
| `solveEnthalpy` | switch | false | Solve enthalpy equation |
| `flameletT` | switch | false | Read temperature from table |
| `relaxation` | switch | false | Use relaxation for transport equations |
| `DpDt` | switch | false | Include material derivatives |

#### Ignition Settings

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `ignition` | switch | false | Enable ignition source |
| `ignBeginTime` | scalar | 0.0 | Ignition start time (s) |
| `ignDurationTime` | scalar | 0.0 | Ignition duration (s) |
| `x0` | scalar | 0.0 | Ignition center x-coordinate (m) |
| `y0` | scalar | 0.0 | Ignition center y-coordinate (m) |
| `z0` | scalar | 0.0 | Ignition center z-coordinate (m) |
| `R0` | scalar | 0.0 | Ignition region radius (m) |

#### Buffer and Transport

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `buffer` | switch | false | Enable buffer time |
| `bufferTime` | scalar | 0.0 | Buffer time duration (s) |
| `Sct` | scalar | 0.7 | Turbulent Schmidt number |

## sprayCloudProperties Dictionary

The `sprayCloudProperties` file controls Lagrangian spray modeling parameters.

### Solution Settings

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `solution.active` | switch | true | Enable spray calculation |
| `solution.coupled` | switch | true | Two-way coupling with gas phase |
| `solution.transient` | switch | yes | Time-dependent particle tracking |
| `solution.cellValueSourceCorrection` | switch | on | Source term correction |
| `solution.maxCo` | scalar | 0.3 | Maximum particle Courant number |

### Source Term Schemes

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `sourceTerms.schemes.rho` | string | explicit 1 | Density source scheme |
| `sourceTerms.schemes.U` | string | explicit 1 | Momentum source scheme |
| `sourceTerms.schemes.Yi` | string | explicit 1 | Species source scheme |
| `sourceTerms.schemes.h` | string | explicit 1 | Enthalpy source scheme |
| `sourceTerms.schemes.radiation` | string | explicit 1 | Radiation source scheme |

### Interpolation Schemes

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `interpolationSchemes.rho` | string | cell | Density interpolation |
| `interpolationSchemes.U` | string | cellPoint | Velocity interpolation |
| `interpolationSchemes.thermo:mu` | string | cell | Viscosity interpolation |
| `interpolationSchemes.T` | string | cell | Temperature interpolation |
| `interpolationSchemes.Cp` | string | cell | Heat capacity interpolation |
| `interpolationSchemes.kappa` | string | cell | Thermal conductivity interpolation |
| `interpolationSchemes.p` | string | cell | Pressure interpolation |

### Integration Schemes

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `integrationSchemes.U` | string | Euler | Velocity integration |
| `integrationSchemes.T` | string | analytical | Temperature integration |

### Constant Properties

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `constantProperties.T0` | scalar | 320 | Initial particle temperature (K) |
| `constantProperties.rho0` | scalar | 1000 | Liquid density placeholder (kg/m³) |
| `constantProperties.Cp0` | scalar | 4187 | Specific heat placeholder (J/kg/K) |
| `constantProperties.constantVolume` | switch | false | Variable volume during evaporation |

### Sub-Models

#### Particle Forces

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `particleForces` | list | sphereDrag | Force models: "sphereDrag", "gravity" |

#### Injection Models

##### Cone Injection

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `type` | string | coneInjection | Injection model type |
| `SOI` | scalar | 0 | Start of injection (s) |
| `massTotal` | scalar | - | Total injected mass (kg) |
| `parcelBasisType` | string | mass | Injection basis: "mass", "fixed" |
| `injectionMethod` | string | disc | Injection area shape |
| `flowType` | string | flowRateAndDischarge | Flow specification type |
| `dInner` | scalar | 0 | Inner disc diameter (m) |
| `dOuter` | scalar | - | Outer disc diameter (m) |
| `duration` | scalar | - | Injection duration (s) |
| `position` | vector | - | Injection position (m) |
| `direction` | vector | - | Injection direction |
| `parcelsPerSecond` | integer | - | Number of parcels per second |
| `Cd` | scalar | 0.9 | Discharge coefficient |
| `thetaInner` | scalar | 0.0 | Inner cone angle (deg) |
| `thetaOuter` | scalar | 10.0 | Outer cone angle (deg) |

##### Patch Injection

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `type` | string | patchInjection | Injection model type |
| `patchName` | string | - | Boundary patch name |
| `SOI` | scalar | 0.0 | Start of injection (s) |
| `parcelsPerSecond` | integer | - | Number of parcels per second |
| `massTotal` | scalar | - | Total injected mass (kg) |
| `parcelBasisType` | string | mass | Injection basis |
| `U0` | vector | - | Initial velocity (m/s) |

##### Size Distribution (Both Models)

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `sizeDistribution.type` | string | RosinRammler | Distribution type |
| `RosinRammlerDistribution.minValue` | scalar | 1e-06 | Minimum diameter (m) |
| `RosinRammlerDistribution.maxValue` | scalar | 0.00015 | Maximum diameter (m) |
| `RosinRammlerDistribution.d` | scalar | 0.00015 | Mean diameter (m) |
| `RosinRammlerDistribution.n` | scalar | 3 | Spread parameter |

#### Other Sub-Models

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `dispersionModel` | string | none | Turbulent dispersion: "none", "stochasticDispersionRAS" |
| `patchInteractionModel` | string | standardWallInteraction | Wall collision model |
| `heatTransferModel` | string | RanzMarshall | Convective heat transfer |
| `compositionModel` | string | singlePhaseMixture | Liquid composition model |
| `phaseChangeModel` | string | liquidEvaporation | Evaporation model |
| `surfaceFilmModel` | string | none | Surface film formation |
| `atomizationModel` | string | none | Primary atomization |
| `breakupModel` | string | ReitzDiwakar | Secondary breakup |
| `stochasticCollisionModel` | string | none | Particle collisions |
| `radiation` | switch | off | Radiation coupling |

### Model-Specific Coefficients

#### RanzMarshallCoeffs

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `BirdCorrection` | switch | true | Include Bird correction |

#### singlePhaseMixtureCoeffs

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `phases.liquid.*` | scalar | 1 | Liquid species mass fractions |

#### liquidEvaporationCoeffs

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `enthalpyTransfer` | string | enthalpyDifference | Enthalpy transfer model |
| `activeLiquids` | list | - | Active liquid species |

#### ReitzDiwakarCoeffs

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `solveOscillationEq` | switch | yes | Solve oscillation equation |
| `Cbag` | scalar | 6 | Bag breakup constant |
| `Cb` | scalar | 0.785 | Breakup constant |
| `Cstrip` | scalar | 0.5 | Stripping constant |
| `Cs` | scalar | 10 | Stripping efficiency |

#### ReitzKHRTCoeffs

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `solveOscillationEq` | switch | yes | Solve oscillation equation |
| `B0` | scalar | 0.61 | KH breakup constant |
| `B1` | scalar | 40 | RT breakup constant |
| `Ctau` | scalar | 1 | Time constant |
| `CRT` | scalar | 0.1 | RT breakup efficiency |
| `msLimit` | scalar | 0.2 | Mass stripping limit |
| `WeberLimit` | scalar | 6 | Weber number limit |

#### TABCoeffs

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `y0` | scalar | 0 | Initial distortion |
| `yDot0` | scalar | 0 | Initial distortion rate |
| `Cmu` | scalar | 10 | Turbulence constant |
| `Comega` | scalar | 8 | Frequency constant |
| `WeCrit` | scalar | 12 | Critical Weber number |

## Configuration Examples

### Basic CVODE Chemistry Setup

```foam
chemistry            on;
CanteraMechanismFile "gri30.yaml";
transportModel       "Mix";
odeCoeffs
{
    "relTol"         1e-6;
    "absTol"         1e-10;
}
inertSpecie          "N2";
TorchSettings
{
    torch            off;
}
```

### PyTorch DNN Acceleration

```foam
chemistry            on;
CanteraMechanismFile "Wu24sp.yaml";
transportModel       "Mix";
odeCoeffs
{
    "relTol"         1e-6;
    "absTol"         1e-10;
}
inertSpecie          "N2";
TorchSettings
{
    torch             on;
    GPU               on;
    log               on;
    torchModel        "DNN_model.pt";
    frozenTemperature 510;
    inferenceDeltaTime 1e-7;
    coresPerNode      8;
}
```

### EDC Combustion Model

```foam
combustionModel  EDC;
EDCCoeffs
{
    version v2005;
}
```

### PaSR Combustion Model

```foam
combustionModel  PaSR;
PaSRCoeffs
{
    mixingScale
    {
        type   globalScale;
        globalScaleCoeffs
        {
            Cmix  0.01;
        }
    }
    chemistryScale
    {
        type  globalConvertion;
        globalConvertionCoeffs
        {
            fuel CH4;
            oxidizer O2;
        }
    }
}
```

### FGM Combustion Model

```foam
combustionModel  flareFGM;
flareFGMCoeffs
{
    nOmega_Yis        1;
    omega_YiNames     ("CO");
    scaledPV          true;
    combustion        true;
    solveEnthalpy     true;
    flameletT         false;
    relaxation        false;
    DpDt              false;
    buffer            false;
    bufferTime        0.0;
    ignition          false;
    Sct               0.7;
    tablePath         "flare_CH4_SandiaD_4D.tbl";
}
```

### Lagrangian Spray Configuration

```foam
solution
{
    active          true;
    coupled         true;
    transient       yes;
    cellValueSourceCorrection on;
    maxCo           0.3;
}
constantProperties
{
    T0              320;
    rho0            1000;
    Cp0             4187;
    constantVolume  false;
}
subModels
{
    particleForces
    {
        sphereDrag;
    }
    injectionModels
    {
        model1
        {
            type            coneInjection;
            SOI             0;
            massTotal       6.0e-6;
            parcelBasisType mass;
            injectionMethod disc;
            dOuter          1.9e-4;
            duration        1.25e-3;
            position        (0 0.0995 0);
            direction       (0 -1 0);
            parcelsPerSecond 20000000;
            sizeDistribution
            {
                type        RosinRammler;
                RosinRammlerDistribution
                {
                    minValue        1e-06;
                    maxValue        0.00015;
                    d               0.00015;
                    n               3;
                }
            }
        }
    }
    breakupModel    ReitzDiwakar;
    heatTransferModel RanzMarshall;
    phaseChangeModel liquidEvaporation;
}
```

## Parameter Validation Guidelines

### Chemistry Parameters
- **Mechanism files**: Must be valid Cantera YAML format
- **Transport models**: "Mix" for most cases, "Multi" for detailed transport
- **ODE tolerances**: Lower values (1e-15/1e-24) only for DNN training validation

### DNN Parameters
- **GPU settings**: Ensure CUDA compatibility when GPU=on
- **Model files**: Must match framework (PyTorch .pt, PaddlePaddle .pdparams)
- **Frozen temperature**: Set based on ignition/extinction temperatures
- **Inference delta time**: Balance accuracy vs computational cost

### Combustion Model Parameters
- **FGM tables**: Must exist and match mechanism species
- **Progress variables**: Choose species with monotonic behavior
- **Scale coefficients**: Validate against experimental data
- **Ignition parameters**: Set appropriate for specific applications

### Spray Parameters
- **Parcel numbers**: Balance statistical accuracy vs computation
- **Size distributions**: Validate against experimental measurements
- **Injection rates**: Match experimental conditions
- **Breakup models**: Choose based on Weber/Reynolds number ranges

This comprehensive reference covers all major configuration parameters in DeepFlame. Always validate configurations against working examples and consult the DeepFlame source documentation for the most current parameter definitions.</content>
</xai:function_call/>
</xai:function_call name="edit">
<parameter name="filePath">docs/index.md