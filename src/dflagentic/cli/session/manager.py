"""Session management utilities for the CLI."""

import json
from pathlib import Path
from typing import List, Optional, Dict, Any


class SessionManager:
    """Manages CLI session persistence and state."""

    def __init__(self, sessions_dir: Path):
        self.sessions_dir = sessions_dir
        self._ensure_sessions_dir()

    def _ensure_sessions_dir(self) -> None:
        """Ensure sessions directory exists."""
        self.sessions_dir.mkdir(exist_ok=True)

    def save_session_state(self, session_id: str, current_agent: str, timestamp: str, todos: Optional[List[Dict[str, Any]]] = None, active_skills: Optional[List[str]] = None) -> None:
        """Save current session state to file."""
        try:
            session_file = self.sessions_dir / f"{session_id}.json"
            session_data = {
                "current_agent": current_agent,
                "session_id": session_id,
                "timestamp": timestamp,
                "todos": todos or [],
                "active_skills": active_skills or []
            }
            with open(session_file, 'w') as f:
                json.dump(session_data, f, indent=2)
        except Exception as e:
            print(f"Warning: Could not save session state: {e}")

    def load_session_state(self, session_id: str) -> Optional[dict]:
        """Load session state from file."""
        try:
            session_file = self.sessions_dir / f"{session_id}.json"
            if session_file.exists():
                with open(session_file, 'r') as f:
                    data = json.load(f)
                    # Ensure todos key exists
                    if "todos" not in data:
                        data["todos"] = []
                    # Ensure active_skills key exists
                    if "active_skills" not in data:
                        data["active_skills"] = []
                    return data
        except Exception as e:
            print(f"Warning: Could not load session state: {e}")
        return None

    def list_sessions(self) -> List[str]:
        """List all available sessions."""
        sessions = []
        try:
            for session_file in self.sessions_dir.glob("*.json"):
                sessions.append(session_file.stem)
        except Exception:
            pass
        return sorted(sessions)