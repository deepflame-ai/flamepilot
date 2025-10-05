import pytest
from src.agents.tools.todo_tools import todowrite, todoread
from src.agents.tools.todo_state import session_todos

def test_todowrite_success():
    session_id = "test_session"
    todos = [
        {"content": "Task 1", "status": "pending", "priority": "high", "id": "1"},
        {"content": "Task 2", "status": "completed", "priority": "medium", "id": "2"}
    ]
    result = todowrite(session_id, todos)
    assert result["status"] == "success"
    assert result["data"]["title"] == "1 todos"  # 1 incomplete
    assert len(result["data"]["output"]) == 2
    assert session_todos[session_id][0].content == "Task 1"

def test_todowrite_invalid_data():
    session_id = "test_session"
    todos = [{"invalid": "data"}]
    result = todowrite(session_id, todos)
    assert result["status"] == "error"
    assert "Failed to write todos" in result["error_message"]

def test_todoread_empty():
    session_id = "empty_session"
    result = todoread(session_id)
    assert result["status"] == "success"
    assert result["data"]["title"] == "0 todos"
    assert result["data"]["output"] == []

def test_todoread_with_data():
    session_id = "test_session_read"
    todos = [
        {"content": "Task 1", "status": "pending", "priority": "high", "id": "1"},
        {"content": "Task 2", "status": "completed", "priority": "medium", "id": "2"}
    ]
    todowrite(session_id, todos)
    result = todoread(session_id)
    assert result["status"] == "success"
    assert result["data"]["title"] == "1 todos"
    assert len(result["data"]["output"]) == 2