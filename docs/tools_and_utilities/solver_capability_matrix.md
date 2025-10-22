# DeepFlame Solver Capability Matrix

**Overview:** Comprehensive comparison of DeepFlame CFD solvers across combustion models, turbulence approaches, DNN integration, and physical capabilities.

**Related Topics:**
- [Solvers Overview](../tools_and_utilities/solvers_overview.md) - Detailed solver descriptions
- [Advanced Combustion Models](../core_concepts/advanced_combustion_models.md) - Model implementations
- [DNN Integration](../core_concepts/dnn_integration.md) - Neural network acceleration
- [Turbulence Modeling](../core_concepts/turbulence_modeling.md) - Turbulence approaches

**Prerequisites:**
- Understanding of CFD fundamentals
- Knowledge of combustion physics
- Familiarity with OpenFOAM case structure

## Solver Overview Matrix

| Solver | Physics | Dimensions | Combustion Models | Turbulence Models | DNN Support | Lagrangian | Special Features |
|--------|---------|------------|-------------------|-------------------|-------------|------------|------------------|
| **df0DFoam** | 0D Reactor | 0D | CVODE, DNN | None | PyTorch, PaddlePaddle | No | Autoignition, kinetics validation |
| **dfLowMachFoam** | Low Mach Combustion | 1D-3D | All models | All models | PyTorch, PaddlePaddle | Optional | Most versatile, all combustion regimes |
| **dfHighSpeedFoam** | High-Speed Flows | 1D-2D | infinitelyFastChemistry | Limited | None | Yes | Shocks, detonations, real fluids |
| **dfSprayFoam** | Spray Combustion | 2D-3D | EDC, PaSR | RANS/LES | None | Yes | Fuel injection, evaporation |
| **dfSteadyFoam** | Steady-State Combustion | 2D-3D | All models | RANS/LES | PyTorch, PaddlePaddle | No | SIMPLE algorithm, convergence |
| **dfBuoyancyFoam** | Buoyancy-Driven Combustion | 2D-3D | EDC, PaSR | RANS/LES | PyTorch, PaddlePaddle | No | Radiation, natural convection |

## Combustion Model Compatibility

### Detailed Model Support

| Combustion Model | df0DFoam | dfLowMachFoam | dfHighSpeedFoam | dfSprayFoam | dfSteadyFoam | dfBuoyancyFoam |
|------------------|----------|---------------|-----------------|-------------|--------------|----------------|
| **laminar** | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ |
| **EDC** | ✗ | ✓ | ✗ | ✓ | ✓ | ✓ |
| **PaSR** | ✗ | ✓ | ✗ | ✓ | ✓ | ✓ |
| **flareFGM** | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ |
| **DeePFGM** | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ |
| **infinitelyFastChemistry** | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| **CVODE** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **DNN (PyTorch)** | ✓ | ✓ | ✗ | ✗ | ✓ | ✓ |
| **DNN (PaddlePaddle)** | ✓ | ✓ | ✗ | ✗ | ✓ | ✓ |

### Model Performance Characteristics

| Model | Accuracy | Speed | Memory | GPU Acceleration | Best For |
|-------|----------|-------|--------|------------------|----------|
| **laminar** | High | Low | Low | No | Simple flames, validation |
| **EDC** | High | Medium | Medium | No | Detailed chemistry, complex flows |
| **PaSR** | High | Medium | Medium | No | Turbulent flames, efficiency |
| **flareFGM** | Medium | High | High | No | Fast FGM with lookup tables |
| **DeePFGM** | Medium | High | Medium | Yes | Neural-enhanced FGM |
| **infinitelyFastChemistry** | Low | Very High | Low | No | Detonations, shocks |
| **CVODE** | High | Low | Low | No | Reference solutions |
| **DNN (PyTorch)** | High | Very High | Medium | Yes | Production runs, large cases |
| **DNN (PaddlePaddle)** | High | Very High | Medium | Yes | Production runs, large cases |

## Turbulence Model Support

### RANS Models

| Turbulence Model | df0DFoam | dfLowMachFoam | dfHighSpeedFoam | dfSprayFoam | dfSteadyFoam | dfBuoyancyFoam |
|------------------|----------|---------------|-----------------|-------------|--------------|----------------|
| **k-ε (standard)** | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **k-ε (RNG)** | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **k-ε (realizable)** | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **k-ω (SST)** | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **k-ω (BSL)** | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ |

### LES Models

