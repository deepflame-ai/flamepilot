"""Refactored Interactive CLI interface for OpenFOAM Agent Team."""

import sys
import os
import asyncio
import time
import argparse
from pathlib import Path
from typing import List

# Add src directory to path for imports during development
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

# Import agent classes and create instances for CLI
from dotenv import load_dotenv
load_dotenv()

from google.adk.runners import Runner

from .agent_integration import call_agent_async, call_agent_async_streaming, get_session_service
from config import load_config

from agents.agent import root_agent

def get_available_agents():
    """Get available agents - now only contains the root agent."""
    return {"openfoam_agent": "Agent system focused on combustion CFD using OpenFOAM"}

def get_agent_objects():
    """Get agent objects mapping - now only contains the root agent."""
    return {"openfoam_agent": root_agent}
from .session_manager import SessionManager
from .file_manager import FileManager
from .cli_utils import CLIUtils, create_completer
from .command_handlers import CommandHandlers
from agents.tools.todo_state import session_todos


class OpenFOAMCLI:
    """Interactive command-line interface for OpenFOAM Agent Team."""

    def __init__(self, session_manager=None, file_manager=None, cli_utils=None, command_handlers=None, streaming_enabled=True, response_streaming_enabled=None, dev_mode: bool = False):
        self.current_agent = "openfoam_agent"
        self.available_agents = get_available_agents()
        self.agent_objects = get_agent_objects()
        self.running = True
        self.session_id = "cli_session_001"
        self.sessions_dir = Path.home() / ".openfoam_sessions"
        self.history_file = Path.home() / ".openfoam_cli_history"
        self.streaming_enabled = streaming_enabled

        # Load streaming configuration
        config = load_config()
        cli_config = config.get('cli', {}).get('streaming', {})
        self.response_streaming_enabled = response_streaming_enabled if response_streaming_enabled is not None else cli_config.get('enable_response_streaming', True)
        self.chunk_display_delay = cli_config.get('chunk_display_delay', 0.0)
        self.dev_mode = dev_mode

        # Initialize components (dependency injection with defaults)
        self.initialize_components(session_manager, file_manager, cli_utils, command_handlers)

    def initialize_components(self, session_manager=None, file_manager=None, cli_utils=None, command_handlers=None):
        """Initialize managers, completer, and handlers."""
        self.session_manager = session_manager or SessionManager(self.sessions_dir)
        self.file_manager = file_manager or FileManager()

        self.completer_func = create_completer(
            list(self.available_agents.keys()),
            self.session_manager.list_sessions
        )
        self.cli_utils = cli_utils or CLIUtils(self.history_file, self.completer_func)
        self.command_handlers = command_handlers or CommandHandlers(
            self.available_agents, self.session_manager, self.file_manager, self.cli_utils
        )

    async def initialize_session(self):
        """Initialize the session for the CLI."""
        self.cli_utils.setup_readline()

        APP_NAME = "DeepFlame Agent CLI"
        USER_ID = "test_user"

        self.APP_NAME = APP_NAME
        self.USER_ID = USER_ID

        session_service = get_session_service()
        self.new_session = await session_service.create_session(
            app_name=APP_NAME,
            user_id=USER_ID,
            session_id=self.session_id,
        )

        self.runner = Runner(
            agent=self.agent_objects["openfoam_agent"],  # Start with root agent
            app_name=APP_NAME,
            session_service=session_service,
        )

        # Try to load session state
        session_data = self.session_manager.load_session_state(self.session_id)
        # Display ASCII art banner
        print(r"""
 ______   _______  _______  _______  _______  ___      _______  __   __  _______ 
|      | |       ||       ||       ||       ||   |    |   _   ||  |_|  ||       |
|  _    ||    ___||    ___||    _  ||    ___||   |    |  |_|  ||       ||    ___|
| | |   ||   |___ |   |___ |   |_| ||   |___ |   |    |       ||       ||   |___ 
| |_|   ||    ___||    ___||    ___||    ___||   |___ |       ||       ||    ___|
|       ||   |___ |   |___ |   |    |   |    |       ||   _   || ||_|| ||   |___ 
|______| |_______||_______||___|    |___|    |_______||__| |__||_|   |_||_______|

                        DeepFlame CFD Agent System v1.0
        """)

        if session_data:
            self.current_agent = session_data.get("current_agent", "openfoam_agent")
            # Load todos
            from agents.tools.todo_models import TodoInfo
            todos_data = session_data.get("todos", [])
            session_todos[self.session_id] = [TodoInfo(**t) for t in todos_data]
            print(f"Session '{self.session_id}' loaded")
        else:
            print("New session created")
            self._save_session_state()

        print("Type '/help' for available commands, 'exit' or 'quit' to quit")
        print("Use ↑/↓ arrows for command history, Tab for command completion\n")

    def _save_session_state(self):
        """Save current session state."""
        import time
        timestamp = str(time.time())
        todos = [t.model_dump() for t in session_todos.get(self.session_id, [])]
        self.session_manager.save_session_state(
            self.session_id, self.current_agent, timestamp, todos
        )

    async def process_user_input(self, user_input: str) -> str:
        """Process user input and return response."""
        if not user_input.strip():
            return ""

        user_input_lower = user_input.lower()

        if user_input_lower in ['exit', 'quit', '/exit', '/quit']:
            self.running = False
            self.cli_utils.save_history()
            self._save_session_state()
            return "Goodbye!"

        # Route to command or agent query handler
        if user_input.startswith('/'):
            return self.handle_command(user_input)
        else:
            return await self.handle_agent_query(user_input)

    def handle_command(self, user_input: str) -> str:
        """Handle command inputs (prefixed with /)."""
        command_name = user_input[1:].lower()

        # Use command registry for standard commands
        if command_name in self.command_handlers.commands:
            return self.command_handlers.commands[command_name].execute(self)

        # Special commands with parameters
        if command_name.startswith('use '):
            response, self.current_agent = self.command_handlers.switch_agent(user_input, self.current_agent)
            self._save_session_state()
            return response

        if command_name.startswith('session '):
            response, self.current_agent, self.session_id = self.command_handlers.switch_session(
                user_input, self.current_agent, self.session_id
            )
            return response

        if command_name.startswith('load '):
            return self.command_handlers.load_file(user_input)

        return f"Unknown command: /{command_name}. Type /help for available commands."

    async def handle_agent_query(self, user_input: str) -> str:
        """Handle agent query inputs."""
        try:
            # Check and display current todos at the start of conversation
            await self._check_and_display_todos()

            agent = self.agent_objects[self.current_agent]
            context = user_input
            context_content = self.file_manager.get_context_content()
            if context_content:
                context = f"\nFile Context: {self.file_manager.current_context}\n{context_content}"

            if self.streaming_enabled:
                if self.response_streaming_enabled:
                    # Use streaming mode with incremental response display
                    response_parts = []
                    first_chunk = True

                    try:
                        async for event in call_agent_async_streaming(self.runner, self.USER_ID, self.session_id, context):
                            await self.display_streaming_event(event)
                            if event.type == 'final_response':
                                response_parts.append(event.data.get('text', ''))
                        # return f"Agent '{self.current_agent}' response:\n{''.join(response_parts)}"
                        return ""
                    except Exception as e:
                        return f"Error calling agent '{self.current_agent}': {e}"
            else:
                # Use legacy batch mode
                response = await call_agent_async(self.runner, self.USER_ID, self.session_id, context)
                # return f"Agent '{self.current_agent}' response:\n{response}"
                return ""
        except Exception as e:
            return f"Error calling agent '{self.current_agent}': {e}"

    async def display_streaming_event(self, event):
        """Display a streaming event to the user with enhanced tool transparency."""
        # Handle both dict and object formats for backward compatibility
        if isinstance(event, dict):
            event_type = event.get('type')
            data = event.get('data', {})
        else:
            event_type = event.type
            data = event.data
        if self.dev_mode:
            print(f"\n[DEV]:\n{event}\n")

        if event_type == 'tool_call_start':
            # Enhanced tool call display with arguments and complexity
            tool_name = data.get('tool_name', 'unknown_tool')
            complexity = data.get('estimated_complexity', 'medium')
            tool_args = data.get('tool_args', {})

            # Debug: print what we have
            if self.dev_mode:
                print(f"[DEBUG] tool_name: {tool_name}, tool_args: {tool_args}")

            args_preview = self._format_tool_args(tool_args, tool_name)

            print(f"\n🔧 [TOOL] {tool_name}")
            if args_preview:
                # Special display for bash tools - show command prominently
                if tool_name in ['bash', 'openfoam_bash', 'deepflame_bash']:
                    print(f"   Command: {args_preview}")
                else:
                    print(f"   Args: {args_preview}")
            elif tool_name in ['bash', 'openfoam_bash', 'deepflame_bash'] and self.dev_mode:
                # If no command found for bash tools, show a warning in dev mode
                print(f"   [WARNING] No command found in tool_args: {tool_args}")
            print(f"   Status: Running... (estimated: {self._get_eta_text(complexity)})", end='', flush=True)

        elif event_type == 'tool_call_complete':
            # Enhanced completion display with timing and results
            tool_name = data['tool_name']
            status = data['status']
            execution_time = data['execution_time']
            result_summary = data['result_summary']
            execution_type = data.get('execution_type', 'manual')

            # Show execution source
            source_indicator = "🤖" if execution_type == 'model' else "🔧"

            if status == 'error':
                print(f"\n{source_indicator} [TOOL] {tool_name} ❌ Failed in {execution_time:.2f}s")
                error_details = data.get('error', 'Unknown error')
                print(f"   Error Details:")
                self._display_formatted_error(error_details)
            else:
                time_display = f" ({execution_time:.2f}s)" if execution_time > 0 else ""
                print(f"\n{source_indicator} [TOOL] {tool_name} ✅ Completed{time_display}")
                if result_summary:
                    print(f"   Result: {result_summary}")
                if execution_type == 'model':
                    print(f"   Source: Model-provided result")

        elif event_type == 'tool_call_progress':
            # Optional progress updates for long-running tools
            print(f"   Progress: {data.get('message', 'Working...')}", end='\r', flush=True)



        elif event_type == 'iteration_start':
            if hasattr(event, 'iteration') and event.iteration > 0:
                print(f"\n🔄 [ITERATION {event.iteration}] Analyzing...")

        elif event_type == 'response_chunk':
            # Display response chunks immediately for real-time feedback
            chunk_text = data.get('text', '')
            if chunk_text:
                print(f"\n🤖 [AGENT] \n{chunk_text}\n", end='', flush=True)

        elif event_type == 'final_response':
            # Final response completion is handled in main loop
            pass

        elif event_type == 'error':
            print(f"\n❌ [ERROR] {data['message']}")

        # final_response is handled in the main processing loop

    def _format_tool_args(self, args, tool_name=None):
        """Format tool arguments for display."""
        if not args:
            return ""

        # Special handling for bash tools - show command prominently
        if tool_name in ['bash', 'openfoam_bash', 'deepflame_bash']:
            command = args.get('command', '')
            description = args.get('description', '')
            if command:
                # For bash tools, return just the command (will be displayed separately)
                return command
            return ""

        # Default formatting for other tools
        formatted = []
        for key, value in args.items():
            if isinstance(value, str) and len(value) > 50:
                formatted.append(f"{key}=\"{value[:47]}...\"")
            else:
                formatted.append(f"{key}={repr(value)[:50]}")

        return ", ".join(formatted)

    def _get_eta_text(self, complexity: str) -> str:
        """Get estimated time text based on complexity."""
        if complexity == 'low':
            return "1-2s"
        elif complexity == 'medium':
            return "2-5s"
        elif complexity == 'high':
            return "5-15s"
        else:
            return "2-5s"

    async def _check_and_display_todos(self) -> None:
        """Automatically check and display current todos at conversation start."""
        try:
            # Import todoread dynamically to avoid import issues
            import sys
            import os
            src_path = os.path.join(os.path.dirname(__file__), '..')
            if src_path not in sys.path:
                sys.path.insert(0, src_path)

            from ..agents.tools.todo_tools import todoread
            from .agent_integration import _format_todo_list

            # Call todoread to get current todos
            todo_result = todoread(self.session_id)

            if todo_result and 'data' in todo_result:
                todos = todo_result['data'].get('metadata', {}).get('todos', [])
                if todos:
                    print(f"\n📋 Current Session Todos:")
                    print(_format_todo_list(todos))
                    print()
        except Exception as e:
            # Don't fail the conversation if todo check fails, just continue silently
            pass

    def _display_formatted_error(self, error: str) -> None:
        """Format and display error details with proper indentation and line wrapping."""
        # Split error into lines and indent each line
        lines = str(error).split('\n')
        for line in lines:
            # Wrap long lines at 80 characters for readability
            wrapped_lines = self._wrap_text(line, 80)
            for wrapped_line in wrapped_lines:
                print(f"     {wrapped_line}")

    def _wrap_text(self, text: str, width: int) -> list[str]:
        """Simple text wrapping utility."""
        if len(text) <= width:
            return [text]

        lines = []
        while len(text) > width:
            # Find a good break point (space or break at width)
            break_point = text.rfind(' ', 0, width)
            if break_point == -1:
                break_point = width

            lines.append(text[:break_point])
            text = text[break_point:].lstrip()

        if text:
            lines.append(text)
        return lines

    def get_prompt(self) -> str:
        """Get the CLI prompt string."""
        return f"[{self.current_agent}] > "

    async def run(self):
        """Run the main CLI loop."""
        await self.initialize_session()

        while self.running:
            try:
                print("\n\n")
                user_input = input(self.get_prompt()).strip()
                response = await self.process_user_input(user_input)
                if response:
                    print(f"\n{response}\n")
            except KeyboardInterrupt:
                print("\n\nUse 'exit' or 'quit' to exit properly.")
            except EOFError:
                print("\n\nGoodbye!")
                break
            except Exception as e:
                print(f"\nError: {e}")


