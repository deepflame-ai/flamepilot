"""Unit tests for session processor functions."""

import pytest
from src.core.session.processor import _check_todo_completion_status, _should_continue_iteration


class TestTodoStatusChecking:
    """Test todo status checking functionality."""

    def test_no_todos_session(self):
        """Test checking status for a session with no todos."""
        result = _check_todo_completion_status('nonexistent_session')

        assert result['has_todos'] == False
        assert result['all_complete'] == True
        assert result['pending_count'] == 0
        assert result['completion_percentage'] == 100.0
        assert result['error'] is None

    def test_todo_system_unavailable(self):
        """Test graceful handling when todo system is unavailable."""
        # This test assumes the todo system import will fail in test environment
        # In a real scenario, we'd mock the import failure
        result = _check_todo_completion_status('test_session')

        # Should return safe defaults
        assert result['has_todos'] == False
        assert result['all_complete'] == True
        assert 'error' in result


class TestIterationContinuation:
    """Test iteration continuation logic."""

    def test_iteration_3_always_stops(self):
        """Test that iteration 3 always stops regardless of todo status."""
        result = _should_continue_iteration(
            iteration=3,
            todo_status={'has_todos': True, 'all_complete': False, 'needs_retry': True},
            tool_calls_detected=True,
            finish_reason='continue'
        )

        assert result['should_continue'] == False
        assert result['reason'] == 'max_iterations_reached'
        assert result['confidence'] == 'high'

    def test_iteration_1_no_todos(self):
        """Test iteration 1 with no todos created."""
        result = _should_continue_iteration(
            iteration=1,
            todo_status={'has_todos': False, 'all_complete': True},
            tool_calls_detected=False,
            finish_reason='stop'
        )

        assert result['should_continue'] == False
        assert result['reason'] == 'no_todos_created_simple_query'
        assert result['confidence'] == 'high'

    def test_iteration_1_all_complete(self):
        """Test iteration 1 where all todos are completed."""
        result = _should_continue_iteration(
            iteration=1,
            todo_status={'has_todos': True, 'all_complete': True, 'completion_percentage': 100.0},
            tool_calls_detected=True,
            finish_reason='stop'
        )

        assert result['should_continue'] == False
        assert result['reason'] == 'all_todos_completed_first_iteration'
        assert result['confidence'] == 'high'

    def test_iteration_1_needs_completion(self):
        """Test iteration 1 where todos exist but are incomplete."""
        result = _should_continue_iteration(
            iteration=1,
            todo_status={'has_todos': True, 'all_complete': False, 'needs_retry': True},
            tool_calls_detected=True,
            finish_reason='continue'
        )

        assert result['should_continue'] == True
        assert result['reason'] == 'todos_exist_need_completion'
        assert result['confidence'] == 'high'

    def test_iteration_2_all_complete(self):
        """Test iteration 2 where todos are now complete."""
        result = _should_continue_iteration(
            iteration=2,
            todo_status={'has_todos': True, 'all_complete': True, 'needs_retry': False},
            tool_calls_detected=False,
            finish_reason='stop'
        )

        assert result['should_continue'] == False
        assert result['reason'] == 'all_todos_now_complete'
        assert result['confidence'] == 'high'

    def test_iteration_2_blocking_issues(self):
        """Test iteration 2 with blocking issues (failed todos)."""
        result = _should_continue_iteration(
            iteration=2,
            todo_status={'needs_retry': True, 'blocking_issues': True},
            tool_calls_detected=True,
            finish_reason='continue'
        )

        assert result['should_continue'] == True
        assert result['reason'] == 'blocking_issues_need_recovery'
        assert result['confidence'] == 'high'

    def test_todo_system_error_fallback(self):
        """Test fallback to original logic when todo system has errors."""
        result = _should_continue_iteration(
            iteration=1,
            todo_status={'error': 'todo_system_unavailable'},
            tool_calls_detected=True,
            finish_reason='continue'
        )

        assert result['should_continue'] == True  # tool_calls_detected=True triggers continuation
        assert 'fallback' in result['reason']
        assert result['confidence'] == 'low'