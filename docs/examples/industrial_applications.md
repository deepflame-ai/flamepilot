# Industrial Applications and Lagrangian Spray Combustion

This section covers real-world DeepFlame applications including 3D spray combustion, industrial burners, and multi-phase combustion modeling using Lagrangian particle tracking.

## Overview

DeepFlame's `dfSprayFoam` solver enables simulation of complex spray combustion phenomena through Lagrangian particle tracking coupled with detailed chemistry. This capability is essential for:

- **Internal combustion engines** (spray injection, fuel-air mixing)
- **Industrial burners** (atomization, evaporation, combustion)
- **Aerospace propulsion** (fuel injection systems)
- **Fire safety** (spray suppression systems)

## Lagrangian Spray Modeling Fundamentals

### Particle Tracking Concepts

Lagrangian spray modeling tracks individual fuel droplets/particles through the computational domain, accounting for:

- **Momentum coupling**: Drag forces between particles and gas phase
- **Heat transfer**: Convective and radiative heat exchange
- **Mass transfer**: Evaporation and boiling processes
- **Breakup**: Primary and secondary atomization
- **Collision**: Particle-particle and particle-wall interactions

### Key Physical Models

#### Injection Models
- **Cone Injection**: Hollow-cone spray patterns (typical for pressure-swirl injectors)
- **Patch Injection**: Injection from boundary patches (fuel inlets)
- **Manual Injection**: User-defined particle properties

#### Breakup Models
- **Reitz-Diwakar**: Statistical breakup model for high Weber numbers
- **Reitz-KHRT**: Kelvin-Helmholtz/Rayleigh-Taylor instability model
- **TAB**: Taylor Analogy Breakup for low Weber numbers

#### Evaporation Models
- **Liquid Evaporation**: Diffusion-controlled evaporation
- **Liquid Evaporation Boil**: Includes boiling effects at superheat temperatures

## sprayCloudProperties Configuration

The `sprayCloudProperties` file controls all Lagrangian spray behavior. Here's a comprehensive configuration guide:

### Solution Settings

```cpp
solution
{
    active          true;           // Enable/disable spray calculation
    coupled         true;           // Two-way coupling (particles affect gas)
    transient       yes;            // Time-dependent particle tracking
    cellValueSourceCorrection on;   // Source term correction
    maxCo           0.3;            // Maximum Courant number for particles

    sourceTerms
    {
        schemes
        {
            rho             explicit 1;  // Density source
            U               explicit 1;  // Momentum source
            Yi              explicit 1;  // Species mass fractions
            h               explicit 1;  // Enthalpy
            radiation       explicit 1;  // Radiative heat transfer
        }
    }

    interpolationSchemes
    {
        rho             cell;        // Cell-center interpolation
        U               cellPoint;   // Cell-vertex interpolation for velocity
        thermo:mu       cell;        // Dynamic viscosity
        T               cell;        // Temperature
        Cp              cell;        // Specific heat
        kappa           cell;        // Thermal conductivity
        p               cell;        // Pressure
    }

    integrationSchemes
    {
        U               Euler;       // First-order velocity integration
        T               analytical;  // Analytical temperature integration
    }
}
```

### Constant Properties

```cpp
constantProperties
{
    T0              320;    // Initial particle temperature [K]
    rho0            1000;   // Liquid density placeholder [kg/m³]
    Cp0             4187;   // Specific heat placeholder [J/kg/K]
    constantVolume  false;  // Variable volume during evaporation
}
```

### Sub-Models Configuration

#### Particle Forces
```cpp
particleForces
{
    sphereDrag;     // Drag force based on spherical particles
    gravity;        // Gravitational force (optional)
}
```

#### Injection Models

**Cone Injection (Aachen Bomb example):**
```cpp
injectionModels
{
    model1
    {
        type            coneInjection;
        SOI             0;              // Start of injection [s]
        massTotal       6.0e-6;        // Total injected mass [kg]
        parcelBasisType mass;          // Injection based on mass
        injectionMethod disc;          // Disc-shaped injection area
        flowType        flowRateAndDischarge;
        dInner          0;              // Inner disc diameter [m]
        dOuter          1.9e-4;        // Outer disc diameter [m]
        duration        1.25e-3;       // Injection duration [s]
        position        (0 0.0995 0); // Injection position [m]
        direction       (0 -1 0);     // Injection direction (downward)
        parcelsPerSecond 20000000;    // Number of parcels per second

        flowRateProfile table          // Time-varying flow rate
        (
            (0              0.1272)
            (4.16667e-05    6.1634)
            // ... more time-flowrate pairs
        );

        Cd              constant 0.9;  // Discharge coefficient

        thetaInner      constant 0.0; // Inner cone angle [deg]
        thetaOuter      constant 10.0;// Outer cone angle [deg]

        sizeDistribution
        {
            type        RosinRammler;

            RosinRammlerDistribution
            {
                minValue        1e-06; // Minimum droplet diameter [m]
                maxValue        0.00015;// Maximum droplet diameter [m]
                d               0.00015;// Mean diameter [m]
                n               3;     // Spread parameter
            }
        }
    }
}
```

