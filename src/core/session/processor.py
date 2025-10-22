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

from src.config.loader import load_config
from src.core.tool.executor import ToolExecutor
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
        from agents.tools.todo_state import session_todos
        from agents.tools.todo_tools import todowrite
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


# Import streaming events from the dedicated module
from src.core.streaming.events import StreamingEvent, EventType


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

        max_iterations = 2
        iteration = 0
        final_response_text = ""
        displayed_chunks = set() if enable_deduplication else None
        response_started = False

        yield StreamingEvent(
            author=agent_name,
            streaming_type='iteration_start',
            streaming_data={'message': f'Starting agent processing for session {self.session_id}'},
            iteration=0
        )

        while iteration < max_iterations:
            iteration += 1

            yield StreamingEvent(
                author=agent_name,
                streaming_type='iteration_start',
                streaming_data={'iteration': iteration, 'max_iterations': max_iterations},
                iteration=iteration
            )

            current_response_text = ""
            tool_calls_detected = False
            tool_calls = []
            model_provided_tool_calls = set()
            finish_reason = None

            try:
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
                                yield StreamingEvent.from_event(
                                    event=event,
                                    streaming_type='tool_call_complete',
                                    streaming_data={
                                        'tool_name': tool_name,
                                        'call_id': call_id,
                                        'status': 'success',
                                        'execution_time': 0.0,  # Model-provided, no execution time
                                        'result_summary': _generate_tool_result_summary({'name': tool_name, 'result': response_data}),
                                        'has_detailed_results': True,
                                        'model_provided_result': response_data
                                    },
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
                                    iteration=iteration,
                                    event_category='tool_execution',
                                    tool_metadata={
                                        'tool_name': tool_call_info['name'],
                                        'call_id': tool_call_info['id'],
                                        'args_count': len(tool_call_info['arguments']),
                                        'estimated_complexity': _estimate_tool_complexity(tool_call_info['name'], tool_call_info['arguments'])
                                    },
                                    performance_metrics={
                                        'call_start_time': tool_call_info['call_timestamp']
                                    }
                                )

                    # Check finish reason
                    if hasattr(event, 'finish_reason'):
                        finish_reason = event.finish_reason

                # Process tool calls that need manual execution
                if tool_calls_detected:
                    try:
                        # Filter out tool calls that already have model-provided results
                        manual_tool_calls = [call for call in tool_calls if call['id'] not in model_provided_tool_calls]

                        if manual_tool_calls:
                            tool_start_times = {call['id']: call['call_timestamp'] for call in manual_tool_calls}
                            tool_results = await self.tool_executor.process_tool_calls(manual_tool_calls)

                            # Yield enhanced tool completion events for manually executed tools
                            for i, result in enumerate(tool_results):
                                call_id = result.call_id
                                start_time = tool_start_times.get(call_id, time.time())
                                execution_time = time.time() - start_time

                                # Generate result summary
                                result_summary = _generate_tool_result_summary({'name': result.tool_name, 'result': result.result, 'error': result.error})

                                # Check for automatic todo updates
                                completed_todo_id = None
                                tool_name = result.tool_name
                                if result.result and tool_name and tool_name not in ['todowrite', 'todoread']:
                                    tool_call_info = next((call for call in manual_tool_calls if call['id'] == call_id), None)
                                    if tool_call_info:
                                        completed_todo_id = _analyze_tool_result_for_todo_update(
                                            tool_name, tool_call_info['arguments'], {'result': result.result}, self.session_id
                                        )

                                yield StreamingEvent(
                                    author=agent_name,
                                    streaming_type='tool_call_complete',
                                    streaming_data={
                                        'tool_name': result.tool_name,
                                        'call_id': call_id,
                                        'status': result.status,
                                        'execution_time': execution_time,
                                        'result_summary': result_summary,
                                        'has_detailed_results': bool(result.result),
                                        'error': result.error,
                                        'execution_type': 'manual',  # Distinguish from model-provided results
                                        'completed_todo_id': completed_todo_id
                                    },
                                    iteration=iteration
                                )

                    except Exception as e:
                        yield StreamingEvent(
                            author=agent_name,
                            streaming_type='error',
                            streaming_data={'message': f'Error processing tool calls: {str(e)}'},
                            iteration=iteration
                        )
                        break



                # Check if we need to continue iterating
                should_continue = (
                    tool_calls_detected or
                    finish_reason in ["tool-calls", "incomplete", "continue"]
                )

                yield StreamingEvent(
                    author=agent_name,
                    streaming_type='iteration_complete',
                    streaming_data={
                        'iteration': iteration,
                        'should_continue': should_continue,
                        'finish_reason': finish_reason,
                        'response_length': len(current_response_text)
                    },
                    iteration=iteration
                )

                if should_continue and iteration < max_iterations:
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
                yield StreamingEvent(
                    author=agent_name,
                    streaming_type='error',
                    streaming_data={'message': f'Error during iteration {iteration}: {str(e)}', 'iteration': iteration},
                    iteration=iteration
                )
                break

        # Yield final response with completion marker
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
                'unique_chunks_displayed': len(displayed_chunks) if displayed_chunks is not None else 0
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