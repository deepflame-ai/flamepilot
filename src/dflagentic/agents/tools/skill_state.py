"""Global state management for active skills per session."""

from typing import Dict, Set

# Global state for active skills per session
# Key: session_id, Value: set of active skill names
session_active_skills: Dict[str, Set[str]] = {}