**Patch Injection (Sydney Burner example):**
```cpp
injectionModels
{
    model1
    {
        type             patchInjection;
        patchName        inletFuel;        // Boundary patch name
        duration         1;                // Injection duration [s]
        parcelsPerSecond 1100000;         // Number of parcels per second
        massTotal        0.24e-3;          // Total mass [kg]
        parcelBasisType  mass;
        flowRateProfile  constant 1;       // Constant flow rate
        SOI              0.0;              // Start of injection [s]
        U0               (0 0 24);        // Initial velocity [m/s]

        sizeDistribution
        {
            type        RosinRammler;

            RosinRammlerDistribution
            {
                minValue        5e-06;    // Minimum diameter [m]
                maxValue        0.0001;   // Maximum diameter [m]
                d               0.00002;  // Mean diameter [m]
                n               3;        // Spread parameter
            }
        }
    }
}
```

#### Other Sub-Models

```cpp
dispersionModel stochasticDispersionRAS;  // Turbulent dispersion

patchInteractionModel standardWallInteraction;  // Wall collision model

heatTransferModel RanzMarshall;  // Convective heat transfer

compositionModel singlePhaseMixture;  // Single-component liquid

phaseChangeModel liquidEvaporation;  // Evaporation model

surfaceFilmModel none;  // No surface film formation

atomizationModel none;  // No primary atomization

breakupModel ReitzDiwakar;  // Secondary breakup model

stochasticCollisionModel none;  // No particle collisions

radiation off;  // Radiation coupling disabled
```

## Aachen Bomb 3D Spray Combustion

The Aachen Bomb case demonstrates 3D spray combustion in a confined chamber, representing a benchmark for spray flame validation.

### Case Description

- **Geometry**: Cylindrical combustion chamber (diameter ~10cm, height ~20cm)
- **Fuel**: n-Heptane (C7H16) liquid spray injection
- **Injection**: Pressure-swirl injector with hollow-cone spray pattern
- **Combustion**: Laminar flame with detailed chemistry (one-step mechanism)
- **Physics**: Multi-phase flow, evaporation, combustion, heat transfer

### Key Configuration Features

#### Spray Configuration
- **Injection mass**: 6.0 μg total
- **Injection duration**: 1.25 ms
- **Spray cone angle**: 0-10°
- **Droplet size**: 1-150 μm (Rosin-Rammler distribution)
- **Injection velocity**: Time-varying profile (up to ~10 m/s)

#### Chemistry Setup
```cpp
// combustionProperties
combustionModel  laminar;

// CanteraTorchProperties
chemistry            on;
CanteraMechanismFile "C7_oneStep.yaml";
transportModel       "Mix";
```

### Expected Results

The simulation captures:
- **Spray penetration** and dispersion in the chamber
- **Droplet evaporation** and fuel vapor distribution
- **Flame ignition** and propagation
- **Heat release** and temperature evolution
- **Species distribution** (fuel, oxidizer, products)

### Post-Processing

Key quantities to analyze:
- Particle trajectories and size evolution
- Fuel vapor concentration contours
- Temperature and heat release fields
- Combustion efficiency metrics

## Sydney Spray Burner Industrial Application

The Sydney Spray Burner case represents a realistic industrial burner simulation with ethanol fuel spray combustion.

### Case Description

- **Geometry**: Industrial burner configuration with fuel inlet
- **Fuel**: Ethanol (C2H5OH) liquid spray
- **Injection**: Patch-based injection from fuel inlet boundary
- **Combustion**: EDC (Eddy Dissipation Concept) model
- **Physics**: Turbulent spray combustion with radiation

### Key Configuration Features

#### Spray Configuration
- **Injection mass**: 0.24 mg total
- **Injection duration**: 1.0 s
- **Injection velocity**: 24 m/s axial
- **Droplet size**: 5-100 μm (Rosin-Rammler distribution)
- **Parcels/second**: 1.1 million

#### Chemistry Setup
```cpp
// combustionProperties
combustionModel  EDC;

EDCCoeffs
{
    version v2005;
}

// CanteraTorchProperties
chemistry            on;
CanteraMechanismFile "ethanol66.yaml";
TorchSettings
{
    torch            off;  // CVODE chemistry integration
}
```

