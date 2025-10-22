# DeepFlame Troubleshooting Guide

**Overview:** Common issues and solutions for DeepFlame CFD simulations, focusing on documented problems and basic convergence guidance.

**Related Topics:**
- [Installation Guide](../simulation_setup/installation.md) - Setup and dependency issues
- [Performance Optimization](../tools_and_utilities/performance_optimization.md) - Performance-related problems
- [Configuration Reference](../simulation_setup/configuration_reference.md) - Parameter validation

**Prerequisites:**
- Basic understanding of OpenFOAM error messages
- Familiarity with CFD simulation workflows
- Access to DeepFlame installation logs

## Installation Issues

### Conda Environment Conflicts

#### Shared Library Errors
**Symptoms:** `libmkl_rt.so.2` shared library errors during Cantera installation

**Solution:** Create separate conda environment for Cantera installation
```bash
# Create new environment for Cantera
conda create -n cantera_env -c cantera cantera
```

**Configuration Notes:**
- Use `conda-forge` channel for Cantera installation
- Avoid mixing DeepFlame and Cantera environments

#### Missing Dependencies
**Symptoms:** `fmt` or `eigen` files cannot be found during compilation

**Solution:** Install missing packages in conda environment
```bash
conda install fmt eigen
```

### OpenFOAM Installation Issues

#### Ubuntu Distribution Template Error
**Symptoms:** `could not find a distribution template for Ubuntu/focal` during OpenFOAM installation

**Solution:** Refer to GitHub issue #54 for platform-specific installation instructions

**Status:** Solution documented in installation guide but implementation details not available.

## Solver Runtime Issues

### Wedge Patch Errors in Spray Cases

#### Fatal Error in Particle Templates
**Symptoms:** `Hitting a wedge patch should not be possible` error in dfSprayFoam

**Solution:** Comment out `FatalErrorIn` calls in `src/lagrangian/basic/particle/particleTemplates.C`

**Configuration Notes:**
- Affects wedge geometry cases
- Solution documented in OpenFOAM forum thread [2]
- Requires source code modification

### Convergence Problems

#### Courant Number Issues
**Symptoms:** Time step too large, simulation instability

**Solutions:**
- Reduce `maxCo` in controlDict
- Enable adaptive time stepping
- Check mesh quality

**Configuration Examples:**
```foam
controlDict
{
    maxCo           0.1;    // Conservative setting
    // maxCo        0.8;    // Commented out for stability
}
```

**Solver-Specific maxCo Values:**
- dfHighSpeedFoam: 0.01-0.1 (shock-sensitive)
- dfSprayFoam: 0.1-0.3 (particle coupling)
- dfLowMachFoam: 0.5-0.8 (stable flows)

#### Solver Tolerance Settings
**Symptoms:** Poor convergence, oscillating residuals

**Solutions:**
- Adjust relative and absolute tolerances
- Use appropriate convergence criteria

**Configuration Examples:**
```foam
fvSolution
{
    solvers
    {
        U
        {
            tolerance       1e-7;
            relTol          0.01;
        }
        p
        {
            tolerance       1e-5;
            relTol          0;
        }
    }
}
```

## Chemistry-Related Issues

### Cantera Mechanism Errors

**Status:** CanteraTorchProperties validation and error handling not fully documented.

**Known Issues:**
- YAML mechanism file format errors
- Species name mismatches
- Invalid thermodynamic data

**Configuration Notes:**
- Verify CanteraMechanismFile path
- Check mechanism file syntax
- Validate species names against boundary conditions

### DNN Inference Problems

**Status:** GPU detection and model loading issues not documented.

**Known Parameters:**
- GPU availability checking
- Model file format validation
- Memory allocation failures

**Configuration Notes:**
- Ensure PyTorch/PaddlePaddle GPU support
- Verify torchModel file exists
- Check coresPerNode settings

## Mesh Quality Issues

### Cell Quality Problems

**Status:** Mesh quality diagnostics and improvement strategies not documented.

**Symptoms:**
- Negative cell volumes
- High aspect ratio cells
- Poor orthogonal quality

**Potential Solutions:**
- Check mesh statistics with checkMesh
- Improve mesh generation parameters
- Use appropriate decomposition methods

### Boundary Condition Conflicts

**Status:** Boundary condition validation and conflict resolution not documented.

**Known Issues:**
- Inconsistent boundary types
- Missing boundary condition specifications
- Species mass fraction imbalances

## Parallel Computing Issues

