The prompt function (starting at line 137 in packages/opencode/src/session/prompt.ts) is the
core orchestrator for agent interactions. It manages the iterative loop where the AI generates
responses, calls tools, and refines outputs until the task is complete. Here's a high-level
summary of its logic:

### Setup Phase (Lines 137-208)

• Input Validation & Session Prep: Validates input (e.g., sessionID, agent name), retrieves
session data, cleans up reverts, and creates a user message from input parts (text, files,
agents).
• Busy Check & Queuing: If the session is busy, queues the request and returns a promise.
Otherwise, locks the session to prevent concurrency.
• Agent & Model Resolution: Selects the agent (default "build"), resolves the AI model (from
agent config or defaults), and sets output limits.
• System Prompts & Tools: Builds system prompts (header, provider-specific, environment, custom)
and resolves available tools based on agent permissions and registry.
• Plugin Integration: Triggers plugins for parameter customization (e.g., temperature, topP).

### Iterative Loop (Lines 210-337)

• Infinite Loop (while (true)): Repeats until no more tool calls or exit conditions.
 • Message Retrieval: Fetches conversation history, inserts agent-specific reminders (e.g., plan.
 txt for "plan" agent, build-switch.txt after planning).
 • Title Generation: On first step, auto-generates a session title using a small AI model.
 • AI Streaming: Calls streamText() to get AI response, passing system prompts, history, tools,
 and parameters (e.g., temperature, retries).
 • Tool Call Handling: If AI outputs tool calls, processor.process() executes them sequentially,
 adds results to history, and continues the loop.
 • Exit Checks: If finish reason is "tool-calls", loops back. Otherwise, processes queued
 requests, compacts session history, and returns the final response.
• Error Handling: Catches stream errors, retries, and handles aborts.

### Key Behaviors

• Iterative Refinement: AI plans, executes tools (e.g., read files, run commands), analyzes
results, and calls more tools as needed.
• State Management: Updates session messages/parts in real-time, tracks costs/tokens, and
handles snapshots for file changes.
• Safety & Extensibility: Enforces permissions, supports MCP tools, and allows plugins to hook
into execution.

This loop enables complex, multi-step tasks by letting the AI "think" and act iteratively, with
tools providing real-world capabilities. For your multi-agent system, replicate this pattern
with agent switching and shared state. If you need details on a sub-section, ask!