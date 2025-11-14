# DeepFlame Installation Guide

**Overview:** Complete installation instructions for DeepFlame CFD framework, including OpenFOAM, Cantera, PyTorch, and optional GPU acceleration components.

**Related Topics:**
- [Case Structure](case_structure.md) - Setting up simulation cases after installation
- [Chemical Mechanisms](../core_concepts/chemical_mechanisms.md) - Understanding reaction mechanisms
- [dfLowMachFoam Solver](../tools_and_utilities/solvers_overview.md#dfLowMachFoam) - Running combustion simulations

**Prerequisites:**
- Linux operating system (Ubuntu 18.04+, CentOS 7+, or compatible)
- GCC compiler (version 7+ recommended)
- Python 3.8+ (for conda environments)
- At least 8GB RAM, 20GB disk space
- Internet connection for downloads

**Estimated Installation Time:** 2-4 hours depending on system and options selected

## System Requirements

### Hardware Requirements
- **CPU:** Multi-core processor (4+ cores recommended)
- **RAM:** 8GB minimum, 16GB+ recommended for complex cases
- **Storage:** 20GB+ free space for installation and examples
- **GPU:** NVIDIA GPU with CUDA support (optional, for DNN acceleration)

### Software Prerequisites
- **Operating System:** Ubuntu 18.04+, CentOS 7+, or compatible Linux distribution
- **Compiler:** GCC 7+ with OpenMP support
- **Build Tools:** CMake 3.10+, GNU Make
- **Python:** 3.8+ with pip and conda support

## Step 1: Install OpenFOAM-7

DeepFlame requires OpenFOAM-7 as the base CFD framework. Choose one of the installation methods below based on your system.

### Option 1: Ubuntu/Debian Installation (Recommended)

For Ubuntu 18.04, 20.04, or compatible Debian-based systems:

```bash
# Add OpenFOAM repository
sudo sh -c "wget -O - https://dl.openfoam.org/gpg.key | apt-key add -"
sudo add-apt-repository http://dl.openfoam.org/ubuntu
sudo apt-get update

# Install OpenFOAM-7
sudo apt-get -y install openfoam7

# Install additional dependencies
sudo apt-get install build-essential cmake git ca-certificates \
    flex libfl-dev bison zlib1g-dev libboost-system-dev \
    libboost-thread-dev libopenmpi-dev openmpi-bin gnuplot \
    libreadline-dev libncurses-dev libxt-dev
```

**Note:** For Ubuntu 20.04+, you may encounter a "could not find a distribution template" error. See troubleshooting section below.

### Option 2: Source Installation

For systems without package repositories or custom OpenFOAM builds:

```bash
# Install system dependencies
sudo apt-get install build-essential cmake git ca-certificates \
    flex libfl-dev bison zlib1g-dev libboost-system-dev \
    libboost-thread-dev libopenmpi-dev openmpi-bin gnuplot \
    libreadline-dev libncurses-dev libxt-dev

# Download and extract OpenFOAM
cd $HOME
wget -O - http://dl.openfoam.org/source/7 | tar xz
wget -O - http://dl.openfoam.org/third-party/7 | tar xz
mv OpenFOAM-7-version-7 OpenFOAM-7
mv ThirdParty-7-version-7 ThirdParty-7

# Source environment and build
source OpenFOAM-7/etc/bashrc
./OpenFOAM-7/Allwmake -j$(nproc)
```

### Environment Configuration

After installation, configure OpenFOAM environment:

```bash
# For apt installation
echo "source /opt/openfoam7/etc/bashrc" >> ~/.bashrc

# For source installation
echo "source $HOME/OpenFOAM-7/etc/bashrc" >> ~/.bashrc

# Reload environment
source ~/.bashrc
```

**Verification:**
```bash
echo $FOAM_ETC  # Should show OpenFOAM path
which foamExec  # Should find OpenFOAM executables
```

## Step 2: Install Cantera and PyTorch

DeepFlame uses Cantera for chemical kinetics and PyTorch for neural network acceleration.

### Create Conda Environment

```bash
# Install Miniconda if not already installed
wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash Miniconda3-latest-Linux-x86_64.sh

# Create DeepFlame environment
conda create -n deepflame python=3.8
conda activate deepflame

# Install Cantera and PyTorch
conda install -c cantera libcantera-devel=2.6 cantera
pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
conda install pybind11 pkg-config
```

### CUDA-Enabled Installation (GPU Support)

For systems with NVIDIA GPUs:

```bash
# Create environment with CUDA support
conda create -n deepflame \
    pytorch torchvision torchaudio libcantera-devel easydict pybind11 pkg-config \
    -c pytorch -c nvidia -c cantera -c conda-forge
conda activate deepflame
```

**Verification:**
```bash
python -c "import cantera; print('Cantera version:', cantera.__version__)"
python -c "import torch; print('PyTorch version:', torch.__version__); print('CUDA available:', torch.cuda.is_available())"
```

## Step 3: Install DeepFlame

### Download and Configure

```bash
# Clone DeepFlame repository
git clone https://github.com/deepmodeling/deepflame-dev.git
cd deepflame-dev

# For submodules (WENO schemes, libROUNDSchemes)
git clone --recursive https://github.com/deepmodeling/deepflame-dev.git

# Configure for PyTorch
./configure.sh --use_pytorch
source ./bashrc
```

### Build and Install

```bash
# Build DeepFlame
./install.sh
```

**Expected Output:**
```
Compiling DeepFlame with PyTorch support...
deepflame (linked with libcantera) compiled successfully! Enjoy!!
```

### Verification

```bash
# Check DeepFlame environment
echo $DF_ROOT  # Should show deepflame-dev path

# Test basic functionality
which dfLowMachFoam  # Should find solver
dfLowMachFoam -help  # Should show help information
```

## Advanced Installation Options

### CVODE-Only Installation (No DNN)

For systems without PyTorch requirements:

```bash
# Install Cantera only
conda create -n df-notorch python=3.8
conda activate df-notorch
conda install -c conda-forge libcantera-devel

# Configure and install
cd deepflame-dev
./configure.sh
source ./bashrc
./install.sh
```

### GPU Acceleration with AMGX

For PDE solver acceleration on GPUs:

```bash
# Install AMGX library (follow NVIDIA AMGX documentation)
# Then configure DeepFlame
./configure.sh --amgx_dir /path/to/AMGX/ --libtorch_dir /path/to/libtorch/
source ./bashrc
./install.sh
```

**Expected Output:**
```
deepflame (linked with libcantera) compiled successfully!
select the GPU solver coupled with AMGx library to solve PDE
```

### CMake Build System

Alternative build system (experimental):

```bash
cd $DF_ROOT
cmake -B build
cd build
make install
```

### PaddlePaddle Framework

For PaddlePaddle DNN support instead of PyTorch:

1. Install PaddlePaddle following official documentation
2. Use standard PyTorch configuration (framework switching handled in model files)

### ARM Architecture Support

For ARM-based systems (e.g., Apple Silicon, AWS Graviton):

1. Download ARM-specific OpenFOAM configuration files
2. Replace OpenFOAM bashrc and wmake rules
3. Follow standard compilation procedure

## Post-Installation Configuration

### Environment Setup

Add to your `~/.bashrc`:

```bash
# OpenFOAM
source /opt/openfoam7/etc/bashrc

# DeepFlame
source $HOME/deepflame-dev/bashrc

# Conda environment
conda activate deepflame
```

### Path Verification

```bash
# Check all paths are set correctly
echo "OpenFOAM: $FOAM_ETC"
echo "DeepFlame: $DF_ROOT"
echo "Cantera: $(python -c 'import cantera; print(cantera.__file__)')"
echo "PyTorch: $(python -c 'import torch; print(torch.__file__)')"
```

## Troubleshooting

### OpenFOAM Installation Issues

#### "Could not find a distribution template" Error

**Symptoms:** OpenFOAM installation fails on Ubuntu 20.04+
**Solution:**
```bash
# Manual repository addition
sudo sh -c "echo 'deb http://dl.openfoam.org/ubuntu focal main' > /etc/apt/sources.list.d/openfoam.list"
sudo apt-key adv --keyserver keyserver.ubuntu.com --recv-keys 23CA4A47
sudo apt-get update
sudo apt-get install openfoam7
```

#### Missing Dependencies

**Symptoms:** Compilation errors during OpenFOAM build
**Solution:**
```bash
sudo apt-get install libptscotch-dev libscotch-dev \
    libparmetis-dev libmetis-dev
```

### Cantera/PyTorch Issues

#### Library Path Problems

**Symptoms:** "libmkl_rt.so.2 not found" errors
**Solution:**
```bash
cd ~/miniconda3/envs/deepflame/lib
ln -s libmkl_rt.so.1 libmkl_rt.so.2
```

#### CUDA Compatibility

**Symptoms:** PyTorch CUDA not available
**Solution:**
- Check NVIDIA driver version: `nvidia-smi`
- Verify CUDA toolkit compatibility
- Reinstall PyTorch with correct CUDA version

### DeepFlame Build Issues

#### Missing fmt/eigen Libraries

**Symptoms:** Build fails with missing library errors
**Solution:**
```bash
conda install fmt eigen
```

#### Compilation Errors

**Symptoms:** Various compilation failures
**Solutions:**
1. Ensure all dependencies are installed
2. Check OpenFOAM environment is sourced
3. Verify conda environment is activated
4. Clean and rebuild: `wclean all && wmake`

### Runtime Issues

#### Solver Not Found

**Symptoms:** "Command not found" for dfLowMachFoam
**Solution:**
```bash
# Check PATH
echo $PATH | grep -o 'deepflame'
# Re-source environment
source $DF_ROOT/bashrc
```

#### Library Loading Errors

**Symptoms:** Runtime library errors
**Solution:**
```bash
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib:$LD_LIBRARY_PATH
```

## Testing Installation

### Basic Functionality Test

```bash
# Test OpenFOAM
foamExec icoFoam -help

# Test DeepFlame
dfLowMachFoam -help

# Test Cantera integration
python -c "import cantera; gas = cantera.Solution('gri30.yaml'); print('Cantera OK')"
```

### Example Case Test

```bash
# Run a simple test case
cd $DF_ROOT/examples/df0DFoam/zeroD_cubicReactor/H2/cvodeIntegrator
./Allrun

# Check for successful completion
tail -20 log.df0DFoam
```

## Platform-Specific Notes

### Ubuntu 18.04/20.04
- Use apt installation for OpenFOAM
- May need to resolve repository issues (see troubleshooting)

### CentOS/RHEL 7+
```bash
# Install dependencies
sudo yum install gcc gcc-c++ make cmake git flex bison zlib-devel \
    boost-devel openmpi-devel readline-devel ncurses-devel

# OpenFOAM source installation recommended
```

### WSL (Windows Subsystem for Linux)
- Full Linux compatibility
- May need additional Windows-side configuration for GPU access

### Cluster/HPC Systems
- Use module systems if available
- Consider shared installations
- Configure parallel environments properly

## Version Compatibility

### Tested Configurations
- **OpenFOAM:** 7.x series
- **Cantera:** 2.6.x (libcantera-devel)
- **PyTorch:** 1.12+ with CUDA 11.8
- **GCC:** 7-11
- **Python:** 3.8-3.10

### Known Limitations
- OpenFOAM-8/9/10: May require modifications
- Cantera 3.0+: Not yet tested
- ARM architectures: Experimental support

## Getting Help

### Documentation Resources
- [DeepFlame GitHub](https://github.com/deepmodeling/deepflame-dev)
- [OpenFOAM Documentation](https://openfoam.org/documentation/)
- [Cantera Documentation](https://cantera.org/documentation/)
- [PyTorch Documentation](https://pytorch.org/docs/)

### Community Support
- [DeepFlame Issues](https://github.com/deepmodeling/deepflame-dev/issues)
- [OpenFOAM Forums](https://www.cfd-online.com/Forums/openfoam/)
- [Cantera Users Group](https://groups.google.com/g/cantera-users)

### Common Issues Database
- Check existing GitHub issues before reporting
- Include system information and error messages
- Provide minimal reproducible examples

## Next Steps

After successful installation:

1. **[Set up your first case](case_structure.md)**
2. **[Learn about chemical mechanisms](../core_concepts/chemical_mechanisms.md)**
3. **[Run basic combustion simulations](../tools_and_utilities/solvers_overview.md#dfLowMachFoam)**
4. **[Explore example cases](../examples/industrial_applications.md#premixed-flames)**

---

**File:** docs/simulation_setup/installation.md
**Last Updated:** October 18, 2025
**Agent Version:** DeepFlame Agent v1.0+
**Review Status:** Generated from DeepFlame install.rst v1.6</content>
</xai:function_call />

<xai:function_call name="write">
<parameter name="filePath">docs/undocumented_topics.md