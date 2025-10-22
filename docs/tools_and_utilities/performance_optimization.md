# DeepFlame Performance Optimization Guide

**Overview:** Advanced performance tuning strategies for DeepFlame CFD simulations, focusing on GPU acceleration, load balancing, and memory optimization.

**Related Topics:**
- [DNN Integration](../core_concepts/dnn_integration.md) - Neural network acceleration setup
- [Solver Capability Matrix](../tools_and_utilities/solver_capability_matrix.md) - Performance characteristics by solver
- [Configuration Reference](../simulation_setup/configuration_reference.md) - Performance-related parameters

**Prerequisites:**
- Understanding of parallel computing concepts
- Familiarity with GPU computing
- Knowledge of OpenFOAM decomposition methods

## GPU Acceleration

### DNN Inference GPU Configuration

#### PyTorch GPU Setup
```foam
TorchSettings
{
    torch             on;
    GPU               on;
    log               on;
    torchModel        "DNN_model.pt";
    coresPerNode      4;
}
```

#### PaddlePaddle GPU Setup
```foam
TorchSettings
{
    torch             on;
    GPU               on;
    log               on;
    torchModel        "DNN_model.pdparams";
    coresPerNode      4;
}
```

**Configuration Notes:**
- GPU acceleration is available for PyTorch and PaddlePaddle frameworks
- GPU usage is auto-detected
- `coresPerNode` should match actual CPU cores per node

### PDE Solver GPU Acceleration (AMGX)

**Status:** Mentioned in installation documentation but implementation details not available in current docs.

**Known Requirements:**
- Requires AMGX library compilation
- GPU-accelerated linear solver for PDE systems
- Expected to accelerate pressure-velocity coupling

**Configuration:** Not documented in available DeepFlame docs.

## Load Balancing Strategies

### Multi-GPU Load Balancing

#### Available Algorithms
```foam
loadbalancing
{
    active           true;
    log              false;
    algorithm        allAverage;  // headTail also available
}
```

**Algorithm Options:**
- `allAverage`: Distributes work evenly across all GPUs
- `headTail`: [Implementation details not documented]

**Configuration Guidelines:**
- Set `active true` for multi-GPU setups
- `coresPerNode` should match physical cores per compute node
- Logging can be enabled with `log true` for debugging

### Chemistry Load Balancing

**Status:** Basic load balancing implemented but advanced strategies not documented.

**Available Options:**
- Synchronous chemistry solving
- Asynchronous chemistry solving (mentioned but not detailed)

**Configuration:**
```foam
splittingStrategy    synchronous;  // asynchronous also available
```

## Memory Optimization

### FGM Table Memory Management

**Status:** FGM table memory optimization strategies not documented in current DeepFlame docs.

**Known Issues:**
- Large FGM tables can consume significant memory
- Memory scaling with table size not quantified
- Buffer management strategies not specified

**Potential Optimizations:** [To be determined by DeepFlame developers]

### DNN Memory Optimization

**Status:** DNN memory optimization not covered in current documentation.

**Known Parameters:**
- Batch processing for inference
- GPU memory allocation strategies

**Configuration:** [Implementation details not available]

## Chemistry Solver Performance Tuning

### ODE Solver Tolerances

#### Training vs Production Tolerances
```foam
odeCoeffs
{
    "relTol"         1e-6;    // Production: 1e-6, Training: 1e-15
    "absTol"         1e-10;   // Production: 1e-10, Training: 1e-24
}
```

**Tolerance Guidelines:**
- Use loose tolerances (1e-6/1e-10) for production runs
- Tight tolerances (1e-15/1e-24) required only for network training validation
- Default values: 1e-9 relative, 1e-15 absolute

### Inference Time Step Control

```foam
TorchSettings
{
    inferenceDeltaTime  1e-7;  // Controls DNN evaluation frequency
}
```

**Time Step Considerations:**
- Smaller values increase accuracy but reduce performance
- Should match chemical time scales
- Balance between accuracy and computational cost

## Parallel Decomposition Optimization

### Domain Decomposition Methods

#### Scotch Decomposition (Recommended)
```foam
method          scotch;

numberOfSubdomains 4;
```

#### Simple Geometric Decomposition
```foam
method          simple;

simpleCoeffs
{
    n               (4 1 1);  // Domain subdivision
    delta           0.001;    // Balancing tolerance
}
```

