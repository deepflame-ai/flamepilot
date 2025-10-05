### Dynamic Management of Todos via TodoRead and TodoWrite in Agent Calls

Based on the source code analysis (focusing on packages/opencode/src/tool/todo.ts,
packages/opencode/src/session/prompt.ts, and the build agent's prompt in anthropic.txt), here's
how todos are planned and managed dynamically throughout agent interactions and task completion.
This is emergent behavior driven by the AI, not hardcoded logic—agents use these tools
iteratively to break down, track, and complete complex tasks.

#### 1. Initial Planning Phase (TodoWrite Creation)

• Trigger: When a user gives a complex task (e.g., "implement a new feature"), the agent (e.g.,
"build") analyzes the request in its initial AI response. Guided by the system prompt (which
emphasizes using TodoWrite for multi-step tasks), the AI decides to call TodoWrite.
• Execution:
 • AI outputs a tool call to TodoWrite with a todos array (e.g., [{"content": "Research
 codebase", "status": "pending", "priority": "high", "id": "1"}, ...]).
 • In prompt.ts, processor.process() executes the tool, storing the list in session state
 (state[sessionID] = params.todos).
 • Result: Todos are created; AI receives confirmation (e.g., "3 todos") and proceeds.
• Dynamic Aspect: AI plans based on context—breaks tasks into steps, assigns priorities, and
generates unique IDs. No fixed templates; adapts to user input.

#### 2. Ongoing Monitoring and Updates (TodoRead and Iterative TodoWrite)

• Trigger: Throughout the conversation loop (while (true) in prompt.ts), the AI calls TodoRead
proactively (as per its prompt: "use this tool as often as possible").
 • TodoRead Calls: AI polls the list to check status (e.g., "which tasks are pending?"). Tool
 returns JSON of todos, allowing AI to prioritize next steps.
 • TodoWrite Updates: As AI works, it calls TodoWrite to update status (e.g., mark "Research
 codebase" as "completed", set "Implement feature" to "in_progress").
 • Execution: Each tool call updates session state; results feed back into AI history for
 context.
• Dynamic Aspect:
 • AI decides when to read/write based on progress (e.g., after tool executions like grep or
 edit).
 • Supports real-time changes: Add new todos if issues arise (e.g., "Fix error" after a failed
 bash run), cancel irrelevant ones, or adjust priorities.
 • State persists per session; AI "remembers" via history.


#### 3. Task Completion and Cleanup

• Trigger: When all todos are "completed" or the task ends, AI may call TodoRead one last time
or stop using the tools.
• Execution: No explicit cleanup in code—todos remain in state until session ends. For long
sessions, history compaction (SessionCompaction.prune()) may summarize, but todos are not
auto-removed.
• Dynamic Aspect: AI signals completion by not calling tools further; loop exits when no more
actions needed. If errors occur, AI uses todos to track fixes (e.g., retry failed steps).

#### 4. Integration with Agent Loop and Tools

• In Prompt Loop: Tools are resolved per agent (resolveTools() in prompt.ts), so "build" agent
has access. AI calls them like any other tool (e.g., bash, read).
• State Sharing: Todos are session-scoped; shared across AI iterations. Other tools (e.g., edit)
can trigger todo updates indirectly via AI reasoning.
• Limitations: No auto-progression (AI must call tools); relies on AI's prompt adherence. For
multi-agent, todos could be passed via shared state.

#### Key Insights for Recreation

• Dynamic Nature: Management is AI-driven—prompts encourage frequent use, but execution depends
on LLM behavior. For your Python system, replicate by embedding similar guidelines in agent
prompts and ensuring tools update shared state.
• Best Practices: Agents should call TodoRead at loop start/end, TodoWrite after planning or
changes. Use unique IDs to avoid conflicts.
• Potential Enhancements: Add auto-status updates (e.g., via tool hooks) or DB persistence for
cross-session todos.

This dynamic system enables agents to handle complex tasks iteratively without manual
intervention. If you need code examples or flow diagrams, let me know!