"""Session processing engine.

This module handles the core logic for processing agent sessions and tool calls.
"""

import asyncio
import time
import json
from typing import AsyncGenerator, Dict, Any, Optional, List, Literal, Callable
from google.adk.runners import Runner
from google.genai import types
from google.adk.events.event import Event
from pydantic import Field

from dflagentic.config.loader import load_config
from dflagentic.core.tool.executor import ToolExecutor
# from .types import AgentCallRequest, AgentCallResponse  # Will be imported when needed


def _estimate_tool_complexity(tool_name: str, args: Dict[str, Any]) -> str:
    """Estimate the complexity of a tool call for progress indication."""
    # Simple heuristic based on tool name and arguments
    if 'search' in tool_name.lower() or 'find' in tool_name.lower():
        return 'low'
    elif 'analysis' in tool_name.lower() or 'code' in tool_name.lower():
        # Check if args contain substantial content
        total_arg_length = sum(len(str(v)) for v in args.values())
        return 'high' if total_arg_length > 500 else 'medium'
    elif 'todo' in tool_name.lower():
        return 'low'
    else:
        return 'medium'


def _format_todo_list(todos: List[Dict[str, Any]]) -> str:
    """Format a list of todos with status indicators."""
    if not todos:
        return "No todos"

    formatted_lines = ["\n    "]
    for todo in todos:
        status = todo.get('status', 'pending')
        content = todo.get('content', 'Unknown task')

        # Map status to indicator
        if status == 'completed':
            indicator = '[✓]'
        elif status == 'cancelled':
            indicator = '[X]'
        elif status == 'in_progress':
            indicator = '[~]'  # Different indicator for in-progress
        else:  # pending
            indicator = '[ ]'

        formatted_lines.append(f"{indicator} {content}")

    return "\n    ".join(formatted_lines)


def _analyze_tool_result_for_todo_update(tool_name: str, tool_args: Dict[str, Any], tool_result: Dict[str, Any], session_id: str) -> Optional[str]:
    """Analyze a tool execution result to determine if it indicates a completed todo task.

    Returns the todo ID if a todo should be marked as completed, None otherwise.
    """
    if 'result' not in tool_result:
        return None

    result_data = tool_result['result']
    if not isinstance(result_data, dict) or result_data.get('status') != 'success':
        return None

    # Import here to avoid circular imports
    try:
        from dflagentic.agents.tools.todo_state import session_todos
        from dflagentic.agents.tools.todo_tools import todowrite
    except ImportError:
        # Fallback for when imports fail
        return None

    todos = session_todos.get(session_id, [])
    if not todos:
        return None

    # Get tool arguments as string for matching
    tool_args_str = ' '.join(str(v) for v in tool_args.values() if v).lower()

    # Check each pending todo to see if this tool execution might complete it
    for todo in todos:
        if todo.status != 'pending':
            continue

        todo_content_lower = todo.content.lower()

        # Simple keyword matching - if tool args contain words from todo content
        todo_words = set(todo_content_lower.split())
        tool_words = set(tool_args_str.split())

        # If there's significant overlap (more than 50% of todo words in tool args)
        overlap = len(todo_words.intersection(tool_words))
        if overlap > 0 and overlap / len(todo_words) > 0.3:
            # Found a potential match - mark as completed
            todo.status = 'completed'

            # Save the updated todos
            try:
                updated_todos = [t.model_dump() for t in todos]
                todowrite(session_id, updated_todos)
                return todo.id
            except Exception:
                # If saving fails, revert the change
                todo.status = 'pending'
                return None

    return None