| LES Model | df0DFoam | dfLowMachFoam | dfHighSpeedFoam | dfSprayFoam | dfSteadyFoam | dfBuoyancyFoam |
|-----------|----------|---------------|-----------------|-------------|--------------|----------------|
| **Smagorinsky** | ✗ | ✓ | ✗ | ✓ | ✓ | ✓ |
| **dynamic Smagorinsky** | ✗ | ✓ | ✗ | ✓ | ✓ | ✓ |
| **WALE** | ✗ | ✓ | ✗ | ✓ | ✓ | ✓ |
| **oneEqEddy** | ✗ | ✓ | ✗ | ✓ | ✓ | ✓ |

## DNN Integration Capabilities

### Framework Support

| Feature | PyTorch | PaddlePaddle |
|---------|---------|--------------|
| **Supported Solvers** | df0DFoam, dfLowMachFoam, dfSteadyFoam, dfBuoyancyFoam | df0DFoam, dfLowMachFoam, dfSteadyFoam, dfBuoyancyFoam |
| **GPU Acceleration** | ✓ | ✓ |
| **Multi-GPU** | ✓ | ✓ |
| **Load Balancing** | ✓ | ✓ |
| **Model Formats** | .pt | .pdparams |
| **Performance** | Excellent | Excellent |

### DNN Model Types

| Model Type | Chemistry | Turbulence | Applications |
|------------|-----------|------------|--------------|
| **Chemical Kinetics** | ✓ | ✗ | Fast reaction rates, complex mechanisms |
| **FGM Neural Networks** | ✓ | ✗ | Flamelet manifolds, progress variables |
| **Turbulence Closures** | ✗ | ✓ | Reynolds stresses, scalar fluxes |
| **Combined Models** | ✓ | ✓ | Full combustion-turbulence coupling |

## Physical Capabilities

### Flow Regimes

| Flow Regime | Mach Number | df0DFoam | dfLowMachFoam | dfHighSpeedFoam | dfSprayFoam | dfSteadyFoam | dfBuoyancyFoam |
|-------------|-------------|----------|---------------|-----------------|-------------|--------------|----------------|
| **Incompressible** | Ma < 0.3 | ✗ | ✓ | ✗ | ✓ | ✓ | ✓ |
| **Low Mach** | Ma ≈ 0.3-0.7 | ✗ | ✓ | ✗ | ✓ | ✓ | ✓ |
| **High Subsonic** | Ma ≈ 0.7-0.9 | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| **Transonic** | Ma ≈ 0.9-1.1 | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| **Supersonic** | Ma > 1.1 | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| **Hypersonic** | Ma > 5 | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |

### Multi-Phase Capabilities

| Feature | df0DFoam | dfLowMachFoam | dfHighSpeedFoam | dfSprayFoam | dfSteadyFoam | dfBuoyancyFoam |
|---------|----------|---------------|-----------------|-------------|--------------|----------------|
| **Lagrangian Particles** | ✗ | Optional | ✓ | ✓ | ✗ | ✗ |
| **Spray Injection** | ✗ | ✗ | ✓ | ✓ | ✗ | ✗ |
| **Evaporation** | ✗ | ✗ | ✓ | ✓ | ✗ | ✗ |
| **Breakup Models** | ✗ | ✗ | ✓ | ✓ | ✗ | ✗ |
| **Collision/Coalescence** | ✗ | ✗ | ✓ | ✓ | ✗ | ✗ |

### Advanced Physics

| Feature | df0DFoam | dfLowMachFoam | dfHighSpeedFoam | dfSprayFoam | dfSteadyFoam | dfBuoyancyFoam |
|---------|----------|---------------|-----------------|-------------|--------------|----------------|
| **Radiation** | ✗ | Optional | ✗ | Optional | Optional | ✓ |
| **Real Fluid Properties** | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| **Buoyancy** | ✗ | Optional | ✗ | ✗ | Optional | ✓ |
| **Shock Capturing** | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| **Moving Meshes** | ✗ | Optional | ✓ | ✗ | ✗ | ✗ |

## Performance Characteristics

### Computational Efficiency

| Solver | Relative Speed | Memory Usage | Scalability | GPU Benefit |
|--------|----------------|--------------|-------------|-------------|
| **df0DFoam** | Very Fast | Low | Excellent | High |
| **dfLowMachFoam** | Medium-Fast | Medium | Good | High |
| **dfHighSpeedFoam** | Fast | Medium | Good | None |
| **dfSprayFoam** | Slow | High | Limited | None |
| **dfSteadyFoam** | Medium | Medium | Good | High |
| **dfBuoyancyFoam** | Medium | Medium | Good | High |

### Recommended Use Cases