### Decomposition Problems

**Status:** Domain decomposition failure modes not documented.

**Symptoms:**
- Load imbalance warnings
- Communication errors
- Memory allocation failures

**Configuration Notes:**
- Verify numberOfSubdomains matches MPI processes
- Check decomposition method (scotch/simple)
- Monitor load distribution

### GPU Multi-Node Issues

**Status:** Multi-node GPU configuration and troubleshooting not documented.

**Known Parameters:**
- coresPerNode must match physical cores
- GPU auto-detection limitations
- Load balancing algorithm selection

## Output and Post-Processing Issues

### File I/O Problems

**Status:** Output file corruption and I/O error handling not documented.

**Symptoms:**
- Incomplete output files
- Corrupted restart data
- Disk space exhaustion

**Configuration Notes:**
- Adjust writeInterval in controlDict
- Monitor disk space availability
- Check file permissions

### Post-Processing Errors

**Status:** ParaView and post-processing tool compatibility issues not documented.

**Known Issues:**
- Field name mismatches
- Time step availability
- Format conversion problems

## Performance-Related Issues

### Memory Exhaustion

**Status:** Memory scaling and optimization strategies not documented.

**Symptoms:**
- Out of memory errors
- System crashes during large cases
- Slow performance degradation

**Potential Solutions:**
- Reduce problem size
- Increase decomposition
- Use coarser meshes

### Slow Convergence

**Status:** Convergence acceleration techniques not documented.

**Symptoms:**
- Long run times
- Stagnant residuals
- Failed convergence

**Configuration Notes:**
- Adjust solver tolerances
- Modify relaxation factors
- Check boundary condition consistency

## GPU-Specific Issues

### GPU Detection Failures

**Status:** GPU hardware compatibility and driver issues not documented.

**Symptoms:**
- CUDA not available errors
- GPU memory allocation failures
- Performance worse than CPU

**Configuration Notes:**
- Verify PyTorch/PaddlePaddle GPU installation
- Check CUDA driver versions
- Test GPU availability with torch.cuda.is_available()

### Multi-GPU Load Imbalance

**Status:** GPU workload distribution problems not documented.

**Symptoms:**
- Some GPUs underutilized
- Load balancing warnings
- Performance scaling issues

**Configuration Notes:**
- Enable load balancing in CanteraTorchProperties
- Set appropriate coresPerNode values
- Monitor GPU utilization

## Error Code Reference

### Common OpenFOAM Error Codes

**Status:** Error code interpretation and systematic troubleshooting not documented.

**Known Error Patterns:**
- Floating point exceptions
- Segmentation faults
- Convergence failures

**Diagnostic Steps:**
- Check log files for detailed error messages
- Verify input file syntax
- Validate boundary conditions
- Test with simplified cases

## Diagnostic Procedures

### Basic Debugging Workflow

1. **Check Installation:** Verify all dependencies installed correctly
2. **Validate Input:** Run checkMesh and other OpenFOAM utilities
3. **Test Simple Case:** Start with minimal configuration
4. **Monitor Resources:** Check memory, CPU, and GPU usage
5. **Review Logs:** Examine detailed error messages

### Log File Analysis

**Status:** Log file interpretation and error pattern recognition not documented.

**Key Log Sections:**
- Solver initialization messages
- Convergence history
- Error backtraces
- Performance statistics

## Prevention Best Practices

### Pre-Simulation Checks

- Validate mesh quality with checkMesh
- Verify boundary condition consistency
- Test chemistry mechanism with simple cases
- Check GPU availability and memory
- Validate parallel decomposition

### Configuration Validation

- Use documented parameter ranges
- Compare against working example cases
- Test incrementally from simple to complex
- Monitor resource usage during development

## Advanced Troubleshooting

### Chemistry Debugging

**Status:** Chemistry solver debugging tools and techniques not documented.

**Potential Approaches:**
- Switch between CVODE and DNN solvers
- Use simplified mechanisms for testing
- Validate against known solutions

### Performance Profiling

**Status:** Performance profiling and bottleneck identification not documented.

**Potential Tools:**
- OpenFOAM profiling utilities
- GPU performance monitoring
- Memory usage tracking

---

**File:** docs/tools_and_utilities/troubleshooting.md
**Last Updated:** October 18, 2025
**Agent Version:** DeepFlame Agent v1.0+
**Review Status:** Based on limited troubleshooting information in DeepFlame docs - extensive gaps require developer input