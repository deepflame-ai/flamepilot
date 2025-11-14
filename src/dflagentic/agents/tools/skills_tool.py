"""Skills tool for accessing specialized CFD workflows.

This module provides the main skills_tool function that allows the agent
to access specialized CFD skills and workflows through progressive loading.
"""

import logging
from pathlib import Path
from typing import Dict, Any, Optional, cast

from .skill_registry import SkillRegistry, SkillMetadata
from .skill_state import session_active_skills

logger = logging.getLogger(__name__)


def skills_tool(session_id: str, action: str, skill_name: Optional[str] = None) -> Dict[str, Any]:
    """🔍 DISCOVER & ACCESS SPECIALIZED DOMAIN KNOWLEDGE

    CRITICAL: Always check for relevant skills FIRST when users ask about specialized topics!
    Skills provide detailed, expert-level guidance that goes beyond general knowledge.

    Args:
        session_id: The session identifier for which to manage skills
        action: Action to perform (list, load, activate, deactivate, info)
        skill_name: Name of the skill for actions that require it

    Actions:
    - list: Show all available specialized skills and their expertise areas
    - load <skill_name>: Load detailed instructions and workflows for specific expertise
    - activate <skill_name>: Make skill guidance active for current task
    - deactivate <skill_name>: Remove skill from active context
    - info <skill_name>: Get detailed information about a skill's capabilities

    ⚠️  IMPORTANT: If user query matches any skill description, ALWAYS use 'load' or 'activate'
    to access specialized knowledge before providing general guidance!

    Available skills: [auto-generated from skills/ directory - check these first!]
    """
    # Note: This docstring gets dynamically updated by SkillRegistry
    pass
    try:
        if action == "list":
            return _handle_list_action()
        elif action == "load" and skill_name:
            return _handle_load_action(skill_name)
        elif action == "activate" and skill_name:
            return _handle_activate_action(skill_name, session_id)
        elif action == "deactivate" and skill_name:
            return _handle_deactivate_action(skill_name, session_id)
        elif action == "active":
            return _handle_active_action(session_id)
        elif action == "info" and skill_name:
            return _handle_info_action(skill_name)
        else:
            return {
                "status": "error",
                "message": f"Invalid action '{action}' or missing skill_name",
                "usage": "Actions: list, load <skill_name>, activate <skill_name>, deactivate <skill_name>, active, info <skill_name>"
            }
    except Exception as e:
        logger.error(f"Error in skills_tool: {e}")
        return {
            "status": "error",
            "message": f"Internal error: {str(e)}"
        }


def _handle_active_action(session_id: str) -> Dict[str, Any]:
    """Handle the 'active' action - return currently active skills for session."""
    active_skills = list(session_active_skills.get(session_id, []))
    skill_details = []

    for skill_name in active_skills:
        if SkillRegistry.has_skill(skill_name):
            metadata = SkillRegistry.get_skill(skill_name)
            if metadata:
                skill_details.append({
                    "name": skill_name,
                    "description": metadata.description
                })
            else:
                skill_details.append({
                    "name": skill_name,
                    "description": "Skill metadata not available"
                })

    return {
        "status": "success",
        "active_skills": active_skills,
        "skill_details": skill_details,
        "count": len(active_skills),
        "message": f"Found {len(active_skills)} active skills in session"
    }


def _handle_list_action() -> Dict[str, Any]:
    """Handle the 'list' action - return all available skills."""
    skills = SkillRegistry.list_skills()

    if not skills:
        return {
            "status": "success",
            "message": "No skills available",
            "skills": [],
            "count": 0
        }

    skill_list = []
    for name, metadata in skills.items():
        skill_list.append({
            "name": name,
            "description": metadata.description,
            "path": str(metadata.skill_path)
        })

    return {
        "status": "success",
        "skills": skill_list,
        "count": len(skill_list)
    }


def _handle_load_action(skill_name: str) -> Dict[str, Any]:
    """Handle the 'load' action - load full skill content."""
    if not SkillRegistry.has_skill(skill_name):
        return {
            "status": "error",
            "message": f"Skill '{skill_name}' not found",
            "available_skills": SkillRegistry.get_skill_names()
        }

    # For now, return Level 1 metadata
    # TODO: Implement Level 2 full content loading
    metadata = cast(SkillMetadata, SkillRegistry.get_skill(skill_name))

    return {
        "status": "success",
        "skill": skill_name,
        "level": 1,
        "metadata": {
            "name": metadata.name,
            "description": metadata.description,
            "path": str(metadata.skill_path)
        },
        "message": "Skill metadata loaded. Full instructions available via progressive loading."
    }


