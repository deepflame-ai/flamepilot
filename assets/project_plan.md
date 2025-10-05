Research Intelligent Agent Competition Proposal

### Project Name
DeepFlame CFD Agent Assistant: Command Simulations Like a Chat for Fluid Mechanics Researchers

### Why is it Needed?
- **Commercial vs Open Source**: Not a fit for either side  
  - **Corporate Engineers**:  
    - Commercial software (like ANSYS Fluent): Annual fees exceed 200,000 yuan, yet core algorithms cannot be modified—facing complex physical phenomena, high precision, and customization needs leaves them powerless;  
    - Open-source tools (OpenFOAM): Highly customizable in theory, but companies need to invest an additional 3 months to train professionals, making project costs even higher.  
  - **Academic Newcomers**:  
    - Various boundary condition configuration documents for OpenFOAM are scattered across source code comments, official/third-party tutorials, forum Q&As, etc. It takes an average of 2 hours to look up an unfamiliar boundary condition configuration;  
    - From installation to running the first case takes an average of 1 week, with 90% of the time wasted on environment configuration rather than the research itself.  
- **Daily Struggles for Veterans**  
  - Adjusting turbulence inlet: Manually modifying over 20 lines of parameters in the 0/U file, needing to reference manuals for format confirmation with each change;  
  - Reusing old cases: Copying 5 files under constant/ and checking each line, with a 10% chance of simulation failure due to a single typo;  
  - Debugging errors: Logs show "Failed to read field," requiring checking over 30 parameters line by line, averaging 45 minutes per instance.

### How Do We Solve It?
Directly integrate into the researcher’s current workflow, commanding CFD simulations like a conversation:  
- **10 Minutes to Get Started, No New Tools to Learn**
  - Activate the agent assistant in the terminal and run the complete simulation process with natural language commands: > “Simulate methane/air flames with DeepFlame, turbulence model set to k-epsilon, increase grid precision, automatically plot temperature distribution” → The system automatically generates all configuration files, starts computations, and outputs visual results, **without needing to memorize command parameters, consult manuals, or change existing work habits**.  
- **Only Address “Everyday Problems”**  
  **Pain Point Scenarios**
  - **Current Approach**:  
    - Modify combustion reaction mechanisms: Manually edit over 10 JSON files.  
    - Debugging simulation crashes: Check logs, modify parameters, rerun.  
    - Generate new case templates: Copy old files and modify each item.  

  - **Agent’s Approach**:  
    - “Change the C3H8 reaction to CH4+O2.”  
    - “Why did the last case stop? Retry with a 10% increase in the Y2O3 diffusion coefficient.”  
    - “Generate a new case based on this boundary condition.”

- **No Change to Existing Workflow, Just a “Translator” for the Toolchain**  
  - Fully compatible with OpenFOAM/DeepFlame native processes: The generated configuration files can be directly used in native commands like foamRun, **researchers still use familiar terminal operations**, just with an additional “assistant that writes configuration files.”  
  - Seamlessly embedded like Claude Code: Runs without any learning costs in VSCode terminals, SSH remote servers, and HPC clusters.  

### Why Will Researchers Continue to Use It?
- **Not a “Show-off Tool,” but a “Lifesaving Assistant”**  
  - When a PhD student discovers a combustion simulation error at 1 AM, they no longer need to flip through documents or ask their advisor, they can directly say: > “The error message is ‘FOAM FATAL IO ERROR: \nkeyword haFinal is undefined in dictionary,’ help me check the settings” → The agent immediately locates line 47 in the system/fvSolution file and provides repair suggestions.  

- **All Saved Time is Their Own**  
  - **Traditional Process**: Setting up a new combustion case ≈ 3 hours (document lookup + configuration writing + parameter tuning + debugging)  
  - **Agent Process**: Describe needs in natural language → Get results in 10 minutes → Researchers save 2 hours daily, gaining over 200 hours a year for true innovation.  

### Final Goal
Transform CFD simulation from the “privilege of a few experts” into a tool that every researcher can use at will.  
— When you can complete simulations as easily as asking a colleague, the bottleneck in research will shift from “tool barriers” back to “the scientific questions themselves.”

### Detailed Plan
**Application Scenarios**  
**User Groups**  
- **Corporate Engineers Trapped by Commercial Software** (e.g., aerospace engine designers, energy equipment developers) → Need customized combustion reaction mechanisms but cannot modify Fluent's core algorithms, while open-source tools are too daunting due to high learning costs.  
- **Academic Newcomers Overwhelmed by Documentation** (new PhD students, lab researchers) → Can’t even configure turbulence boundary conditions in the 0/U file correctly, spending 1 hour to clarify just one parameter.  
- **Senior CFD Engineers Weighed Down by Repetitive Labor** (HVAC system optimization experts, combustion chamber R&D teams) → Spend every day repeating modifications on over 20 lines of parameters and debugging crashed cases, wasting 90% of their time on “setting up the environment” rather than “doing research.”  
- **Educators and Students Seeking Interactive Teaching** (CFD instructors, engineering students) → Teachers can only configure one basic teaching case in 3 hours, while students get stuck in the introductory configuration stage and cannot engage with real physical problems.  

**Usage Scenarios**  
- **“Lifesaving Diagnosis” During Errors**: > "Log shows FOAM FATAL IO ERROR: keyword haFinal undefined" → Immediately pinpoint line 47 in system/fvSolution and provide repair suggestions, saving 45 minutes of line-by-line checking.  
- **“Foolproof Generation” of New Cases**: > "Generate methane/air flame case with a grid resolution of 1mm and k-epsilon turbulence model" → Automatically generate the complete set of configuration files for constant/, 0/, and system/, eliminating the need to copy old files and compare line by line.  
- **“Instant Demonstration” for Classroom Q&A**: > "How to set wall turbulence boundary conditions?" → Instantly output annotated 0/U file code segments + explanations of boundary condition physical principles, saving 2 hours of waiting in class.  
- **“One-click Generation” of Teaching Cases**: > "Generate a simple pipe flow teaching case, including laminar/turbulent comparison scenarios" → Generate a complete runnable case with teaching annotations in 30 seconds, allowing teachers to demonstrate different working conditions at any time.  

### Revenue Loop
We adopt a transparent pay-per-use billing model:  
- 1 token = XX photons  
(Real-time billing for total tokens used in input + output, with users having full visibility of consumption details.)