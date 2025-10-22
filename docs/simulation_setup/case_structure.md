# OpenFOAM/DeepFlame Case Structure

**Overview:** Understanding the directory structure and file organization required for DeepFlame CFD simulations, following OpenFOAM conventions.

**Related Topics:**
- [Boundary Conditions](../simulation_setup/configuration_reference.md#boundary-conditions) - Setting up BCs for combustion
- [Initial Conditions](../simulation_setup/case_structure.md#initial-conditions) - Configuring starting fields
- [dfLowMachFoam Solver](../tools_and_utilities/solvers_overview.md#dfLowMachFoam) - Running combustion simulations

**Prerequisites:**
- Basic understanding of OpenFOAM directory structure
- Familiarity with CFD case setup

**Quick Reference:**
- `system/` directory: Solver settings, mesh generation, decomposition
- `constant/` directory: Physical properties, mesh, chemistry settings
- `0/` directory: Initial and boundary conditions
- Time directories: Solution output at different time steps

## Detailed Content

### Standard OpenFOAM Directory Structure

Every DeepFlame case follows this structure:

```
case_name/
├── 0/                    # Initial and boundary conditions
│   ├── U                 # Velocity field
│   ├── p                 # Pressure field
│   ├── T                 # Temperature field
│   ├── Ydefault          # Default species mass fractions
│   └── [species fields]  # Individual species (CH4, O2, CO2, etc.)
├── constant/             # Physical properties and mesh
│   ├── polyMesh/         # Computational mesh
│   ├── chemistryProperties    # Chemical mechanism settings
│   ├── combustionProperties   # Combustion model settings
│   ├── thermophysicalProperties # Thermodynamic properties
│   └── CanteraTorchProperties # Cantera integration settings
├── system/               # Solver configuration
│   ├── controlDict       # Simulation control parameters
│   ├── fvSchemes         # Numerical schemes
│   ├── fvSolution        # Linear solver settings
│   └── decomposeParDict  # Parallel decomposition (optional)
└── [time directories]/   # Solution output (created during run)
```

### Key Configuration Files

#### system/controlDict
Controls simulation execution:

```foam
FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    location    "system";
    object      controlDict;
}

application     dfLowMachFoam;
startFrom       startTime;
startTime       0;
stopAt          writeNow;        // For setup verification
// stopAt          endTime;      // For production runs
endTime         0.01;
deltaT          1e-6;
writeControl    timeStep;
writeInterval   100;
purgeWrite      0;
writeFormat     ascii;
writePrecision  6;
writeCompression off;
timeFormat      general;
timePrecision   6;
runTimeModifiable true;
```

#### constant/CanteraTorchProperties
Configures Cantera integration:

```foam
FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    location    "constant";
    object      CanteraTorchProperties;
}

CanteraMechanismFile "/absolute/path/to/mechanism.yaml";
CanteraTorchDevice cpu;
chemistrySolver ode;
odeSolver cvode;
```

#### 0/Ydefault (Essential for DeepFlame)
Default species mass fractions:

```foam
FoamFile
{
    version     2.0;
    format      ascii;
    class       volScalarField;
    location    "0";
    object      Ydefault;
}

dimensions      [0 0 0 0 0 0 0];
internalField   uniform 0;
boundaryField
{
    inlet
    {
        type            fixedValue;
        value           uniform 0;
    }
    outlet
    {
        type            zeroGradient;
    }
    walls
    {
        type            zeroGradient;
    }
}
```

## Common Issues

### Missing Required Directories
**Symptoms:** "Cannot find file" errors during case setup
**Causes:** Incomplete directory structure
**Solutions:**
1. Create all required subdirectories (0/, constant/, system/)
2. Copy template files from similar cases
3. Use `foamCloneCase` for starting from existing cases

### Incorrect File Permissions
**Symptoms:** "Permission denied" errors
**Causes:** Files not readable/writable
**Solutions:**
1. Check file permissions: `chmod 644 *.dict`
2. Ensure directories are executable: `chmod 755 */`
3. Verify ownership matches user running simulation

### Path Reference Issues
**Symptoms:** "Cannot open file" for mechanism files
**Causes:** Relative paths in CanteraTorchProperties
**Solutions:**
1. Always use absolute paths for mechanism files
2. Verify file exists and is readable
3. Check path syntax (should start with /)

## Best Practices

### Case Organization
- Use descriptive case names (e.g., `premixed_CH4_air_phi_1.0`)
- Keep cases in organized directory structure
- Document case parameters in README files

### File Management
- Use consistent naming conventions
- Comment complex parameter settings
- Version control case files with git

### Validation Steps
- Run `checkMesh` before combustion simulations
- Verify boundary conditions with `checkYPlus` (if applicable)
- Test chemistry setup with small time steps first

## Validation Checklist

Before running DeepFlame simulations, verify:
- [ ] All required directories exist (0/, constant/, system/)
- [ ] Mesh is properly generated and checked
- [ ] All boundary conditions are properly defined
- [ ] Chemical mechanism file exists and path is absolute
- [ ] Thermophysical properties are consistent
- [ ] Initial conditions are physically reasonable
- [ ] Solver settings match problem physics

## References

- OpenFOAM User Guide: Case structure and file organization
- DeepFlame Documentation: Required files for combustion cases
- Cantera Documentation: Mechanism file formats

**Next Steps:**
- [Setting Boundary Conditions](../simulation_setup/configuration_reference.md#boundary-conditions)
- [Configuring Chemistry](../core_concepts/chemical_mechanisms.md)
- [Running Your First Simulation](../tools_and_utilities/solvers_overview.md#dfLowMachFoam)

---

**File:** docs/simulation_setup/case_structure.md
**Last Updated:** October 18, 2025
**Agent Version:** DeepFlame Agent v1.0+
**Review Status:** Human reviewed</content>
</xai:function_call/><xai:function_call name="write">
<parameter name="filePath">docs/troubleshooting/convergence_issues.md