def _generate_tool_result_summary(result: Dict[str, Any]) -> str:
    """Generate a concise summary of tool execution results."""
    # print(f'DEBUG: Generating summary for tool result: {result= }')
    tool_name = result.get('name', 'unknown_tool')

    if 'error' in result:
        return f"Failed: {result['error'][:100]}..."

    if 'result' not in result:
        return "No result returned"

    result_data = result['result']

    # Handle different result types
    if isinstance(result_data, dict):
        if 'status' in result_data:
            status = result_data['status']
            if status == 'success':
                # Special handling for todo tools
                if tool_name in ['todowrite', 'todoread']:
                    if 'data' in result_data and isinstance(result_data['data'], dict):
                        metadata = result_data['data'].get('metadata', {})
                        todos = metadata.get('todos', [])
                        if todos:
                            return _format_todo_list(todos)
                        elif 'title' in result_data['data']:
                            return result_data['data']['title']
                    return "Todos updated"

                # Special handling for read tool (JSON-encoded content)
                if tool_name == 'read' and 'metadata' in result_data and isinstance(result_data['metadata'], dict):
                    if 'title' in result_data:
                        title = result_data['title']
                        if 'preview' in result_data['metadata']:
                            preview = result_data['metadata']['preview']
                            return f"Read {title}: {preview[:60]}..." if len(preview) > 60 else f"Read {title}: {preview}"
                        return f"Read {title}"

                # Try to extract meaningful summary for other tools
                if 'data' in result_data and isinstance(result_data['data'], dict):
                    if 'title' in result_data['data']:
                        return result_data['data']['title']
                    elif 'output' in result_data['data']:
                        output = result_data['data']['output']
                        if isinstance(output, list) and len(output) > 0:
                            return f"Found {len(output)} items"
                        elif isinstance(output, str):
                            return output[:80] + "..." if len(output) > 80 else output
                return "Completed successfully"
            else:
                # Provide better error messages for todo tools
                if tool_name in ['todowrite', 'todoread']:
                    error_msg = result_data.get('error_message', 'Unknown error')
                    return f"Todo operation failed: {error_msg[:100]}"

                # Special handling for bash tools - show last 10 lines of error
                bash_tools = ['bash', 'openfoam_bash', 'deepflame_bash']
                if tool_name in bash_tools:
                    error_content = ""
                    # Prefer error_message if available (processed errors)
                    if 'error_message' in result_data:
                        error_content = result_data['error_message']
                    # Fall back to raw output
                    elif 'output' in result_data:
                        error_content = result_data['output']

                    if error_content:
                        # Get last 10 lines
                        lines = error_content.split('\n')
                        # Remove empty trailing lines
                        while lines and not lines[-1].strip():
                            lines.pop()
                        last_lines = lines[-10:] if len(lines) >= 10 else lines
                        truncated_error = '\n'.join(last_lines)

                        # Final truncation if still too long (safety net)
                        if len(truncated_error) > 1000:
                            truncated_error = truncated_error[:1000] + "..."

                        return f"Error (last 10 lines):\n{truncated_error}"

                return f"Status: {status}"

        # For knowledge base results
        if tool_name == 'search_knowledge_base' and 'results' in result_data:
            results = result_data['results']
            if isinstance(results, list):
                return f"Found {len(results)} knowledge items"
            return "Knowledge search completed"

        # For concept explanations
        if 'concept' in result_data:
            return f"Explained: {result_data['concept']}"

        # For tutorials
        if 'tutorial' in result_data and isinstance(result_data['tutorial'], dict):
            if 'title' in result_data['tutorial']:
                return f"Tutorial: {result_data['tutorial']['title']}"

    elif isinstance(result_data, list):
        return f"Returned {len(result_data)} items"

    elif isinstance(result_data, str):
        return result_data[:100] + "..." if len(result_data) > 100 else result_data

    return f"Tool {tool_name} completed"


