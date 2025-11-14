"""File management utilities for the CLI."""

from pathlib import Path
from typing import Dict, Optional


class FileManager:
    """Manages file loading and context for the CLI."""

    def __init__(self):
        self.loaded_files: Dict[str, str] = {}
        self.current_context: Optional[str] = None

    def load_file(self, file_path: str) -> str:
        """Load a file and store its content."""
        try:
            path = Path(file_path)
            if not path.exists():
                return f"Error: File '{file_path}' does not exist"

            if not path.is_file():
                return f"Error: '{file_path}' is not a file"

            # Check file size (limit to 1MB for safety)
            if path.stat().st_size > 1024 * 1024:
                return f"Error: File '{file_path}' is too large (max 1MB)"

            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()

            # Store file content
            self.loaded_files[str(path.absolute())] = content
            self.current_context = str(path.absolute())

            # Show file info
            lines = len(content.splitlines())
            size_kb = path.stat().st_size / 1024
            return f"Loaded file: {path.name} ({lines} lines, {size_kb:.1f} KB)"

        except Exception as e:
            return f"Error loading file '{file_path}': {e}"

    def list_files(self) -> str:
        """List all loaded files."""
        if not self.loaded_files:
            return "No files currently loaded"

        file_list = []
        for file_path, content in self.loaded_files.items():
            current_indicator = " (current)" if file_path == self.current_context else ""
            lines = len(content.splitlines())
            file_list.append(f"  - {Path(file_path).name}{current_indicator} - {lines} lines")

        return "Loaded Files:\n" + "\n".join(file_list)

    def show_context(self, current_agent: str) -> str:
        """Show current context information."""
        if not self.current_context:
            return "No file context currently set"

        file_path = Path(self.current_context)
        content = self.loaded_files[self.current_context]
        lines = len(content.splitlines())

        return f"""Current Context:
  File: {file_path.name}
  Path: {self.current_context}
  Lines: {lines}
  Agent: {current_agent}"""

    def clear_context(self) -> str:
        """Clear current file context."""
        if self.current_context:
            old_context = self.current_context
            self.current_context = None
            return f"Cleared context: {Path(old_context).name}"
        else:
            return "No context to clear"

    def get_context_content(self, max_length: int = 2000) -> Optional[str]:
        """Get current context content for agent queries."""
        if self.current_context and self.current_context in self.loaded_files:
            return self.loaded_files[self.current_context][:max_length]
        return None