**Decomposition Strategies:**
- `scotch`: Graph-based decomposition (recommended for complex geometries)
- `simple`: Geometric subdivision (good for structured meshes)
- `hierarchical`: Multi-level decomposition

### Load Balancing in Parallel Runs

**Status:** Parallel load balancing strategies not fully documented.

**Known Parameters:**
- `numberOfSubdomains` should match total MPI processes
- Domain decomposition affects communication overhead
- Load imbalance can occur with non-uniform meshes

**Optimization Tips:**
- Match `numberOfSubdomains` to available CPU cores
- Use `scotch` for optimal load distribution
- Monitor communication overhead in large-scale runs

## Time Stepping Optimization

### Adaptive Time Stepping

```foam
controlDict
{
    deltaT          1e-7;     // Initial time step
    maxDeltaT       1e-04;    // Maximum allowed time step
    // maxCo        0.8;     // Courant number limit (commented out)
}
```

**Time Step Control:**
- `deltaT`: Initial time step size
- `maxDeltaT`: Upper limit for adaptive stepping
- `maxCo`: Courant number constraint (when enabled)

### Output Frequency Optimization

```foam
writeControl    timeStep;
writeInterval   0.0001;  // Output every 0.0001 time units
```

**I/O Optimization:**
- Balance output frequency with storage requirements
- Use larger intervals for production runs
- Consider restart capability requirements

## Performance Monitoring

### Chemistry Solver Logging

```foam
TorchSettings
{
    log               on;    // Enable performance logging
}
```

### Load Balancing Monitoring

```foam
loadbalancing
{
    active           true;
    log              true;   // Enable load balancing logs
}
```

**Monitoring Capabilities:**
- Chemistry solver performance logs
- Load balancing distribution information
- GPU utilization tracking

## Known Performance Limitations

### Current Gaps in Documentation

**Undocumented Areas:**
- Memory scaling with problem size
- Optimal GPU configurations for different problem types
- Load balancing efficiency metrics
- FGM table size vs performance trade-offs
- Multi-node scaling characteristics

**Performance Characteristics by Solver:**
- df0DFoam: Excellent parallel scaling
- dfLowMachFoam: Good GPU acceleration potential
- dfHighSpeedFoam: Limited GPU support
- dfSprayFoam: High memory requirements for Lagrangian tracking

## Best Practices

### GPU Computing
1. **Verify GPU Availability**: Ensure PyTorch/PaddlePaddle can detect GPUs
2. **Match Core Count**: Set `coresPerNode` to actual CPU cores
3. **Monitor Memory**: Watch for GPU memory exhaustion
4. **Use Appropriate Batch Sizes**: Balance memory usage with throughput

### Load Balancing
1. **Enable for Multi-GPU**: Always use load balancing with multiple GPUs
2. **Choose Algorithm**: `allAverage` for most cases
3. **Monitor Distribution**: Enable logging to verify load balance
4. **Scale with Problem Size**: Adjust based on domain complexity

### Memory Management
1. **Monitor Usage**: Track memory consumption during runs
2. **Optimize Tolerances**: Use production tolerances for large cases
3. **Consider Decomposition**: Balance communication vs computation
4. **Plan for FGM Tables**: Account for memory requirements of large tables

## Troubleshooting Performance Issues

### Common Performance Problems

#### Slow Chemistry Solving
**Symptoms:** Long run times, high CPU usage
**Solutions:**
- Enable GPU acceleration if available
- Adjust ODE tolerances for production runs
- Check load balancing configuration

#### Memory Exhaustion
**Symptoms:** Out of memory errors, system crashes
**Solutions:**
- Reduce domain size or increase decomposition
- Use looser tolerances
- Enable memory optimization features (if available)

#### Load Imbalance
**Symptoms:** Some processes finish much later than others
**Solutions:**
- Verify decomposition method
- Check mesh quality and distribution
- Adjust load balancing algorithm

#### GPU Underutilization
**Symptoms:** Low GPU usage, slow inference
**Solutions:**
- Verify GPU detection
- Check batch size configuration
- Ensure proper GPU memory allocation

---

**File:** docs/tools_and_utilities/performance_optimization.md
**Last Updated:** October 18, 2025
**Agent Version:** DeepFlame Agent v1.0+
**Review Status:** Based on available DeepFlame documentation - many areas require developer input