| Application | Primary Solver | Alternative | Key Features |
|-------------|----------------|-------------|--------------|
| **Chemical Kinetics Validation** | df0DFoam | - | CVODE vs DNN comparison |
| **1D Flame Propagation** | dfLowMachFoam | dfSteadyFoam | Flame speed, structure |
| **2D/3D Turbulent Flames** | dfLowMachFoam | dfSteadyFoam | FGM, EDC, PaSR |
| **Detonations** | dfHighSpeedFoam | - | Cellular structure, speed |
| **Shock-Flame Interactions** | dfHighSpeedFoam | - | Ignition, propagation |
| **Spray Combustion** | dfSprayFoam | dfLowMachFoam | Injection, evaporation |
| **Engine Combustion** | dfSprayFoam | dfLowMachFoam | Aachen bomb, burners |
| **Fires/Buoyancy** | dfBuoyancyFoam | dfLowMachFoam | Radiation, natural convection |
| **Steady Flames** | dfSteadyFoam | dfLowMachFoam | Design, optimization |

## Solver Selection Guide

### By Physics Requirements

**For Low-Speed Combustion:**
- Use **dfLowMachFoam** for most applications
- Choose **dfSteadyFoam** for steady-state solutions
- Select **dfBuoyancyFoam** for buoyancy/radiation effects

**For High-Speed Flows:**
- Use **dfHighSpeedFoam** for supersonic/hypersonic flows
- Required for detonations and shock interactions

**For Spray Combustion:**
- Use **dfSprayFoam** for Lagrangian spray modeling
- Essential for liquid fuel injection and evaporation

**For Kinetics Validation:**
- Use **df0DFoam** for 0D reactor studies
- Perfect for mechanism validation and autoignition

### By Computational Resources

**GPU Available:**
- Prefer DNN-accelerated solvers (dfLowMachFoam, df0DFoam with PyTorch/PaddlePaddle)
- Use DeePFGM for neural-enhanced FGM

**CPU Only:**
- Use CVODE chemistry with EDC/PaSR models
- Consider traditional FGM for speed

**Large Cases:**
- Use dfLowMachFoam with load balancing
- Enable multi-GPU for DNN acceleration

**Small Cases:**
- Use df0DFoam for rapid validation
- Consider dfHighSpeedFoam for 1D/2D studies

## Configuration Examples

### dfLowMachFoam with DeePFGM
```foam
combustionModel  DeePFGM;

TorchSettings
{
    torch             on;
    GPU               on;
    torchModel        "DNN_model.pt";
    coresPerNode      4;
}
```

### dfHighSpeedFoam with Detonations
```foam
combustionModel  infinitelyFastChemistry;

fluxScheme      HLLC;

CanteraTorchProperties
{
    chemistry       on;
    CanteraMechanismFile "H2_Li.yaml";
}
```

### dfSprayFoam with Injection
```foam
sprayCloudProperties
{
    injectionModels
    {
        model1
        {
            type            coneInjection;
            SOI             0;
            massTotal       6e-6;
        }
    }
    breakupModel   ReitzDiwakar;
    evaporationModel liquidEvaporationBoil;
}
```

## Validation and Best Practices

### Model Validation Strategy
1. **Start simple**: Use 0D/1D cases with df0DFoam/dfLowMachFoam
2. **Compare methods**: CVODE vs DNN for same conditions
3. **Check conservation**: Mass, energy, species balance
4. **Validate physics**: Flame speeds, ignition delays, detonation velocities

### Performance Optimization
1. **Choose appropriate model**: Balance accuracy vs speed
2. **Use GPU acceleration**: For DNN and large cases
3. **Optimize decomposition**: Load balancing for parallel runs
4. **Monitor convergence**: Adjust tolerances as needed

### Common Selection Errors
- **Wrong flow regime**: Using dfLowMachFoam for supersonic flows
- **Missing physics**: Forgetting Lagrangian particles in spray cases
- **Performance issues**: Using detailed chemistry without DNN acceleration
- **Convergence problems**: Wrong turbulence model for flow type

## References

### DeepFlame Examples
- `df0DFoam/zeroD_cubicReactor/H2/` - 0D autoignition validation
- `dfLowMachFoam/notorch/twoD_reactingTGV/` - TGV benchmark
- `dfLowMachFoam/fgm/twoD_SandiaD_DeePFGM/` - Neural FGM
- `dfHighSpeedFoam/oneD_detonationH2/` - Detonation physics
- `dfSprayFoam/aachenBomb/` - 3D spray combustion

### Literature
- Pope (2000) - Turbulent flows
- Poinsot & Veynante (2012) - Theoretical combustion
- van Oijen & de Goey (2000) - FGM methodology
- Byggstoyl & Magnussen (1987) - EDC model
- Kersey et al. (2010) - Shock-droplet interactions

---

**File:** docs/tools_and_utilities/solver_capability_matrix.md
**Last Updated:** October 18, 2025
**Agent Version:** DeepFlame Agent v1.0+
**Review Status:** Generated from solver configurations and examples