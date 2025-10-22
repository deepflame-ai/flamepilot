# Undocumented Topics in DeepFlame ACE

**Status:** Tracking topics identified during Phase 1A analysis that require documentation but are not covered in DeepFlame source docs.

**Last Updated:** October 18, 2025

## Major Gaps Identified

### Advanced Combustion Models
- **FGM (Flamelet Generated Manifold)**: Complete absence in ACE docs
  - 6D FGM with neural network replacement (DeePFGM)
  - Table generation and interpolation methods
  - Progress variable definitions and scaling
  - Buffer time and ignition modeling
  - flareFGMCoeffs vs DeePFGMCoeffs differences

- **EDC (Eddy Dissipation Concept)**: Limited coverage
  - Transport effects in EDC model
  - Version differences (v2005)
  - Model coefficients and tuning

- **PaSR (Partially Stirred Reactor)**: Incomplete documentation
  - Chemistry scale formulations (formationRate vs globalConvertion)
  - Dynamic scale coefficients and ChiType settings
  - MixingScale variations (globalScale, kolmogorovScale, geometriMeanScale, dynamicScale)

### DNN Integration Details
- **PyTorch vs PaddlePaddle Differences**: Framework-specific configurations
  - Model file formats and loading mechanisms
  - Performance characteristics and benchmarking
  - Training vs inference workflow differences
  - GPU memory management variations

- **Multi-GPU Implementation**: Advanced GPU features
  - Load balancing algorithms (allAverage, headTail)
  - coresPerNode configuration for clusters
  - Memory management for large FGM tables
  - Scalability limitations and optimization

- **Neural Network Training**: Model development workflows
  - Data preparation and sampling strategies (canonical combustion configurations)
  - Training convergence criteria
  - Model validation and generalization studies
  - DF-ODENet model specifics

### Advanced Solver Features
- **dfSteadyFoam**: New steady-state solver (v1.6)
  - SIMPLE algorithm implementation
  - Convergence criteria and stability
  - Applicable combustion regimes

- **dfBuoyancyFoam**: Buoyancy effects modeling (v1.5)
  - Radiation model integration
  - Buoyancy source term formulation
  - Multi-regime combustion capabilities (infinitelyFastChemistry, eddyDissipationModel)

### Turbulence Models
- **LES (Large Eddy Simulation)**: Implementation details
  - Subgrid-scale modeling approaches
  - Wall modeling and boundary conditions
  - Filter width and resolution requirements

- **Advanced RANS Models**: WALE, dynamic Smagorinsky
  - Model coefficients and calibration
  - Near-wall treatment
  - Combustion-turbulence interactions

### Boundary Conditions
- **totalFlowRateAdvectiveDiffusion**: New BC implementation (v1.5)
  - Diffusion effects in boundary layers
  - Mass flow rate control
  - Species transport coupling

- **Radiation Boundary Conditions**: Surface radiation
  - Emissivity and absorptivity settings
  - Participating media effects
  - Coupling with flow solvers

### High-Speed Combustion
- **Advanced Flux Schemes**: HLLC, HLLCP, AUSMDV (v1.4)
  - Numerical stability and accuracy
  - Shock capturing capabilities
  - Multi-dimensional wave structures

- **Detonation Cellular Structure**: Physics and modeling
  - Triple point dynamics
  - Cell size correlations and evolution
  - Multi-phase detonation effects (water mist, droplets)

### Lagrangian Spray Modeling
- **Advanced Breakup Models**: ReitzDiwakar, ReitzKHRT
  - Model coefficients and physics (Cb, Cbag, Cstrip, Cs)
  - solveOscillationEq parameter effects
  - Validation against experimental data

- **Heat and Mass Transfer**: Interphase coupling
  - Evaporation models (liquidEvaporationBoil, RanzMarshall)
  - Multi-component fuel effects
  - Droplet temperature evolution and liquidCore tracking

- **Injection Modeling**: Complex injection patterns
  - coneInjection with flowRateProfile tables
  - RosinRammler size distribution parameters
  - Mass flow rate and discharge characteristics

### Real Fluid Properties
- **Equation of State**: PR/RK implementations
  - Thermodynamic property calculations
  - Phase equilibrium and critical points
  - Transport property corrections

- **Neural Network Thermophysical Properties**: DNN-enhanced properties
  - Property lookup table generation
  - Interpolation and extrapolation methods
  - Accuracy vs computational cost tradeoffs

### Performance Optimization
- **Chemistry Solver Load Balancing**: Dynamic algorithms
  - Workload distribution strategies
  - Communication overhead minimization
  - Scalability analysis and performance metrics

- **GPU Acceleration Details**: Beyond basic setup
  - AMGX library integration for PDE solving
  - Memory bandwidth optimization
  - Kernel fusion techniques
  - Mixed precision computing capabilities

