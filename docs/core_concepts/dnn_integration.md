# DNN Integration in DeepFlame

**Overview:** Complete guide to PyTorch and PaddlePaddle deep learning integration for accelerated combustion chemistry in DeepFlame.

**Related Topics:**
- [Combustion Physics](../core_concepts/combustion_physics.md) - Fundamental combustion principles
- [Advanced Combustion Models](advanced_combustion_models.md) - FGM, EDC, PaSR models
- [Solvers Overview](../tools_and_utilities/solvers_overview.md) - DeepFlame solver capabilities

**Prerequisites:**
- Understanding of neural networks and deep learning
- Familiarity with PyTorch or PaddlePaddle frameworks
- Knowledge of combustion chemistry
- DeepFlame installation with DNN support

## Framework Overview

DeepFlame supports two major deep learning frameworks for chemistry acceleration:

- **PyTorch**: Primary framework with extensive GPU support
- **PaddlePaddle**: Alternative framework with optimized performance

Both frameworks provide neural network inference for combustion chemistry, replacing traditional ODE solvers like CVODE with machine learning models.

## PyTorch Integration

### Model Setup

PyTorch models in DeepFlame use the TorchSettings configuration in CanteraTorchProperties:

```foam
CanteraTorchProperties
{
    CanteraMechanismFile "Wu24sp.yaml";
    chemistry            on;

    TorchSettings
    {
        torch             on;
        GPU               on;
        log               on;
        torchModel        "DNN_model.pt";
        frozenTemperature 510;
        inferenceDeltaTime 1e-7;
        coresPerNode      4;
    }

    loadbalancing
    {
        active           true;
        log              false;
        algorithm        allAverage;
    }
}
```

### Model File Requirements

PyTorch models must be saved in .pt format with specific input/output structure:

- **Inputs**: Temperature, pressure, species mass fractions
- **Outputs**: Reaction rates, thermodynamic properties
- **Format**: TorchScript compiled model for inference

### GPU Acceleration

For multi-GPU setups:

```foam
TorchSettings
{
    torch             on;
    GPU               on;
    coresPerNode      4;
}

loadbalancing
{
    algorithm        headTail;  // or allAverage
}
```

## PaddlePaddle Integration

### Model Setup

PaddlePaddle uses similar configuration with framework-specific settings:

```foam
CanteraTorchProperties
{
    CanteraMechanismFile "Wu24sp.yaml";
    chemistry            on;

    TorchSettings
    {
        torch             on;
        GPU               on;
        log               on;
        torchModel        "DNN_model.pt";
        frozenTemperature 510;
        inferenceDeltaTime 1e-7;
        coresPerNode      4;
    }

    loadbalancing
    {
        active           true;
        log              false;
        algorithm        allAverage;
    }
}
```

### Model File Requirements

PaddlePaddle models use .pd format with compatible input/output structure.

## Example Cases

### 1D Freely Propagating Flame

Based on `dfLowMachFoam/pytorch/oneD_freelyPropagation/C2H4/`:

**Configuration:**
- Fuel: C2H4/air mixture
- PyTorch model: DNN_model.pt
- Steady-state flame propagation
- Flame speed validation

**Key Features:**
- DNN acceleration for chemistry
- Comparison with CVODE results
- Flame structure analysis

### 2D HIT Flame

Based on `dfLowMachFoam/pytorch/twoD_HIT_flame/C2H4/`:

**Configuration:**
- Homogeneous isotropic turbulence
- PyTorch inference for complex chemistry
- Turbulence-combustion interaction

### Temporally Evolving Jet

Based on `dfLowMachFoam/pytorch/twoD_temporally_evolving_jet/C2H4/`:

**Configuration:**
- Complex jet flame evolution
- DNN for detailed kinetics
- Multi-dimensional flame dynamics

## Performance Comparison

### CVODE vs DNN

| Aspect | CVODE | PyTorch | PaddlePaddle |
|--------|-------|---------|--------------|
| **Accuracy** | High (exact) | High (trained) | High (trained) |
| **Speed** | Slow | Fast | Fast |
| **Memory** | Low | Medium | Medium |
| **Scalability** | Limited | High | High |

### Framework Comparison

- **PyTorch**: More mature ecosystem, extensive GPU support
- **PaddlePaddle**: Optimized for inference, better performance on some hardware

## Model Training

### Data Preparation

1. **Generate training data** using CVODE on simple cases
2. **Sample parameter space**: T, P, composition ranges
3. **Create canonical configurations** for comprehensive coverage

### Training Workflow

1. **Collect reaction rate data** from detailed chemistry
2. **Train neural network** on rate predictions
3. **Validate against CVODE** on test cases
4. **Export to TorchScript/PaddlePaddle format**

### Model Validation

- **Accuracy metrics**: Compare predicted vs actual reaction rates
- **Flame speed validation**: Ensure correct propagation speeds
- **Ignition delay**: Verify autoignition characteristics

## GPU Acceleration

### Single GPU

```foam
TorchSettings
{
    GPU               on;
    coresPerNode      1;
}
```

### Multi-GPU

```foam
TorchSettings
{
    GPU               on;
    coresPerNode      4;
}

loadbalancing
{
    algorithm        headTail;  // Load balancing strategy
}
```

### Load Balancing Strategies

- **allAverage**: Equal distribution across all GPUs
- **headTail**: Specialized distribution for optimal performance

## Best Practices

### Model Selection

1. **Validate accuracy** against CVODE for your conditions
2. **Check flame speeds** and ignition delays
3. **Monitor convergence** in complex cases

### Performance Optimization

1. **Use appropriate batch sizes** for GPU utilization
2. **Choose load balancing** based on case size
3. **Profile memory usage** for large models

### Troubleshooting

#### Model Loading Errors
**Symptom:** Cannot load PyTorch/PaddlePaddle model
**Solution:** Verify model file path and format

#### GPU Memory Issues
**Symptom:** CUDA out of memory
**Solution:** Reduce batch size or use CPU

#### Accuracy Problems
**Symptom:** Different results from CVODE
**Solution:** Retrain model or use CVODE for critical cases

## References

### DeepFlame Examples
- `dfLowMachFoam/pytorch/oneD_freelyPropagation/C2H4/` - 1D flame with PyTorch
- `dfLowMachFoam/pytorch/twoD_HIT_flame/C2H4/` - 2D HIT with PyTorch
- `dfLowMachFoam/paddle/oneD_freelyPropagation/C2H4/` - PaddlePaddle equivalent

### Literature
- Saito et al. (2023) - Data-driven combustion simulation
- DeepFlame documentation - DNN integration guides

## Next Steps

- [Configure solvers](../tools_and_utilities/solvers_overview.md)
- [Set up combustion models](advanced_combustion_models.md)
- [Run DNN-accelerated simulations](../tools_and_utilities/solvers_overview.md#dfLowMachFoam)

---

**File:** docs/core_concepts/dnn_integration.md
**Last Updated:** October 18, 2025
**Agent Version:** DeepFlame Agent v1.0+
**Review Status:** Generated from DeepFlame PyTorch/PaddlePaddle examples</content>
</xai:function_call /><xai:function_call name="write">
<parameter name="filePath">docs/examples/benchmark_cases.md