"""CLI utilities for readline, history, and completion."""

import readline
from pathlib import Path
from typing import List, Callable, Optional


class CLIUtils:
    """Utilities for CLI functionality like history and completion."""

    def __init__(self, history_file: Path, completer_func: Callable[[str, int], Optional[str]]):
        self.history_file = history_file
        self.completer_func = completer_func

    def setup_readline(self) -> None:
        """Setup readline for command history and completion."""
        # Load history if exists
        if self.history_file.exists():
            try:
                readline.read_history_file(str(self.history_file))
            except Exception:
                pass

        # Set history length
        readline.set_history_length(1000)

        # Setup tab completion
        readline.set_completer(self.completer_func)
        readline.parse_and_bind("tab: menu-complete")
        readline.parse_and_bind("set show-all-if-ambiguous on")
        readline.parse_and_bind("set completion-ignore-case on")

    def save_history(self) -> None:
        """Save command history to file."""
        try:
            readline.write_history_file(str(self.history_file))
        except Exception:
            pass

    def show_history(self) -> str:
        """Show command history."""
        history_length = readline.get_current_history_length()
        if history_length == 0:
            return "No command history available."

        history_lines = []
        for i in range(1, history_length + 1):
            cmd = readline.get_history_item(i)
            if cmd:
                history_lines.append(f"{i:3d}: {cmd}")

        return "Command History:\n" + "\n".join(history_lines[-10:]) + "\n... (use 'history' to see more)"

    def clear_history(self) -> str:
        """Clear command history."""
        readline.clear_history()
        if self.history_file.exists():
            self.history_file.unlink()
        return "Command history cleared."


def create_completer(available_agents: List[str], list_sessions_func: Callable[[], List[str]]) -> Callable[[str, int], Optional[str]]:
    """Create a tab completer function."""
    def completer(text: str, state: int) -> Optional[str]:
        commands = ['/help', '/agents', '/status', '/exit', '/quit', '/history', '/clear', '/use', '/sessions', '/session', '/load', '/files', '/context', '/clear-context']

        # Get the current line buffer to understand context
        line_buffer = readline.get_line_buffer()

        # Only provide completion if input starts with "/"
        if not line_buffer.startswith('/'):
            return None

        # Handle '/use' command completion
        if line_buffer.startswith('/use '):
            # User is typing '/use <agent>', complete agent names
            agent_part = line_buffer[5:].strip().lower()
            agent_options = [agent for agent in available_agents
                            if agent.lower().startswith(agent_part)]
            if state < len(agent_options):
                return agent_options[state]
        elif line_buffer == '/use':
            # User typed '/use' and pressed tab, show all agents
            agent_options = [f"/use {agent}" for agent in available_agents]
            if state < len(agent_options):
                return agent_options[state]

        # Handle '/session' command completion
        elif line_buffer.startswith('/session '):
            # User is typing '/session <session_id>', complete session names
            session_part = line_buffer[9:].strip().lower()
            session_options = [session for session in list_sessions_func()
                              if session.lower().startswith(session_part)]
            if state < len(session_options):
                return session_options[state]
        elif line_buffer == '/session':
            # User typed '/session' and pressed tab, show all sessions
            session_options = [f"/session {session}" for session in list_sessions_func()]
            if state < len(session_options):
                return session_options[state]

        # Regular command completion - complete the full command
        options = [cmd for cmd in commands if len(cmd) > len(text) and cmd.startswith(text)]

        if state < len(options):
            return options[state][1:]
        return None

    return completer