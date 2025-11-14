"""Command handlers for the CLI."""

import readline
from pathlib import Path
from typing import Dict, List, Any

from .registry import (
    HelpCommand, AgentsCommand, StatusCommand, HistoryCommand, ClearCommand,
    SessionsCommand, FilesCommand, ContextCommand, ClearContextCommand, StreamingCommand
)


class CommandHandlers:
    """Handles CLI command processing."""

    def __init__(self, available_agents: Dict[str, str], session_manager: Any,
                 file_manager: Any, cli_utils: Any):
        self.available_agents = available_agents
        self.session_manager = session_manager
        self.file_manager = file_manager
        self.cli_utils = cli_utils

        # Command registry using command pattern
        self.commands = {
            'help': HelpCommand(self),
            'agents': AgentsCommand(self),
            'status': StatusCommand(self),
            'history': HistoryCommand(self),
            'clear': ClearCommand(self),
            'sessions': SessionsCommand(self),
            'files': FilesCommand(self),
            'context': ContextCommand(self),
            'clear-context': ClearContextCommand(self),
            'streaming': StreamingCommand(self),
        }

    def get_help_text(self, session_id: str, current_agent: str) -> str:
        """Return help text for available commands."""
        return f"""
 Available Commands:
   /help                   - Show this help message
   /agents                 - List available agents
   /use <agent>            - Switch to different agent
   /sessions               - List available sessions
   /session <id>           - Switch to different session
   /status                 - Show current session status
   /history                - Show command history
   /clear                  - Clear command history
   /streaming <on|off>     - Enable/disable streaming responses
   /load <file>            - Load a file into context
   /files                  - List loaded files
   /context                - Show current context
   /clear-context          - Clear current context
   exit, quit, /exit, /quit - Exit the CLI

 Navigation:
   ↑/↓ arrows             - Navigate command history
   Tab                    - Auto-complete commands (when starting with /)

  <any other text>       - Send query to current agent

Current Session:        {session_id}
Current Agent:          {current_agent} - {self.available_agents[current_agent]}
"""

    def list_agents(self, current_agent: str) -> str:
        """List available agents."""
        agents_list = []
        for agent_name, description in self.available_agents.items():
            current_indicator = " (current)" if agent_name == current_agent else ""
            agents_list.append(f"  - {agent_name}{current_indicator} - {description}")

        return "Available Agents:\n" + "\n".join(agents_list)

    def get_status(self, current_agent: str, session_id: str) -> str:
        """Get current session status."""
        history_length = readline.get_current_history_length()
        sessions_count = len(self.session_manager.list_sessions())
        loaded_files_count = len(self.file_manager.loaded_files)
        current_file = Path(self.file_manager.current_context).name if self.file_manager.current_context else "None"

        return f"""Session Status:
  Current Agent: {current_agent}
  Session ID: {session_id}
  Current Context: {current_file}
  Loaded Files: {loaded_files_count}
  Command History: {history_length} commands
  Saved Sessions: {sessions_count}
  Active: Yes
"""

    def show_history(self) -> str:
        """Show command history."""
        return self.cli_utils.show_history()

    def clear_history(self) -> str:
        """Clear command history."""
        return self.cli_utils.clear_history()

    def switch_agent(self, command: str, current_agent: str) -> tuple[str, str]:
        """Switch to a different agent."""
        parts = command.split()
        if len(parts) < 2:
            return "Usage: /use <agent_name>\nAvailable agents: " + ", ".join(self.available_agents.keys()), current_agent

        agent_name = parts[1]
        if agent_name in self.available_agents:
            old_agent = current_agent
            current_agent = agent_name
            return f"Switched from '{old_agent}' to '{agent_name}' - {self.available_agents[agent_name]}", current_agent
        else:
            return f"Unknown agent: {agent_name}\nAvailable agents: " + ", ".join(self.available_agents.keys()), current_agent

    def list_sessions_command(self, session_id: str) -> str:
        """List all available sessions."""
        sessions = self.session_manager.list_sessions()
        if not sessions:
            return "No saved sessions found."

        current_indicator = " (current)" if session_id in sessions else ""
        session_list = [f"  - {session}{current_indicator}" for session in sessions]
        return "Available Sessions:\n" + "\n".join(session_list)

    def switch_session(self, command: str, current_agent: str, current_session_id: str) -> tuple[str, str, str]:
        """Switch to a different session."""
        parts = command.split()
        if len(parts) < 2:
            return "Usage: /session <session_id>\nAvailable sessions: " + ", ".join(self.session_manager.list_sessions()), current_agent, current_session_id

        new_session_id = parts[1]
        session_data = self.session_manager.load_session_state(new_session_id)
        if session_data:
            current_agent = session_data.get("current_agent", current_agent)
            return f"Switched to session: {new_session_id}", current_agent, new_session_id
        else:
            # Create new session
            return f"Created new session: {new_session_id} (switched from {current_session_id})", current_agent, new_session_id

    def load_file(self, command: str) -> str:
        """Load a file command."""
        if not command.startswith('/load '):
            return "Usage: /load <file_path>"
        file_path = command[6:]
        return self.file_manager.load_file(file_path)

    def list_files(self) -> str:
        """List loaded files."""
        return self.file_manager.list_files()

    def show_context(self, current_agent: str) -> str:
        """Show current context."""
        return self.file_manager.show_context(current_agent)

    def clear_context(self) -> str:
        """Clear current context."""
        return self.file_manager.clear_context()