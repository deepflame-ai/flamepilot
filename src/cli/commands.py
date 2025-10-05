"""Command classes for CLI command pattern."""

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .command_handlers import CommandHandlers
    from .cli import OpenFOAMCLI


class Command:
    """Base class for CLI commands."""

    def __init__(self, handlers: 'CommandHandlers'):
        self.handlers = handlers

    def execute(self, cli: 'OpenFOAMCLI', command: str = "") -> Any:
        """Execute the command. Subclasses should override."""
        raise NotImplementedError


class HelpCommand(Command):
    def execute(self, cli: 'OpenFOAMCLI', command: str = "") -> str:
        return self.handlers.get_help_text(cli.session_id, cli.current_agent)


class AgentsCommand(Command):
    def execute(self, cli: 'OpenFOAMCLI', command: str = "") -> str:
        return self.handlers.list_agents(cli.current_agent)


class StatusCommand(Command):
    def execute(self, cli: 'OpenFOAMCLI', command: str = "") -> str:
        return self.handlers.get_status(cli.current_agent, cli.session_id)


class HistoryCommand(Command):
    def execute(self, cli: 'OpenFOAMCLI', command: str = "") -> str:
        return self.handlers.show_history()


class ClearCommand(Command):
    def execute(self, cli: 'OpenFOAMCLI', command: str = "") -> str:
        return self.handlers.clear_history()


class SessionsCommand(Command):
    def execute(self, cli: 'OpenFOAMCLI', command: str = "") -> str:
        return self.handlers.list_sessions_command(cli.session_id)


class FilesCommand(Command):
    def execute(self, cli: 'OpenFOAMCLI', command: str = "") -> str:
        return self.handlers.list_files()


class ContextCommand(Command):
    def execute(self, cli: 'OpenFOAMCLI', command: str = "") -> str:
        return self.handlers.show_context(cli.current_agent)


class ClearContextCommand(Command):
    def execute(self, cli: 'OpenFOAMCLI', command: str = "") -> str:
        return self.handlers.clear_context()


class UseCommand(Command):
    def execute(self, cli: 'OpenFOAMCLI', command: str = "") -> tuple[str, str]:
        return self.handlers.switch_agent(command, cli.current_agent)


class SessionCommand(Command):
    def execute(self, cli: 'OpenFOAMCLI', command: str = "") -> tuple[str, str, str]:
        return self.handlers.switch_session(command, cli.current_agent, cli.session_id)


class LoadCommand(Command):
    def execute(self, cli: 'OpenFOAMCLI', command: str = "") -> str:
        return self.handlers.load_file(command)


class StreamingCommand(Command):
    def execute(self, cli: 'OpenFOAMCLI', command: str = "") -> str:
        parts = command.strip().split()
        if len(parts) < 2:
            return f"Streaming is currently {'enabled' if cli.streaming_enabled else 'disabled'}"

        action = parts[1].lower()
        if action in ['on', 'enable', 'true']:
            cli.streaming_enabled = True
            return "Streaming responses enabled"
        elif action in ['off', 'disable', 'false']:
            cli.streaming_enabled = False
            return "Streaming responses disabled"
        else:
            return f"Invalid streaming command. Use '/streaming on' or '/streaming off'"