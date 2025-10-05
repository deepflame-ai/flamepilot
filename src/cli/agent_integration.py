"""Agent integration utilities for the CLI."""

import asyncio
import sys
from typing import Dict, Any, Optional, List, Callable, AsyncGenerator, Literal, Union
import time

from google.genai import types
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService

from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.sessions import InMemorySessionService

# Dynamic agent loading will be implemented later
# For now, use hardcoded agents that match the registry

# Global session service
session_service = InMemorySessionService()

# Agent model
AGENT_MODEL = LiteLlm(model="deepseek/deepseek-chat")

# Event types for streaming
EventType = Literal[
    'tool_call_start', 'tool_call_complete', 'tool_call_progress',
    'iteration_start', 'iteration_complete', 'delegation_start',
    'delegation_complete', 'error', 'final_response'
]

StreamingEvent = Dict[str, Any]  # Structure: {'type': EventType, 'data': Any, 'timestamp': float, 'iteration': int}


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
    print(f'DEBUG: Generating summary for tool result: {result= }')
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


class ToolProcessor:
    """Processes tool calls from agent responses."""

    def __init__(self, agent, session_id: str):
        self.agent = agent
        self.session_id = session_id
        self.tool_map = self._build_tool_map()

    def _build_tool_map(self) -> Dict[str, Any]:
        """Build a mapping of tool names to functions."""
        tool_map = {}
        if hasattr(self.agent, 'tools') and self.agent.tools:
            for tool_func in self.agent.tools:
                tool_map[tool_func.__name__] = tool_func
        return tool_map

    async def process_tool_calls(self, tool_calls: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Process a list of tool calls and return results."""
        results = []

        for tool_call in tool_calls:
            tool_name = tool_call.get('name')
            tool_args = tool_call.get('arguments', {})

            if tool_name in self.tool_map:
                try:
                    # Execute the tool function
                    tool_func = self.tool_map[tool_name]
                    result = await self._execute_tool(tool_func, tool_args)
                    results.append({
                        "tool_call_id": tool_call.get('id'),
                        "name": tool_name,
                        "result": result
                    })
                except Exception as e:
                    results.append({
                        "tool_call_id": tool_call.get('id'),
                        "name": tool_name,
                        "error": str(e)
                    })
            else:
                results.append({
                    "tool_call_id": tool_call.get('id'),
                    "name": tool_name,
                    "error": f"Tool '{tool_name}' not found"
                })

        return results

    async def _execute_tool(self, tool_func, args: Dict[str, Any]) -> Any:
        """Execute a tool function with given arguments."""
        # Inject session_id for session-aware tools
        if tool_func.__name__ == 'todoread':
            args['session_id'] = self.session_id
        elif tool_func.__name__ == 'todowrite':
            # For todowrite, session_id is the first parameter, so insert it at the beginning
            args = {'session_id': self.session_id, **args}

        # For now, assume tools are synchronous functions
        # In a real implementation, this might need to handle async tools
        try:
            if asyncio.iscoroutinefunction(tool_func):
                return await tool_func(**args)
            elif tool_func.__name__ in ['todowrite', 'todoread']:
                # Execute todo tools synchronously to avoid import/threading issues
                return tool_func(**args)
            else:
                # Run in thread pool for other synchronous functions
                loop = asyncio.get_event_loop()
                return await loop.run_in_executor(None, tool_func, **args)
        except TypeError as e:
            if 'missing' in str(e) and 'required positional argument' in str(e):
                return {"status": "error", "error_message": f"Tool {tool_func.__name__} called with missing arguments: {str(e)}"}
            return {"status": "error", "error_message": str(e)}
        except Exception as e:
            return {"status": "error", "error_message": str(e)}


async def call_agent_async_streaming(
    runner: Runner,
    user_id: str,
    session_id: str,
    query: str
) -> AsyncGenerator[StreamingEvent, None]:
    """Call the agent asynchronously with streaming events for real-time feedback.

    Focuses on tool transparency and final results rather than intermediate text streaming.

    Yields events as they occur during agent processing:
    - tool_call_start: Enhanced tool initiation with args and metadata
    - tool_call_complete: Tool completion with results, timing, and status
    - tool_call_progress: Optional progress updates for long-running tools
    - iteration_start/complete: Multi-step reasoning progress
    - delegation_start/complete: Sub-agent delegation
    - error: Processing errors
    - final_response: Complete final response text (no intermediate chunks)
    """
    content = types.Content(role="user", parts=[types.Part(text=query)])

    # Initialize tool processor for the current agent
    tool_processor = ToolProcessor(runner.agent, session_id)



    max_iterations = 2
    iteration = 0
    final_response_text = ""

    yield {
        'type': 'iteration_start',
        'data': {'message': f'Starting agent processing for session {session_id}'},
        'timestamp': time.time(),
        'iteration': 0
    }

    while iteration < max_iterations:
        iteration += 1

        yield {
            'type': 'iteration_start',
            'data': {'iteration': iteration, 'max_iterations': max_iterations},
            'timestamp': time.time(),
            'iteration': iteration
        }

        current_response_text = ""
        tool_calls_detected = False
        tool_calls = []
        finish_reason = None

        try:
            # Stream events from this iteration
            async for event in runner.run_async(
                user_id=user_id, session_id=session_id, new_message=content
            ):
                # Process the streaming response
                if hasattr(event, 'content') and event.content and event.content.parts:
                    for part in event.content.parts:
                        if hasattr(part, 'text') and part.text:
                            chunk_text = part.text.strip()
                            if chunk_text:
                                current_response_text += chunk_text
                                final_response_text += chunk_text

                                # NO LONGER yielding response_chunk events - only final response

                        # Check for function responses - tool results provided by the model
                        elif hasattr(part, 'function_response') and part.function_response:
                            # Model is providing tool result directly, log it
                            func_response = part.function_response
                            tool_name = getattr(func_response, 'name', 'unknown_tool')
                            response_data = getattr(func_response, 'response', {})

                            # Yield tool completion event with model-provided result
                            yield {
                                'type': 'tool_call_complete',
                                'data': {
                                    'tool_name': tool_name,
                                    'call_id': getattr(func_response, 'id', f'response_{iteration}'),
                                    'status': 'success',
                                    'execution_time': 0.0,  # Model-provided, no execution time
                                    'result_summary': _generate_tool_result_summary({'name': tool_name, 'result': response_data}),
                                    'has_detailed_results': True,
                                    'model_provided_result': response_data
                                },
                                'timestamp': time.time(),
                                'iteration': iteration
                            }

                        # Check for function calls - tool use initiated
                        elif hasattr(part, 'function_call') and part.function_call:
                            tool_calls_detected = True
                            tool_call_info = {
                                'id': getattr(part.function_call, 'id', f'call_{iteration}'),
                                'name': getattr(part.function_call, 'name', ''),
                                'arguments': getattr(part.function_call, 'arguments', {}),
                                'call_timestamp': time.time()
                            }
                            tool_calls.append(tool_call_info)

                            # Yield enhanced tool call start event
                            yield {
                                'type': 'tool_call_start',
                                'data': {
                                    'tool_name': tool_call_info['name'],
                                    'tool_args': tool_call_info['arguments'],
                                    'call_id': tool_call_info['id'],
                                    'estimated_complexity': _estimate_tool_complexity(tool_call_info['name'], tool_call_info['arguments'])
                                },
                                'timestamp': tool_call_info['call_timestamp'],
                                'iteration': iteration
                            }

                # Check finish reason
                if hasattr(event, 'finish_reason'):
                    finish_reason = event.finish_reason

            # NOTE: Delegation detection disabled - sub-agents are called as tools

        except Exception as e:
            yield {
                'type': 'error',
                'data': {'message': f'Error during iteration {iteration}: {str(e)}', 'iteration': iteration},
                'timestamp': time.time(),
                'iteration': iteration
            }
            break

        # Process tool calls that need manual execution
        # (skip tools that already have model-provided results)
        if tool_calls_detected:
            try:
                tool_start_times = {call['id']: call['call_timestamp'] for call in tool_calls}
                tool_results = await tool_processor.process_tool_calls(tool_calls)

                # Yield enhanced tool completion events for manually executed tools
                for i, result in enumerate(tool_results):
                    call_id = result.get('tool_call_id')
                    start_time = tool_start_times.get(call_id, time.time())
                    execution_time = time.time() - start_time

                    # Generate result summary
                    result_summary = _generate_tool_result_summary(result)

                    # Check for automatic todo updates
                    completed_todo_id = None
                    tool_name = result.get('name', '')
                    if 'result' in result and tool_name and tool_name not in ['todowrite', 'todoread']:
                        tool_call_info = next((call for call in tool_calls if call['id'] == call_id), None)
                        if tool_call_info:
                            completed_todo_id = _analyze_tool_result_for_todo_update(
                                tool_name, tool_call_info['arguments'], result, session_id
                            )

                    yield {
                        'type': 'tool_call_complete',
                        'data': {
                            'tool_name': result.get('name'),
                            'call_id': call_id,
                            'status': 'success' if 'result' in result else 'error',
                            'execution_time': execution_time,
                            'result_summary': result_summary,
                            'has_detailed_results': bool(result.get('result')),
                            'error': result.get('error'),
                            'execution_type': 'manual',  # Distinguish from model-provided results
                            'completed_todo_id': completed_todo_id
                        },
                        'timestamp': time.time(),
                        'iteration': iteration
                    }

                # Continue with tool results as new input
                if tool_results:
                    tool_content = f"Tool '{tool_results[0]['name']}' result: "
                    if 'result' in tool_results[0]:
                        tool_content += str(tool_results[0]['result'])
                    elif 'error' in tool_results[0]:
                        tool_content += f"Error: {tool_results[0]['error']}"

                    content = types.Content(
                        role="tool",
                        parts=[types.Part(text=tool_content)]
                    )
                    continue

            except Exception as e:
                yield {
                    'type': 'error',
                    'data': {'message': f'Error processing tool calls: {str(e)}'},
                    'timestamp': time.time(),
                    'iteration': iteration
                }
                break

        # NOTE: Delegation handling disabled - sub-agents are called as tools

        # Check if we need to continue iterating
        should_continue = (
            tool_calls_detected or
            finish_reason in ["tool-calls", "incomplete", "continue"] or
            (current_response_text and any(phrase in current_response_text.lower() for phrase in
                                          ["i need to", "let me check", "i should", "next i'll", "then i can"]))
        )

        yield {
            'type': 'iteration_complete',
            'data': {
                'iteration': iteration,
                'should_continue': should_continue,
                'finish_reason': finish_reason,
                'response_length': len(current_response_text)
            },
            'timestamp': time.time(),
            'iteration': iteration
        }

        if should_continue and iteration < max_iterations:
            # Prepare next iteration input
            if current_response_text:
                follow_up = f"Based on your previous response, please continue with the next steps: {current_response_text[:200]}..."
                content = types.Content(role="user", parts=[types.Part(text=follow_up)])
            else:
                follow_up = "Please continue with the analysis or next steps."
                content = types.Content(role="user", parts=[types.Part(text=follow_up)])
        else:
            break

    # Yield final response
    yield {
        'type': 'final_response',
        'data': {'text': final_response_text or "The agent completed the analysis but did not provide a final response."},
        'timestamp': time.time(),
        'iteration': iteration
    }


async def call_agent_async(runner: Runner, user_id: str, session_id: str, query: str, streaming: bool = False) -> Optional[str]:
    """Call the agent asynchronously with the user's query using iterative problem-solving logic.

    This implements the core orchestrator pattern described in main_logic.md:
    - Iterative loop for multi-step problem solving
    - Tool call detection and execution
    - Sub-agent delegation
    - State management across iterations

    Args:
        runner: The agent runner instance
        user_id: User identifier
        session_id: Session identifier
        query: User query
        streaming: If True, returns streaming events instead of final response

    Returns:
        Final response string if streaming=False, otherwise yields StreamingEvent objects
    """
    if streaming:
        # When streaming is requested, this function now acts as a generator
        # But since the return type is still Optional[str] for backwards compatibility,
        # we'll raise an error to indicate the caller should use call_agent_async_streaming
        raise ValueError("Use call_agent_async_streaming() for streaming responses")

    # Collect all streaming events and return final response
    final_response = None
    async for event in call_agent_async_streaming(runner, user_id, session_id, query):
        if event['type'] == 'final_response':
            final_response = event['data']['text']
        # For backwards compatibility, we don't print intermediate events here
        # The CLI will handle that when using streaming mode

    return final_response


def detect_delegation(response: str) -> tuple[bool, Optional[str]]:
    """Detect if the response indicates delegation to a sub-agent.

    Returns:
        Tuple of (delegation_detected, agent_name)
    """
    response_lower = response.lower()

    # Check for delegation patterns
    delegation_patterns = [
        "transferring to",
        "let me connect you with",
        "i'll transfer you to",
        "delegating to",
        "switching to",
        "connecting you with",
        "let me search",
        "i'll look up",
        "let me find",
        "i'll get",
        "let me check"
    ]

    for pattern in delegation_patterns:
        if pattern in response_lower:
            # Try to extract agent name based on content
            if any(word in response_lower for word in ["tutorial", "article", "knowledge", "explain", "concept"]):
                return True, "knowledge_aggregation"
            elif any(word in response_lower for word in ["code", "source", "analyze", "debug"]):
                return True, "code_analysis"
            elif any(word in response_lower for word in ["setup", "simulation", "troubleshoot", "help", "assist"]):
                return True, "user_assistance"

    return False, None


def get_available_agents() -> Dict[str, str]:
    """Get the mapping of available agents."""
    # Use the CLI's implementation
    from .cli import get_available_agents as cli_get_available_agents
    return cli_get_available_agents()


def get_agent_objects() -> Dict[str, Agent]:
    """Get the mapping of agent objects."""
    # Use the CLI's implementation
    from .cli import get_agent_objects as cli_get_agent_objects
    return cli_get_agent_objects()


def get_session_service() -> InMemorySessionService:
    """Get the global session service."""
    return session_service