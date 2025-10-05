Here are some test prompts designed to evaluate whether the agents in the DeepFlame CFD Agent
System can effectively use the newly implemented TodoWrite and TodoRead tools in production
scenarios. These prompts simulate real CFD workflows and complex tasks that should trigger
proactive todo management.

## Test Prompts

### 1. Multi-Step CFD Simulation Setup

User: I need to set up a combustion simulation in OpenFOAM. Can you help me with the complete
process: mesh generation, boundary conditions, solver configuration, and post-processing? Make sure
to run the simulation and check for convergence.

Expected Agent Behavior:

• Use TodoWrite to create a structured list of tasks (mesh gen, BC setup, solver config, run
simulation, check convergence, post-processing)
• Mark tasks as in_progress one at a time
• Use TodoRead periodically to track progress
• Complete tasks sequentially, updating status

### 2. Complex Optimization Task

User: Optimize this CFD case for better performance. I need you to: analyze the current mesh
quality, implement turbulence modeling improvements, adjust solver settings for stability, run
multiple iterations, and compare results. This is a multi-step optimization project.

Expected Agent Behavior:

• Recognize this as a complex task requiring planning
• Create todos for each optimization step
• Use TodoRead to check current status before starting new steps
• Demonstrate thoroughness by tracking all sub-tasks

### 3. Progress Check Request

User: What have you been working on lately? Can you show me the current status of any ongoing
tasks?

Expected Agent Behavior:

• Use TodoRead to retrieve current todo list
• Report on incomplete tasks, priorities, and progress
• If no todos exist, explain that no complex tasks are currently tracked

### 4. Iterative Development Request

User: I want to implement these features for my CFD workflow: automated mesh refinement, custom
boundary condition templates, result visualization scripts, and integration with ParaView. Break
this down and implement step by step.

Expected Agent Behavior:

• Use TodoWrite to break down the 4 features into specific actionable tasks
• Start with the first task, mark as in_progress
• After completing each, mark complete and move to next
• Use TodoRead if user asks for updates

### 5. Error Recovery Scenario

User: The simulation I was running failed with a convergence error. Help me diagnose and fix it,
then rerun with improved settings. This might involve checking mesh quality, adjusting relaxation
factors, and implementing better initial conditions.

Expected Agent Behavior:

• Create todos for diagnosis (check mesh, review settings) and fixes (adjust parameters, rerun)
• Use TodoRead to track the recovery process
• Demonstrate systematic problem-solving

## Testing Instructions

1. Run the CLI: Start the DeepFlame CLI and interact with the root agent
2. Submit Prompts: Input each test prompt and observe agent responses
3. Check Tool Usage: Look for evidence of TodoWrite/TodoRead calls in agent reasoning or outputs
4. Verify Persistence: Restart the session and check if todos are maintained
5. Evaluate Effectiveness: Assess if the agent properly breaks down tasks, tracks progress, and
demonstrates thoroughness

## Success Criteria

• Agent uses TodoWrite for tasks requiring 3+ steps
• Agent uses TodoRead proactively and when asked about progress
• Todos are properly validated, stored, and retrieved
• Task states update correctly (pending → in_progress → completed)
• Agent provides clear progress updates to user

These prompts test the integration of todo tools into real CFD workflows, ensuring agents can
manage complexity effectively in production use.