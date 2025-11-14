"""Type definitions for the skills system.

This module defines the data structures used by the skills system for
metadata storage and content loading.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Any, Optional


@dataclass
class SkillMetadata:
    """Minimal metadata for skill discovery and relevance assessment.

    Contains only the essential information needed to determine if a skill
    is relevant to a user query, without loading full skill content.
    """
    name: str
    description: str
    skill_path: Path

    def __post_init__(self):
        """Validate metadata after initialization."""
        if not self.name or len(self.name) > 64:
            raise ValueError(f"Invalid skill name: {self.name}")
        if not self.description or len(self.description) > 200:
            raise ValueError(f"Invalid skill description: {self.description}")


@dataclass
class SkillContent:
    """Full skill content loaded progressively.

    Contains the complete skill information including instructions,
    category details, and resource references.
    """
    metadata: SkillMetadata
    instructions: str
    category: str = "general"
    complexity: int = 1
    triggers: list[str] = field(default_factory=list)
    prerequisites: list[str] = field(default_factory=list)
    version: str = "1.0.0"
    resources: Dict[str, Any] = field(default_factory=dict)


__all__ = ["SkillMetadata", "SkillContent"]