def _check_todo_completion_status(session_id: str) -> Dict[str, Any]:
    """Comprehensive todo status analysis for iteration control."""
    try:
        from dflagentic.agents.tools.todo_state import session_todos
        todos = session_todos.get(session_id, [])

        if not todos:
            return {
                'has_todos': False,
                'all_complete': True,
                'pending_count': 0,
                'completion_percentage': 100.0,
                'error': None
            }

        # Categorize todos by status
        pending = [t for t in todos if t.status in ['pending', 'in_progress']]
        completed = [t for t in todos if t.status == 'completed']
        failed = [t for t in todos if t.status == 'failed']
        cancelled = [t for t in todos if t.status == 'cancelled']

        total_todos = len(todos)
        completed_count = len(completed)
        completion_percentage = (completed_count / total_todos) * 100 if total_todos > 0 else 100.0

        # Determine if we need to continue
        needs_retry = len(pending) > 0 or len(failed) > 0

        # Detailed status for decision making
        status_details = {
            'has_todos': True,
            'all_complete': len(pending) == 0 and len(failed) == 0,
            'completion_percentage': round(completion_percentage, 1),
            'pending_count': len(pending),
            'completed_count': completed_count,
            'failed_count': len(failed),
            'cancelled_count': len(cancelled),
            'needs_retry': needs_retry,
            'blocking_issues': len(failed) > 0,
            'todo_breakdown': {
                'pending': [t.content[:50] + '...' if len(t.content) > 50 else t.content for t in pending],
                'failed': [t.content[:50] + '...' if len(t.content) > 50 else t.content for t in failed],
                'completed': [t.content[:50] + '...' if len(t.content) > 50 else t.content for t in completed]
            }
        }

        return status_details

    except ImportError:
        return {
            'has_todos': False,
            'all_complete': True,
            'error': 'todo_system_unavailable',
            'completion_percentage': 100.0
        }
    except Exception as e:
        return {
            'has_todos': False,
            'all_complete': True,
            'error': f'todo_check_failed: {str(e)}',
            'completion_percentage': 100.0
        }

    try:
        from dflagentic.agents.tools.todo_state import session_todos
        final_todos = session_todos.get(session_id, [])
    except:
        final_todos = []

    # Collect metrics across all iterations
    total_iterations = len(iteration_data)
    total_tool_calls = sum(iter.get('tool_calls_count', 0) for iter in iteration_data)
    total_response_length = sum(iter.get('response_length', 0) for iter in iteration_data)

    # Analyze todo completion
    completed_todos = [t for t in final_todos if t.status == 'completed']
    pending_todos = [t for t in final_todos if t.status in ['pending', 'in_progress']]
    failed_todos = [t for t in final_todos if t.status == 'failed']

    # Build comprehensive summary
    summary_parts = []

    # Header with overview
    summary_parts.append(f"## 📋 Work Summary ({total_iterations} iterations, {total_tool_calls} tool calls)")
    summary_parts.append("")

    # Completion status
    if final_todos:
        completion_rate = len(completed_todos) / len(final_todos) * 100
        summary_parts.append(f"**Completion Status:** {completion_rate:.1f}% ({len(completed_todos)}/{len(final_todos)} todos)")
    else:
        summary_parts.append("**Completion Status:** No todos were created for this query")

    # Detailed breakdown
    if completed_todos:
        summary_parts.append("")
        summary_parts.append("### ✅ Completed Tasks:")
        for todo in completed_todos:
            summary_parts.append(f"- {todo.content}")

    if pending_todos:
        summary_parts.append("")
        summary_parts.append("### ⏳ Remaining Tasks:")
        for todo in pending_todos:
            summary_parts.append(f"- {todo.content}")

    if failed_todos:
        summary_parts.append("")
        summary_parts.append("### ❌ Failed Tasks:")
        for todo in failed_todos:
            summary_parts.append(f"- {todo.content}")

    # Iteration summary
    summary_parts.append("")
    summary_parts.append("### 🔄 Iteration Details:")
    for iter_data in iteration_data:
        iteration_num = iter_data.get('iteration', 0)
        tool_count = iter_data.get('tool_calls_count', 0)
        response_len = iter_data.get('response_length', 0)
        had_errors = iter_data.get('had_errors', False)

        status_icon = "❌" if had_errors else "✅"
        summary_parts.append(f"- **Iteration {iteration_num}:** {status_icon} {tool_count} tools, {response_len} chars")

    # Performance metrics
    summary_parts.append("")
    summary_parts.append("### 📊 Performance Metrics:")
    summary_parts.append(f"- Total iterations: {total_iterations}")
    summary_parts.append(f"- Total tool calls: {total_tool_calls}")
    summary_parts.append(f"- Total response length: {total_response_length} characters")
    summary_parts.append(f"- Average tools per iteration: {total_tool_calls/total_iterations:.1f}" if total_iterations > 0 else "- Average tools per iteration: 0")

    return "\n".join(summary_parts)


