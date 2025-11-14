"""Skill registry for discovering and managing CFD skills.

This module provides a singleton registry that discovers skills from the
skills/ directory, parses their metadata, and manages dynamic docstring
generation for the skills_tool function.
"""

import logging
from pathlib import Path
from typing import Dict, Optional, Callable

try:
    import yaml
except ImportError:
    yaml = None

from dflagentic.agent_types.skill_types import SkillMetadata

logger = logging.getLogger(__name__)


class SkillRegistry:
    """Singleton registry for skill discovery and management.

    This class handles:
    - Discovering skills from the skills/ directory
    - Parsing minimal YAML metadata from SKILL.md files
    - Generating dynamic docstrings for skills_tool
    - Providing progressive loading capabilities
    """

    _instance: Optional['SkillRegistry'] = None
    _skills: Dict[str, SkillMetadata] = {}
    _skills_tool_func: Optional[Callable] = None

    def __new__(cls) -> 'SkillRegistry':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def register_skills_tool(cls, func: Callable) -> None:
        """Register the skills_tool function for docstring updates."""
        cls._skills_tool_func = func
        cls._update_docstring()
        logger.debug("Registered skills_tool function with registry")

    @classmethod
    def discover_skills(cls) -> None:
        """Discover all skills from the skills/ directory."""
        # Get the project root directory (relative to this file)
        current_file = Path(__file__)
        project_root = current_file.parent.parent.parent.parent.parent  # src/dflagentic/agents/tools -> project root
        skills_path = project_root / "skills"

        if not skills_path.exists():
            logger.warning(f"Skills directory not found at {skills_path}")
            return

        cls._skills.clear()
        discovered_count = 0

        for skill_dir in skills_path.iterdir():
            if skill_dir.is_dir():
                # Check for SKILL.md (uppercase) first, then skill.md (lowercase)
                skill_md_path = skill_dir / "SKILL.md"
                if not skill_md_path.exists():
                    skill_md_path = skill_dir / "skill.md"
                    if not skill_md_path.exists():
                        continue

                metadata = cls._parse_skill_metadata(skill_md_path)
                if metadata:
                    skill_name = skill_dir.name
                    cls._skills[skill_name] = metadata
                    discovered_count += 1
                    logger.info(f"Discovered skill: {skill_name}")

        cls._update_docstring()
        logger.info(f"Skill discovery completed: {discovered_count} skills found")

    @classmethod
    def _parse_skill_metadata(cls, skill_md_path: Path) -> Optional[SkillMetadata]:
        """Parse minimal metadata from a SKILL.md file."""
        if yaml is None:
            logger.error("PyYAML not available for skill metadata parsing")
            return None

        try:
            content = skill_md_path.read_text(encoding='utf-8')

            # Check for YAML frontmatter
            if not content.startswith('---'):
                logger.warning(f"No YAML frontmatter in {skill_md_path}")
                return None

            # Split on second --- marker
            parts = content.split('---', 2)
            if len(parts) < 2:
                logger.warning(f"Incomplete YAML frontmatter in {skill_md_path}")
                return None

            yaml_content = parts[1].strip()

            # Parse YAML
            metadata_dict = yaml.safe_load(yaml_content)

            if not metadata_dict:
                logger.warning(f"Empty YAML frontmatter in {skill_md_path}")
                return None

            # Extract required fields
            name = metadata_dict.get('name', '').strip()
            description = metadata_dict.get('description', '').strip()

            if not name or not description:
                logger.warning(f"Missing required fields in {skill_md_path}")
                return None

            return SkillMetadata(
                name=name,
                description=description,
                skill_path=skill_md_path.parent
            )

        except Exception as e:
            logger.error(f"Failed to parse skill metadata from {skill_md_path}: {e}")
            return None

    @classmethod
    def _update_docstring(cls) -> None:
        """Update the skills_tool function's __doc__ attribute."""
        if not cls._skills_tool_func:
            return

        base_doc = '''🔍 DISCOVER & ACCESS SPECIALIZED DOMAIN KNOWLEDGE

CRITICAL: Always check for relevant skills FIRST when users ask about specialized topics!
Skills provide detailed, expert-level guidance that goes beyond general knowledge.

Actions:
- list: Show all available specialized skills and their expertise areas
- load <skill_name>: Load detailed instructions and workflows for specific expertise
- activate <skill_name>: Make skill guidance active for current task
- deactivate <skill_name>: Remove skill from active context
- info <skill_name>: Get detailed information about a skill's capabilities

⚠️  IMPORTANT: If user query matches any skill description, ALWAYS use 'load' or 'activate'
to access specialized knowledge before providing general guidance!

Available skills:
'''

        if not cls._skills:
            docstring = base_doc + "No skills currently available."
        else:
            skill_lines = []
            for skill_name in sorted(cls._skills.keys()):
                metadata = cls._skills[skill_name]
                desc = metadata.description
                if len(desc) > 100:
                    desc = desc[:97] + "..."
                skill_lines.append(f"- {skill_name}: {desc}")
            docstring = base_doc + "\n".join(skill_lines)

        cls._skills_tool_func.__doc__ = docstring
        logger.debug(f"Updated skills_tool docstring with {len(cls._skills)} skills")

    @classmethod
    def get_skill(cls, skill_name: str) -> Optional[SkillMetadata]:
        """Get metadata for a specific skill."""
        return cls._skills.get(skill_name)

    @classmethod
    def list_skills(cls) -> Dict[str, SkillMetadata]:
        """Get all discovered skills."""
        return cls._skills.copy()

    @classmethod
    def has_skill(cls, skill_name: str) -> bool:
        """Check if a skill exists."""
        return skill_name in cls._skills

    @classmethod
    def get_skill_names(cls) -> list[str]:
        """Get list of all skill names."""
        return list(cls._skills.keys())


# Convenience functions for external access
def get_skill_registry() -> SkillRegistry:
    """Get the singleton skill registry instance."""
    return SkillRegistry()


def discover_skills() -> None:
    """Discover all skills (convenience function)."""
    SkillRegistry.discover_skills()


def get_skill(skill_name: str) -> Optional[SkillMetadata]:
    """Get a skill by name (convenience function)."""
    return SkillRegistry.get_skill(skill_name)


__all__ = [
    "SkillRegistry",
    "get_skill_registry",
    "discover_skills",
    "get_skill"
]