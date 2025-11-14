# Large Eddy Simulation of Premixed Methane-Air Flame Using Eddy Dissipation Concept

## Abstract

This study presents a large eddy simulation (LES) of a premixed methane-air flame using the eddy dissipation concept (EDC) combustion model. The computational domain consists of a cylindrical burner with a diameter of 50 mm and height of 200 mm. The mesh contains approximately 2 million cells with refinement near the flame region.

## Methodology

### Turbulence Modeling
The Smagorinsky model with a constant of 0.18 was used for subgrid-scale turbulence modeling. Wall-adapting local eddy-viscosity (WALE) model was employed for near-wall regions to improve boundary layer prediction.

### Combustion Modeling
The Eddy Dissipation Concept (EDC) was used to model turbulence-chemistry interactions. The EDC model assumes that reaction occurs in small turbulent structures within the flow field. This approach has been validated against experimental measurements in previous studies.

### Chemistry
A reduced methane mechanism with 16 species and 25 reactions was employed. The mechanism was optimized using DRGEP (Directed Relation Graph with Error Propagation) method to reduce computational cost while maintaining accuracy.

### Numerical Setup
The simulation was performed using OpenFOAM with second-order spatial discretization schemes. Time integration used the Crank-Nicolson scheme with a CFL number maintained below 0.5. Convergence was achieved when residuals dropped below 1e-6.

## Results

The LES results show good agreement with experimental measurements of flame structure and heat release rate. The EDC model accurately captured the flame stabilization mechanism and predicted the correct flame speed.

## Conclusions

This study demonstrates the effectiveness of LES with EDC combustion modeling for premixed flame simulations. The approach provides detailed insights into turbulence-chemistry interactions while maintaining reasonable computational cost.