def _should_continue_iteration(iteration: int, todo_status: dict, tool_calls_detected: bool, finish_reason: str) -> dict:
    """Determine if the agent should continue to the next iteration."""
    MAX_ITERATIONS = 10

    # Stop if we've reached max iterations
    if iteration >= MAX_ITERATIONS:
        return {
            'should_continue': False,
            'reason': f'Reached maximum iterations ({MAX_ITERATIONS})'
        }

    # Stop if finish_reason indicates completion
    if finish_reason and ('completed' in finish_reason.lower() or 'finished' in finish_reason.lower()):
        return {
            'should_continue': False,
            'reason': f'Agent indicated completion: {finish_reason}'
        }

    # Stop if finish_reason indicates error
    if finish_reason and ('error' in finish_reason.lower() or 'failed' in finish_reason.lower()):
        return {
            'should_continue': False,
            'reason': f'Agent encountered error: {finish_reason}'
        }

    # Check todo status
    has_todos = todo_status.get('has_todos', False)
    completed_todos = todo_status.get('completed_count', 0)
    total_todos = todo_status.get('total_count', 0)

    if has_todos and completed_todos < total_todos:
        return {
            'should_continue': True,
            'reason': f'Todos incomplete: {completed_todos}/{total_todos} completed'
        }

    # Continue if tools were called (indicates active work)
    if tool_calls_detected:
        return {
            'should_continue': True,
            'reason': 'Tools were executed, continuing for potential follow-up'
        }

    # Default: stop after first iteration if no clear continuation criteria
    if iteration == 1:
        return {
            'should_continue': False,
            'reason': 'Single iteration completed, no continuation criteria met'
        }

    return {
        'should_continue': False,
        'reason': 'No clear continuation criteria met'
    }


def _generate_comprehensive_summary(session_id: str, iteration_data: list) -> str:
    """Generate a comprehensive summary of work completed across iterations."""
    if not iteration_data:
        return "No iteration data available for summary."

    summary_parts = []
    summary_parts.append(f"Session {session_id} - Comprehensive Work Summary")
    summary_parts.append("=" * 50)

    total_iterations = len(iteration_data)
    total_tool_calls = sum(iter.get('tool_calls_count', 0) for iter in iteration_data)

    # Overall statistics
    summary_parts.append(f"Total Iterations: {total_iterations}")
    summary_parts.append(f"Total Tool Calls: {total_tool_calls}")

    # Todo summary
    final_todo_status = iteration_data[-1].get('todo_status', {})
    if final_todo_status.get('has_todos'):
        completed = final_todo_status.get('completed_count', 0)
        total = final_todo_status.get('total_count', 0)
        summary_parts.append(f"Todo Completion: {completed}/{total}")

        if completed == total:
            summary_parts.append("✅ All todos completed successfully")
        else:
            summary_parts.append(f"⚠️  {total - completed} todos remain incomplete")

    # Iteration breakdown
    summary_parts.append("\nIteration Breakdown:")
    for i, iter_data in enumerate(iteration_data, 1):
        tool_calls = iter_data.get('tool_calls_count', 0)
        response_len = iter_data.get('response_length', 0)
        summary_parts.append(f"  Iteration {i}: {tool_calls} tool calls, {response_len} chars response")

    return "\n".join(summary_parts)


# Import streaming events from the dedicated module
from dflagentic.core.streaming.events import StreamingEvent, EventType