def _handle_activate_action(skill_name: str, session_id: Optional[str] = None) -> Dict[str, Any]:
    """Handle the 'activate' action - make skill active and provide content loading instructions."""
    if not SkillRegistry.has_skill(skill_name):
        return {
            "status": "error",
            "message": f"Skill '{skill_name}' not found",
            "available_skills": SkillRegistry.get_skill_names()
        }

    metadata = cast(SkillMetadata, SkillRegistry.get_skill(skill_name))
    skill_path = metadata.skill_path / "SKILL.md"

    # Check if SKILL.md exists
    if not skill_path.exists():
        return {
            "status": "error",
            "message": f"Skill '{skill_name}' activated but SKILL.md not found at {skill_path}",
            "skill": skill_name,
            "action": "activated",
            "description": metadata.description
        }

    # Persist skill activation in session state if session_id provided
    if session_id:
        if session_id not in session_active_skills:
            session_active_skills[session_id] = set()
        session_active_skills[session_id].add(skill_name)
        active_count = len(session_active_skills[session_id])

    active_count = len(session_active_skills.get(session_id, [])) if session_id else 0
    return {
        "status": "success",
        "skill": skill_name,
        "action": "activated",
        "message": f"Skill '{skill_name}' activated ({active_count} total active skills). Use read tool to load detailed guidance.",
        "description": metadata.description,
        "activation_instructions": {
            "tool": "read",
            "filePath": str(skill_path),
            "description": f"Load detailed {skill_name} guidance and workflows"
        }
    }


def _handle_deactivate_action(skill_name: str, session_id: Optional[str] = None) -> Dict[str, Any]:
    """Handle the 'deactivate' action - remove skill from active session."""
    if not SkillRegistry.has_skill(skill_name):
        return {
            "status": "error",
            "message": f"Skill '{skill_name}' not found",
            "available_skills": SkillRegistry.get_skill_names()
        }

    # Remove skill from session state if session_id provided
    if session_id and session_id in session_active_skills:
        session_active_skills[session_id].discard(skill_name)
        # Clean up empty sets
        if not session_active_skills[session_id]:
            del session_active_skills[session_id]

    return {
        "status": "success",
        "skill": skill_name,
        "action": "deactivated",
        "message": f"Skill '{skill_name}' deactivated from current session"
    }


def _handle_info_action(skill_name: str) -> Dict[str, Any]:
    """Handle the 'info' action - provide detailed skill information."""
    if not SkillRegistry.has_skill(skill_name):
        return {
            "status": "error",
            "message": f"Skill '{skill_name}' not found",
            "available_skills": SkillRegistry.get_skill_names()
        }

    metadata = cast(SkillMetadata, SkillRegistry.get_skill(skill_name))
    skill_path = metadata.skill_path

    # Gather additional information about the skill
    info = {
        "name": metadata.name,
        "description": metadata.description,
        "path": str(skill_path),
        "files": {}
    }

    # Check for additional files in the skill directory
    skill_md_path = skill_path / "SKILL.md"
    if not skill_md_path.exists():
        skill_md_path = skill_path / "skill.md"

    if skill_md_path.exists():
        info["files"]["skill_file"] = str(skill_md_path)
        info["files"]["has_templates"] = (skill_path / "templates").exists()
        info["files"]["has_scripts"] = (skill_path / "scripts").exists()
        info["files"]["has_examples"] = (skill_path / "examples").exists()

        # Get file size as rough indicator of content completeness
        try:
            file_size = skill_md_path.stat().st_size
            info["content_size"] = file_size
            info["content_status"] = "complete" if file_size > 100 else "minimal"
        except:
            info["content_size"] = 0
            info["content_status"] = "unknown"

    return {
        "status": "success",
        "skill": skill_name,
        "info": info
    }


# Register this function with the skill registry
SkillRegistry.register_skills_tool(skills_tool)


__all__ = ["skills_tool"]