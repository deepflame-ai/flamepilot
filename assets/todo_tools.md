### Closer Analysis of TodoRead and TodoWrite Tools

Based on the source code in packages/opencode/src/tool/todo.ts, here's a deeper breakdown of the
design logic:

#### Core Design Principles

• Session-Scoped State: Todos are stored per sessionID using Instance.state(), a lazy-loaded map.
This isolates task lists across sessions, preventing interference.
• Simple Schema: TodoInfo uses Zod for validation: content (string), status (enum:
pending/in_progress/completed/cancelled), priority (enum: high/medium/low), id (string). No
complex relationships—keeps it lightweight.
• Tool Integration: Both tools extend Tool.define(), with descriptions from .txt files. They
return structured output (title, output as JSON, metadata) for UI feedback.
• No Persistence: State is in-memory; todos reset on session end. For production, you'd add DB
persistence.
• Agent-Driven: Tools are called by agents (e.g., build agent uses TodoWrite for planning), not
directly by users. They enable iterative task management without hardcoded logic.

#### TodoWrite Tool Logic

• Input: todos array (validated TodoInfo objects).
• Execution: Overwrites state[sessionID] with the new list. No merging—full replacement for
simplicity.
• Output: title counts incomplete todos (e.g., "3 todos"), output is pretty-printed JSON,
metadata includes the list for UI.
• Use Case: Agents call this to create/update plans, e.g., after user requests or during task
breakdown.

#### TodoRead Tool Logic

• Input: None (empty object).
• Execution: Retrieves state[sessionID] or defaults to empty array.
• Output: Similar to TodoWrite, with count of incomplete todos.
• Use Case: Agents poll this frequently to check progress, prioritize, or resume work.

#### Key Strengths

• Proactive Usage: Descriptions encourage frequent calls (e.g., at start/end of tasks) for
visibility.
• Flexibility: Status/priority allow dynamic updates; agents can mark in_progress/completed.
• Extensibility: Easy to add fields (e.g., due dates) or integrate with other tools.

### Plan to Recreate in Python

To adapt this for your multi-agent system (assuming a Python-based setup with agents, sessions,
and tools), follow this plan. Use a framework like LangChain or custom classes for agents/tools.
Store state in a dict (for simplicity) or a DB like SQLite/Redis.

#### 1. Define Data Structures

• Create a TodoInfo dataclass or Pydantic model for validation.

from pydantic import BaseModel
from typing import Literal

class TodoInfo(BaseModel):
    content: str
    status: Literal["pending", "in_progress", "completed", "cancelled"]
    priority: Literal["high", "medium", "low"]
    id: str

#### 2. State Management

• Use a global/session dict: session_todos: dict[str, list[TodoInfo]] = {}
• For persistence: Integrate with a DB (e.g., SQLAlchemy for sessions).

#### 3. Tool Base Class

• Create a Tool base class with execute method, similar to opencode's Tool.define.

from abc import ABC, abstractmethod
from typing import Any, Dict

class Tool(ABC):
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description

    @abstractmethod
    def execute(self, params: Dict[str, Any], session_id: str) -> Dict[str, Any]:
        pass

#### 4. Implement TodoWriteTool

class TodoWriteTool(Tool):
    def __init__(self):
        super().__init__("todowrite", "Create and manage a structured task list...")  # Use full
description from todowrite.txt

    def execute(self, params: Dict[str, Any], session_id: str) -> Dict[str, Any]:
        todos = [TodoInfo(**t) for t in params["todos"]]
        session_todos[session_id] = todos
        incomplete = len([t for t in todos if t.status != "completed"])
        return {
            "title": f"{incomplete} todos",
            "output": todos.model_dump_json(indent=2),
            "metadata": {"todos": [t.model_dump() for t in todos]}
        }

#### 5. Implement TodoReadTool

class TodoReadTool(Tool):
    def __init__(self):
        super().__init__("todoread", "Read the current todo list...")  # Use description from
todoread.txt

    def execute(self, params: Dict[str, Any], session_id: str) -> Dict[str, Any]:
        todos = session_todos.get(session_id, [])
        incomplete = len([t for t in todos if t.status != "completed"])
        return {
            "title": f"{incomplete} todos",
            "output": [t.model_dump_json() for t in todos] if todos else "[]",
            "metadata": {"todos": [t.model_dump() for t in todos]}
        }

#### 6. Integration into Agent System

• Register tools in a registry: tools = {"todowrite": TodoWriteTool(), "todoread":
TodoReadTool()}
• In agent loop (similar to opencode's while (true)): Allow agents to call tools, e.g., result =
tools[name].execute(params, session_id)
• Update agent prompts to include TodoWrite/TodoRead usage guidelines (from .txt files).
• For multi-agent: Pass session state between agents, or use a shared DB.

#### 7. Testing & Enhancements

• Test with sample sessions: Create todos, read, update status.
• Add features: Auto-ID generation, validation, UI integration.
• Security: Validate inputs, limit per-session todos.

This recreates the core logic faithfully. If you need full code or integration help, provide
more details on your Python setup!