class SessionProcessor:
    """Handles session processing and agent calling logic."""

    def __init__(self, runner: Runner, session_id: str):
        self.runner = runner
        self.session_id = session_id
        self.tool_executor = ToolExecutor(session_id)

    async def call_agent_async_streaming(
        self,
        user_id: str,
        query: str
    ) -> AsyncGenerator[StreamingEvent, None]:
        """Call the agent asynchronously with streaming events for real-time feedback."""
        content = types.Content(role="user", parts=[types.Part(text=query)])

        # Get the agent name for event authorship
        try:
            agent_name = str(self.runner.agent.name)
        except (AttributeError, TypeError):
            agent_name = 'agent'

        # Load streaming configuration
        config = load_config()
        streaming_config = config.get('cli', {}).get('streaming', {})
        enable_deduplication = streaming_config.get('enable_deduplication', True)
        deduplication_method = streaming_config.get('deduplication_method', 'hash')

        iteration = 0
        final_response_text = ""
        displayed_chunks = set() if enable_deduplication else None
        response_started = False

        # Track tool call start times for timing calculations
        tool_call_start_times = {}  # call_id -> start_timestamp

        # Track iteration data for summary generation
        iteration_data = []  # List of dicts with per-iteration metrics

        while iteration < 5:
            iteration += 1

            current_response_text = ""
            tool_calls_detected = False
            tool_calls = []
            model_provided_tool_calls = set()
            finish_reason = None
            iteration_had_errors = False

            try:
                # Yield iteration start event
                yield StreamingEvent(
                    author=agent_name,
                    streaming_type='iteration_start',
                    streaming_data={
                        'iteration': iteration,
                        'max_iterations': 3,  # Hard limit to prevent infinite loops
                        'agent_name': agent_name
                    },
                    iteration=iteration
                )

                # Stream events from this iteration
                async for event in self.runner.run_async(
                    user_id=user_id, session_id=self.session_id, new_message=content
                ):
                    # Process the streaming response
                    if hasattr(event, 'content') and event.content and event.content.parts:
                        for part in event.content.parts:
                            if hasattr(part, 'text') and part.text:
                                chunk_text = part.text.strip()
                                if chunk_text:
                                    current_response_text += chunk_text
                                    final_response_text += chunk_text

                                    # Yield response chunk immediately for real-time display
                                    should_display = True
                                    deduplication_applied = False

                                    if enable_deduplication and displayed_chunks is not None:
                                        if deduplication_method == 'hash':
                                            chunk_hash = hash(chunk_text.strip())
                                            if chunk_hash in displayed_chunks:
                                                should_display = False
                                                deduplication_applied = True
                                            else:
                                                displayed_chunks.add(chunk_hash)
                                        elif deduplication_method == 'exact':
                                            chunk_text_stripped = chunk_text.strip()
                                            if chunk_text_stripped in displayed_chunks:
                                                should_display = False
                                                deduplication_applied = True
                                            else:
                                                displayed_chunks.add(chunk_text_stripped)

                                    if should_display:
                                        response_started = True

                                        yield StreamingEvent(
                                            author=agent_name,
                                            streaming_type='response_chunk',
                                            streaming_data={
                                                'text': chunk_text,
                                                'is_complete': False,
                                                'chunk_length': len(chunk_text),
                                                'total_length': len(final_response_text),
                                                'deduplication_applied': deduplication_applied
                                            },
                                            iteration=iteration
                                        )

                    # Check for function responses - tool results provided by the model
                            elif hasattr(part, 'function_response') and part.function_response:
                                # Model is providing tool result directly, log it
                                func_response = part.function_response
                                tool_name = getattr(func_response, 'name', 'unknown_tool')
                                response_data = getattr(func_response, 'response', {})

                                # Yield tool completion event with model-provided result
                                call_id = getattr(func_response, 'id', f'response_{iteration}')

                                # Calculate execution time using stored start timestamp
                                start_time = tool_call_start_times.get(call_id, event.timestamp)
                                execution_time = event.timestamp - start_time

                                # Prepare streaming data with special handling for todo tools
                                streaming_data = {
                                    'tool_name': tool_name,
                                    'call_id': call_id,
                                    'status': 'success',
                                    'execution_time': execution_time,
                                    'result_summary': _generate_tool_result_summary({'name': tool_name, 'result': response_data}),
                                    'has_detailed_results': True,
                                    'model_provided_result': response_data
                                }

                                # Special handling for todo tools - extract todos for display
                                if tool_name in ['todowrite', 'todoread']:
                                    if 'data' in response_data and isinstance(response_data['data'], dict):
                                        metadata = response_data['data'].get('metadata', {})
                                        todos = metadata.get('todos', [])
                                        if todos:
                                            streaming_data['todos'] = todos

                                yield StreamingEvent.from_event(
                                    event=event,
                                    streaming_type='tool_call_complete',
                                    streaming_data=streaming_data,
                                    iteration=iteration
                                 )

                                 # Track that this tool call has been completed with model-provided result
                                model_provided_tool_calls.add(call_id)

                    # Check for function calls - tool use initiated
                            elif hasattr(part, 'function_call') and part.function_call:
                                tool_calls_detected = True

                                # Parse arguments
                                raw_arguments = getattr(part.function_call, 'args', {})
                                if isinstance(raw_arguments, str):
                                    try:
                                        parsed_arguments = json.loads(raw_arguments)
                                    except json.JSONDecodeError:
                                        parsed_arguments = {}
                                else:
                                    parsed_arguments = raw_arguments if isinstance(raw_arguments, dict) else {}

                                tool_call_info = {
                                    'id': getattr(part.function_call, 'id', f'call_{iteration}'),
                                    'name': getattr(part.function_call, 'name', ''),
                                    'arguments': parsed_arguments,
                                    'call_timestamp': time.time()
                                }
                                tool_calls.append(tool_call_info)

                                # Yield enhanced tool call start event
                                yield StreamingEvent.from_event(
                                    event=event,
                                    streaming_type='tool_call_start',
                                    streaming_data={
                                        'tool_name': tool_call_info['name'],
                                        'tool_args': tool_call_info['arguments'],
                                        'call_id': tool_call_info['id'],
                                        'estimated_complexity': _estimate_tool_complexity(tool_call_info['name'], tool_call_info['arguments'])
                                            },
                                            iteration=iteration
                                        )

                                # Track start time for timing calculations
                                tool_call_start_times[tool_call_info['id']] = event.timestamp

                    # Check finish reason
                    if hasattr(event, 'finish_reason'):
                        finish_reason = event.finish_reason

                # Check todo completion status for intelligent iteration control
                todo_status = _check_todo_completion_status(self.session_id)

                # Determine if we should continue to next iteration
                iteration_decision = _should_continue_iteration(
                    iteration=iteration,
                    todo_status=todo_status,
                    tool_calls_detected=tool_calls_detected,
                    finish_reason=finish_reason or ""
                )
                should_continue = iteration_decision['should_continue']

                yield StreamingEvent(
                    author=agent_name,
                    streaming_type='iteration_complete',
                    streaming_data={
                        'iteration': iteration,
                        'should_continue': should_continue,
                        'finish_reason': finish_reason,
                        'response_length': len(current_response_text),
                        'todo_status': todo_status,
                        'iteration_decision': iteration_decision
                    },
                    iteration=iteration
                )

                # Collect iteration data for summary generation
                iteration_metrics = {
                    'iteration': iteration,
                    'tool_calls_count': len(tool_calls),
                    'response_length': len(current_response_text),
                    'had_errors': iteration_had_errors,
                    'todo_status': todo_status,
                    'should_continue': should_continue,
                    'finish_reason': finish_reason
                }
                iteration_data.append(iteration_metrics)

                if should_continue:
                    # Prepare next iteration input
                    if current_response_text:
                        follow_up = f"""Based on your previous response, please continue with the next steps: {current_response_text[:200]}...

COMPLETION CHECKLIST:
- Are the user's original requirements fully satisfied?
- Are there any pending todos that need completion?
- Is there explicit user request for additional steps?

If requirements are met and no todos remain, provide a final summary and conclude."""
                        content = types.Content(role="user", parts=[types.Part(text=follow_up)])
                    else:
                        follow_up = """Please continue with the analysis or next steps.

COMPLETION CHECKLIST:
- Are the user's original requirements fully satisfied?
- Are there any pending todos that need completion?
- Is there explicit user request for additional steps?

If requirements are met and no todos remain, provide a final summary and conclude."""
                        content = types.Content(role="user", parts=[types.Part(text=follow_up)])
                else:
                    break

            except Exception as e:
                iteration_had_errors = True
                yield StreamingEvent.create_error_event(
                    error_message=f'Error during iteration {iteration}: {str(e)}',
                    error_code='ITERATION_ERROR',
                    author=agent_name,
                    iteration=iteration
                )
                break

        # Generate comprehensive summary if todos were involved
        todos_were_involved = any(
            iter_data.get('todo_status', {}).get('has_todos', False)
            for iter_data in iteration_data
        )

        if todos_were_involved and iteration_data:
            # Use comprehensive summary for todo-driven work
            comprehensive_summary = _generate_comprehensive_summary(self.session_id, iteration_data)
            final_text = comprehensive_summary
        else:
            # Use original final response for simple queries
            final_text = final_response_text or "The agent completed the analysis but did not provide a final response."

        yield StreamingEvent(
            author=agent_name,
            streaming_type='final_response',
            content=types.Content(parts=[types.Part(text=final_text)]),
            streaming_data={
                'text': final_text,
                'is_complete': True,
                'total_length': len(final_text),
                'response_started': response_started,
                'unique_chunks_displayed': len(displayed_chunks) if displayed_chunks is not None else 0,
                'used_comprehensive_summary': todos_were_involved,
                'iteration_data': iteration_data
            },
            iteration=iteration
        )

    async def call_agent_async(self, user_id: str, query: str, streaming: bool = False) -> Optional[str]:
        """Call the agent asynchronously."""
        if streaming:
            raise ValueError("Use call_agent_async_streaming() for streaming responses")

        # Collect all streaming events and return final response
        final_response = None
        async for event in self.call_agent_async_streaming(user_id, query):
            if event.type == 'final_response':
                data = event.data
                if isinstance(data, dict) and 'text' in data:
                    final_response = data['text']

        return final_response


__all__ = [
    "SessionProcessor",
    "StreamingEvent",
    "_estimate_tool_complexity",
    "_format_todo_list",
    "_analyze_tool_result_for_todo_update",
    "_generate_tool_result_summary"
]