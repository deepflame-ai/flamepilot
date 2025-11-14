"""Simplified CLI interface for DeepFlame Agent System.

This module provides a clean command-line interface that focuses on
user interaction and delegates business logic to core modules.
"""

import sys
import os
import asyncio
import argparse
import logging
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

# Logging will be configured in main() based on dev mode

from google.adk.runners import Runner

from .agent_integration import (
    call_agent_async, call_agent_async_streaming, get_session_service,
    get_available_agents, get_agent_objects
)
from dflagentic.config.loader import load_config

from dflagentic.agents.agent import create_root_agent
from dflagentic.agents.tools.todo_state import session_todos

# CLI components
from .session.manager import SessionManager
from .file.manager import FileManager
from .util.helpers import CLIUtils, create_completer
from .command.handlers import CommandHandlers

# Agent imports
from dflagentic.agents.agent import create_root_agent
from dflagentic.agents.tools.todo_state import session_todos
from dflagentic.agents.tools.skill_state import session_active_skills

class OpenFOAMCLI:
    """Simplified command-line interface for DeepFlame Agent System.

    This class focuses on user interface and routing, delegating business logic
    to appropriate core modules.
    """

    def __init__(self, dev_mode=False):
        self.dev_mode = dev_mode
        self.running = True

        # Initialize CLI components
        self.sessions_dir = Path.home() / ".openfoam_sessions"
        self.history_file = Path.home() / ".openfoam_cli_history"

        self.session_manager = SessionManager(self.sessions_dir)
        self.file_manager = FileManager()

        # Get available agents (now with dev mode support)
        self.available_agents = get_available_agents(dev_mode=self.dev_mode)
        self.agent_objects = get_agent_objects(dev_mode=self.dev_mode)
        self.current_agent = "deepflame_agent"
        self.session_id = "cli_session_001"

        # Load streaming configuration
        config = load_config()
        cli_config = config.get('cli', {}).get('streaming', {})
        self.streaming_enabled = True
        self.response_streaming_enabled = cli_config.get('enable_response_streaming', True)
        self.chunk_display_delay = cli_config.get('chunk_display_delay', 0.0)

        # Setup CLI utilities
        self.completer_func = create_completer(
            list(self.available_agents.keys()),
            self.session_manager.list_sessions
        )
        self.cli_utils = CLIUtils(self.history_file, self.completer_func)
        self.command_handlers = CommandHandlers(
            self.available_agents, self.session_manager, self.file_manager, self.cli_utils
        )

        # Initialize session components
        self.runner = None
        self.USER_ID = "test_user"
        self.APP_NAME = "DeepFlame Agent CLI"

    async def initialize_session(self):
        """Initialize the session for the CLI."""
        self.cli_utils.setup_readline()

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

        # Load session state if exists
        session_data = self.session_manager.load_session_state(self.session_id)
        if session_data:
            saved_agent = session_data.get("current_agent", "deepflame_agent")
            # Check if the saved agent is still available, otherwise use default
            if saved_agent in self.agent_objects:
                self.current_agent = saved_agent
            else:
                print(f"Warning: Saved agent '{saved_agent}' not found, using default 'deepflame_agent'")
                self.current_agent = "deepflame_agent"
                # Update the session data with the correct agent
                session_data["current_agent"] = "deepflame_agent"
                self.session_manager.save_session_state(
                    session_data["session_id"],
                    session_data["current_agent"],
                    session_data.get("timestamp", ""),
                    session_data.get("todos", [])
                )

            # Load todos
            from dflagentic.agents.tools.todo_models import TodoInfo
            todos_data = session_data.get("todos", [])
            session_todos[self.session_id] = [TodoInfo(**t) for t in todos_data]

            # Load active skills
            active_skills_data = session_data.get("active_skills", [])
            session_active_skills[self.session_id] = set(active_skills_data)

            print(f"Session '{self.session_id}' loaded")
        else:
            print("New session created")
            self._save_session_state()

        print("Type '/help' for available commands, 'exit' or 'quit' to quit")
        print("Use ↑/↓ arrows for command history, Tab for command completion\n")

        # Initialize runner
        session_service = get_session_service()
        self.new_session = await session_service.create_session(
            app_name=self.APP_NAME,
            user_id=self.USER_ID,
            session_id=self.session_id,
        )

        self.runner = Runner(
            agent=self.agent_objects[self.current_agent],
            app_name=self.APP_NAME,
            session_service=session_service,
        )

    def _save_session_state(self):
        """Save current session state."""
        import time
        timestamp = str(time.time())
        todos = [t.model_dump() for t in session_todos.get(self.session_id, [])]
        active_skills = list(session_active_skills.get(self.session_id, []))
        self.session_manager.save_session_state(
            self.session_id, self.current_agent, timestamp, todos, active_skills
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
        if not self.runner:
            return "Error: Session not initialized. Please restart the CLI."

        try:
            # TODO: Check and display current todos at the start of conversation
            # await self._check_and_display_todos()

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
                        return ""
                    except Exception as e:
                        return f"Error calling agent '{self.current_agent}': {e}"
            else:
                # Use legacy batch mode
                response = await call_agent_async(self.runner, self.USER_ID, self.session_id, context)
                return ""
        except Exception as e:
            return f"Error calling agent '{self.current_agent}': {e}"

    async def display_streaming_event(self, event):
        """Display a streaming event to the user with enhanced tool transparency."""
        # Use the new EventDisplay class with Rich support
        from dflagentic.core.streaming.display import EventDisplay

        display = EventDisplay(
            output_stream=sys.stdout,
            show_timestamps=False,
            dev_mode=self.dev_mode,
            use_rich=True  # Enable Rich for better UI
        )

        display.display_event(event)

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

    # TODO: Implement todo checking
    # async def _check_and_display_todos(self) -> None:
    #     """Automatically check and display current todos at conversation start."""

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

    # Configure logging based on dev mode
    # TEMPORARY: Disable extra logs in dev mode, keep only raw event data
    if args.dev:
        # Temporarily disabled: DEBUG level and detailed format
        # logging.basicConfig(
        #     level=logging.DEBUG,
        #     format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        # )
        # Use normal logging instead
        logging.basicConfig(
            level=logging.WARNING,
            format='%(levelname)s - %(message)s'
        )
    else:
        logging.basicConfig(
            level=logging.WARNING,
            format='%(levelname)s - %(message)s'
        )

    # Handle subcommands
    if args.command == 'auth':
        from .auth.manager import handle_auth_command
        handle_auth_command(args)
        return

    if args.command == 'model':
        from .model.manager import handle_model_command
        handle_model_command(args)
        return

    # Default: run interactive CLI
    # CRITICAL: Capture working directory at startup for security containment
    working_directory = os.getcwd()
    os.environ['AGENT_WORKING_DIR'] = working_directory

    # TEMPORARY: Disable working directory display in dev mode
    # if args.dev:
    #     print(f"Agent working directory: {working_directory}")

    cli = OpenFOAMCLI(dev_mode=args.dev)
    asyncio.run(cli.run())




if __name__ == "__main__":
    main()