- **FGM Table Memory Management**: Large table optimization
  - Memory scaling with table size quantification
  - Buffer management and caching strategies
  - Table compression and sparse storage methods
  - Multi-GPU table distribution approaches

- **DNN Memory Optimization**: Framework-specific memory handling
  - Batch processing configuration and sizing
  - GPU memory allocation strategies for inference
  - Memory pooling and reuse techniques
  - Out-of-core processing for large models

- **Parallel Decomposition Strategies**: Advanced domain splitting
  - Load balancing metrics and monitoring
  - Dynamic re-decomposition algorithms
  - Communication pattern optimization
  - Mesh quality effects on parallel performance

- **Chemistry Solver Performance Tuning**: Advanced ODE options
  - Asynchronous vs synchronous solving strategies
  - Adaptive tolerance algorithms
  - Preconditioning techniques
  - Jacobian reuse and updating strategies

### Troubleshooting and Error Diagnosis
- **Advanced Convergence Issues**: Beyond basic Courant number problems
  - Residual oscillation causes and solutions
  - Stagnation in iterative solvers
  - False convergence detection
  - Under-relaxation parameter optimization

- **Chemistry Solver Errors**: CanteraTorchProperties-specific issues
  - Mechanism file validation and error messages
  - Species boundary condition mismatches
  - Thermodynamic property calculation failures
  - ODE solver convergence problems

- **Mesh Quality Diagnostics**: Advanced checkMesh interpretation
  - Cell aspect ratio effects on convergence
  - Non-orthogonality impact on accuracy
  - Skewness and its relation to solver stability
  - Mesh refinement strategies for combustion

- **GPU Runtime Errors**: Hardware and driver-specific issues
  - CUDA out of memory error recovery
  - GPU kernel launch failures
  - Multi-GPU synchronization problems
  - Driver version compatibility issues

- **Parallel Computing Issues**: MPI and domain decomposition errors
  - Inter-process communication failures
  - Load imbalance quantification and correction
  - Domain interface boundary condition problems
  - Scalability bottlenecks identification

- **Boundary Condition Conflicts**: Advanced BC validation
  - totalFlowRateAdvectiveDiffusion setup and debugging
  - Radiation boundary condition coupling issues
  - Species conservation at boundaries
  - Pressure-velocity coupling at interfaces

- **Post-Processing Errors**: ParaView and data analysis issues
  - Field reconstruction from decomposed cases
  - Time series data consistency
  - Lagrangian particle data visualization
  - Statistical analysis of turbulent fields

- **File I/O and Data Management**: Large-scale simulation data handling
  - Checkpoint/restart file corruption recovery
  - Parallel I/O optimization strategies
  - Data compression and storage management
  - Long-term archival strategies

### Validation and Benchmarking
- **Benchmark Case Results**: Expected performance metrics
  - Taylor-Green Vortex convergence rates and statistics
  - HIT turbulence spectra and validation
  - Detonation wave speeds and cellular structures

- **Code Verification**: Numerical accuracy assessment
  - Order of accuracy studies for different schemes
  - Grid convergence analysis
  - Conservation property verification

### Configuration File Details
- **CanteraTorchProperties Advanced Options**:
  - TorchSettings parameter interactions
  - frozenTemperature and inferenceDeltaTime effects
  - splittingStrategy options and performance impact

- **combustionProperties Model Interactions**:
  - Cross-model parameter dependencies
  - ignition parameter effects (x0, y0, z0, R0, ignBeginTime)
  - speciesName usage in progress variable definitions

## Implementation Priorities

### High Priority (Phase 1B)
- FGM model complete documentation (flareFGM + DeePFGM)
- DNN integration comprehensive guide (PyTorch + PaddlePaddle)
- Solver capability matrix across all 6 solvers
- Installation troubleshooting expansion
- combustionProperties and CanteraTorchProperties reference

### Medium Priority (Phase 1C)
- Advanced turbulence models (LES, WALE, dynamic Smagorinsky)
- Lagrangian spray modeling complete guide
- Real fluid property implementations
- Performance optimization guides
- Benchmark case documentation

### Low Priority (Phase 2+)
- Specialized boundary conditions detailed usage
- Advanced numerical schemes implementation
- Code verification studies and results
- Multi-physics coupling technical details

## Notes
- All topics listed above were identified through systematic analysis of DeepFlame source documentation (RST files, README, example cases)
- Topics are prioritized based on user impact, question frequency, and feature complexity
- Documentation should be developed incrementally, starting with high-impact areas
- Cross-references to existing documentation should be maintained where possible
- Version-specific features (v1.4, v1.5, v1.6) should be clearly marked