def main():
    """Main entry point for the CLI."""
    parser = argparse.ArgumentParser(prog="df-agent", description="DeepFlame Agent CLI")
    parser.add_argument("-dev", "--dev", action="store_true", help="Enable developer debug output")

    # Add subcommands
    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Auth subcommand
    auth_parser = subparsers.add_parser('auth', help='Authentication commands')
    auth_subparsers = auth_parser.add_subparsers(dest='auth_command', help='Auth subcommands')

    # auth login
    auth_subparsers.add_parser('login', help='Login to a model provider')

    # auth list
    auth_subparsers.add_parser('list', help='List configured providers')

    # auth remove
    remove_parser = auth_subparsers.add_parser('remove', help='Remove provider credentials')
    remove_parser.add_argument('provider', help='Provider to remove')

    # auth status
    auth_subparsers.add_parser('status', help='Show authentication status')

    # Model subcommand
    model_parser = subparsers.add_parser('model', help='Model management commands')
    model_subparsers = model_parser.add_subparsers(dest='model_command', help='Model subcommands')

    # model list
    model_subparsers.add_parser('list', help='List available models for configured providers')

    # model switch
    switch_parser = model_subparsers.add_parser('switch', help='Switch to a different model')
    switch_parser.add_argument('model', help='Model name to switch to')

    # model current
    model_subparsers.add_parser('current', help='Show currently active model')

    args = parser.parse_args()

    # Handle subcommands
    if args.command == 'auth':
        from .auth import handle_auth_command
        handle_auth_command(args)
        return

    if args.command == 'model':
        from .model import handle_model_command
        handle_model_command(args)
        return

    # Default: run interactive CLI
    # CRITICAL: Capture working directory at startup for security containment
    working_directory = os.getcwd()
    os.environ['AGENT_WORKING_DIR'] = working_directory

    if args.dev:
        print(f"Agent working directory: {working_directory}")

    cli = OpenFOAMCLI(dev_mode=args.dev)
    asyncio.run(cli.run())




if __name__ == "__main__":
    main()
