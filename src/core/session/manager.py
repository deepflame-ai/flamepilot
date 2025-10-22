"""Session state management.

This module handles session state persistence and retrieval.
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

# from .types import SessionInfo, SessionState  # Will be imported when needed


class SessionManager:
    """Manages session state persistence and retrieval."""

    def __init__(self, sessions_dir: Optional[Path] = None):
        self.sessions_dir = sessions_dir or Path.home() / ".openfoam_sessions"
        self.sessions_dir.mkdir(exist_ok=True)

    def save_session_state(self, session_id: str, current_agent: str,
                          timestamp: str, todos: list) -> None:
        """Save current session state to disk."""
        session_file = self.sessions_dir / f"{session_id}.json"

        session_data = {
            "session_id": session_id,
            "current_agent": current_agent,
            "timestamp": timestamp,
            "todos": todos,
            "last_updated": datetime.now().isoformat()
        }

        try:
            with open(session_file, 'w') as f:
                json.dump(session_data, f, indent=2)
        except Exception as e:
            print(f"Warning: Could not save session state: {e}")

    def load_session_state(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Load session state from disk."""
        session_file = self.sessions_dir / f"{session_id}.json"

        if not session_file.exists():
            return None

        try:
            with open(session_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Warning: Could not load session state: {e}")
            return None

    def list_sessions(self) -> list[str]:
        """List all available session IDs."""
        if not self.sessions_dir.exists():
            return []

        return [f.stem for f in self.sessions_dir.glob("*.json")]

    def delete_session(self, session_id: str) -> bool:
        """Delete a session file."""
        session_file = self.sessions_dir / f"{session_id}.json"

        if session_file.exists():
            try:
                session_file.unlink()
                return True
            except Exception as e:
                print(f"Warning: Could not delete session: {e}")

        return False


__all__ = ["SessionManager"]