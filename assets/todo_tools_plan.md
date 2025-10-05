Based on my analysis of the current DeepFlame system and the dynamic todo management approach from
the opencode system, here's a comprehensive plan to implement similar functionality:

## Dynamic Todo Management Implementation Plan

### Current System Analysis

✅ What's Already Working:

• todowrite and todoread tools exist with good docstring guidance
• Tools are available to the root agent
• Session persistence maintains todo state across conversations
• Agent integration supports iterative tool calling
• Enhanced todo display with status indicators [ ], [✓], [X], [~]

❌ What's Missing for Dynamic Management:

• Proactive todo usage throughout conversation loops
• Automatic todo state checking at conversation start/end
• Integration with tool execution results for status updates
• Stronger agent prompt guidance for iterative todo management

### Implementation Plan

#### 1. Enhanced Agent Prompt for Dynamic Todo Usage

File: src/agents/prompt.py

Changes:

• Add explicit guidance for proactive todo management throughout conversations
• Include specific triggers for todo creation, reading, and updates
• Emphasize iterative workflow with frequent todo checks

# Add to ROOT_AGENT_INSTR:
"""
# Dynamic Task Management
- ALWAYS call todoread at the start of conversations to check existing progress
- For complex tasks (3+ steps), IMMEDIATELY create structured todos using todowrite
- Call todoread frequently throughout conversations to track progress
- Update todo status after completing tasks or encountering issues
- Break down user requests into specific, actionable todo items
- Use unique IDs for todos to avoid conflicts
- Mark todos as 'in_progress' when starting work, 'completed' when done
"""

#### 2. Automatic Todo State Integration

File: src/cli/agent_integration.py

Changes:

• Add automatic todoread call at the start of each conversation
• Integrate todo status checking into the iteration loop
• Add todo state awareness to tool execution results

New Function:

async def _check_and_display_todos(runner, session_id: str) -> None:
    """Automatically check and display current todos at conversation start."""
    try:
        # Call todoread automatically
        todo_result = await _execute_tool_silently(runner, 'todoread', {'session_id': session_id})
        if todo_result and 'data' in todo_result:
            todos = todo_result['data'].get('metadata', {}).get('todos', [])
            if todos:
                print(f"\n📋 Current Session Todos:")
                print(_format_todo_list(todos))
                print()
    except Exception:
        pass  # Don't fail if todo check fails

#### 3. Tool Execution Result Integration

File: src/cli/agent_integration.py

Changes:

• Add logic to automatically update todo status based on tool execution results
• Detect when tools complete successfully and mark corresponding todos as done
• Handle tool failures by marking todos appropriately

Enhanced Tool Processing:

# After tool execution, check if it corresponds to a todo
await _update_todo_status_from_tool_result(tool_name, tool_result, session_id)

#### 4. Conversation Loop Integration

File: src/cli/cli.py

Changes:

• Integrate automatic todo checking into the main conversation flow
• Add todo status display when switching sessions
• Ensure todos persist and are restored properly

Modified handle_agent_query:

async def handle_agent_query(self, user_input: str) -> str:
    # Check todos at start of conversation
    await self._check_session_todos()

    # ... existing logic ...

    # After agent response, check if todos need updating
    await self._update_todos_from_response(response)

#### 5. Enhanced Todo Tools

File: src/agents/tools/todo_tools.py

Changes:

• Add helper functions for common todo operations
• Improve error handling and validation
• Add bulk update capabilities

New Functions:

def todoupdate(session_id: str, todo_id: str, status: str, content: Optional[str] = None) ->
Dict[str, Any]:
    """Update a specific todo item."""

def todocomplete(session_id: str, todo_id: str) -> Dict[str, Any]:
    """Mark a todo as completed."""

def todoadd(session_id: str, content: str, priority: str = "medium") -> Dict[str, Any]:
    """Add a single todo item."""

#### 6. Session State Enhancement

File: src/cli/session_manager.py

Changes:

• Improve todo persistence and loading
• Add todo history tracking
• Support for todo metadata (creation time, completion time, etc.)

#### 7. Agent Todo Behavior

Files: src/agents/prompt.py

Changes:

• Add todo management guidance to agent prompt
• Ensure agent can manage todo list for complex tasks

### Key Implementation Phases

#### Phase 1: Core Dynamic Behavior

1. Enhance root agent prompt with dynamic todo guidance
2. Add automatic todo checking at conversation start
3. Implement basic todo status updates

#### Phase 2: Tool Integration

1. Add tool execution result analysis for todo updates
2. Implement automatic todo completion detection
3. Add error handling for failed todos

#### Phase 3: Advanced Features

1. Add bulk todo operations
2. Implement todo dependencies and priorities
3. Add todo history and analytics

#### Phase 4: Multi-Agent Coordination

1. Enable agent to manage todo list
2. Add todo coordination for complex tasks
3. Implement todo tracking for multi-step work

### Expected Behavior After Implementation

1. Conversation Start: Agent automatically checks existing todos and displays current status
2. Complex Tasks: Agent immediately creates structured todo lists for multi-step work
3. Ongoing Work: Agent frequently checks todo status and updates progress
4. Task Completion: Agent automatically marks todos complete based on tool results
5. Error Handling: Failed operations trigger todo status updates and potential retry planning

### Testing Strategy

1. Unit Tests: Test individual todo operations and state management
2. Integration Tests: Test automatic todo checking in conversation flows
3. End-to-End Tests: Test complete complex task workflows with todo management
4. Regression Tests: Ensure existing functionality remains intact

### Benefits

• Emergent Behavior: AI-driven task management without hardcoded logic
• Iterative Planning: Dynamic adaptation to changing requirements
• Progress Transparency: Users always see current task status
• Error Recovery: Systematic handling of failures and retries
• Scalability: Works for simple and complex multi-agent scenarios

This implementation will create a dynamic, AI-driven todo management system that emerges from the
agent's behavior rather than being hardcoded, similar to the opencode approach described in the
document.