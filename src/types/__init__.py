"""Type definitions and schemas package.

This package contains all type definitions, Pydantic models, and validation schemas
used throughout the DeepFlame Agent system.
"""

from .skill_types import SkillMetadata, SkillContent

__version__ = "1.0.0"

__all__ = [
    "SkillMetadata",
    "SkillContent"
]