### Advanced Features

#### Turbulence-Chemistry Interaction
- **EDC Model**: Accounts for turbulence-chemistry coupling
- **Stochastic dispersion**: Turbulent dispersion of droplets
- **Radiation**: Radiative heat transfer (configured but disabled)

#### Boundary Conditions
- **Fuel inlet**: Patch injection boundary
- **Air inlet**: Co-flow air with turbulence
- **Outlet**: Pressure outlet
- **Walls**: No-slip with heat transfer

### Validation Metrics

The case provides validation data for:
- **Spray characteristics**: Penetration, cone angle, droplet sizes
- **Combustion efficiency**: Heat release rates, emissions
- **Thermal performance**: Flame temperatures, heat transfer
- **Flow field**: Velocity distributions, turbulence quantities

## Multi-Phase Combustion Modeling

### Coupling Mechanisms

DeepFlame implements full two-way coupling between Lagrangian particles and Eulerian gas phase:

#### Momentum Coupling
```cpp
// Source terms in momentum equation
∂(ρU)/∂t + ∇·(ρUU) = -∇p + ∇·τ + S_U

// S_U includes particle drag forces
S_U = Σ (drag_force / cell_volume)
```

#### Mass Coupling
```cpp
// Species mass fraction equations
∂(ρY_i)/∂t + ∇·(ρUY_i) = ∇·(ρD_i∇Y_i) + S_{Y_i}

// S_{Y_i} includes evaporation source
S_{Y_i} = Σ (evaporation_rate / cell_volume)
```

#### Energy Coupling
```cpp
// Enthalpy equation
∂(ρh)/∂t + ∇·(ρUh) = ∇·(κ∇T) + S_h

// S_h includes convective and radiative heat transfer
S_h = Σ (heat_transfer_rate / cell_volume)
```

### Particle Properties Tracked

The Lagrangian framework tracks 40+ properties per particle:

**Kinematic Properties:**
- Position, velocity, acceleration
- Mass, diameter, density
- Age, lifetime

**Thermal Properties:**
- Temperature, specific heat
- Enthalpy, thermal conductivity

**Composition Properties:**
- Liquid composition, vaporization rate
- Active liquids, phase change status

**Turbulence Properties:**
- Turbulent velocity fluctuations
- Turbulent time scales

**Breakup Properties:**
- Breakup model coefficients
- Child parcel information
- Oscillation equations

### Numerical Considerations

#### Time Step Control
- **Particle Courant number**: maxCo ≤ 0.3 for stability
- **Adaptive time stepping**: Based on particle and fluid time scales
- **Sub-cycling**: Multiple particle updates per fluid time step

#### Parallel Computing
- **Domain decomposition**: Particles follow domain boundaries
- **Load balancing**: Dynamic redistribution for uniform CPU load
- **Particle migration**: Efficient inter-processor communication

## Best Practices

### Setup Guidelines

1. **Mesh Resolution**: Ensure adequate resolution in spray regions (y+ < 100)
2. **Time Step**: Set based on particle relaxation time and injection frequency
3. **Parcel Number**: Balance statistical accuracy with computational cost
4. **Chemistry**: Choose appropriate mechanism complexity for the application

### Validation Approaches

1. **Spray Characteristics**: Compare penetration, cone angle, droplet sizes
2. **Combustion Metrics**: Heat release rates, flame temperatures, emissions
3. **Flow Field**: Velocity distributions, turbulence quantities
4. **Convergence**: Monitor residuals and conservation properties

### Performance Optimization

1. **Parcel Reduction**: Use representative parcels to reduce computational cost
2. **Adaptive Resolution**: Refine mesh in spray regions only
3. **Chemistry Integration**: Use DNN acceleration for complex mechanisms
4. **Parallel Scaling**: Optimize domain decomposition for load balancing

## Troubleshooting

### Common Issues

**Poor Spray Penetration:**
- Check injection velocity and cone angle settings
- Verify drag model coefficients
- Ensure proper boundary conditions

**Unphysical Evaporation:**
- Check temperature limits and phase change model
- Verify thermodynamic properties
- Validate heat transfer correlations

**Numerical Instability:**
- Reduce maxCo for particles
- Check time step restrictions
- Verify interpolation schemes

**Mass Conservation:**
- Monitor parcel mass and evaporation rates
- Check source term implementation
- Validate coupling coefficients

This comprehensive guide provides the foundation for implementing complex spray combustion simulations in DeepFlame, covering both fundamental concepts and practical applications.