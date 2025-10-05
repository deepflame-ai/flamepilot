from typing import Dict, List
from .todo_models import TodoInfo

# Global state for todos per session
session_todos: Dict[str, List[TodoInfo]] = {}