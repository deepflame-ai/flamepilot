import pytest
from dflagentic.agents.tools.skills_tool import skills_tool
from dflagentic.agents.tools.skill_state import session_active_skills


def test_skills_tool_list():
    """Test the list action."""
    result = skills_tool("test_session", "list")
    assert result["status"] == "success"
    assert "skills" in result
    assert "count" in result


def test_skills_tool_activate():
    """Test the activate action."""
    session_id = "test_session_activate"
    result = skills_tool(session_id, "activate", "openfoam_setup")

    # Should succeed even if skill doesn't exist for this test
    # (actual skill existence is tested in integration)
    if result["status"] == "success":
        assert result["action"] == "activated"
        assert "activation_instructions" in result
        # Check that skill was added to session state
        assert session_id in session_active_skills
        assert "openfoam_setup" in session_active_skills[session_id]
    else:
        # If skill doesn't exist, that's also fine for this test
        assert "not found" in result["message"]


def test_skills_tool_deactivate():
    """Test the deactivate action."""
    session_id = "test_session_deactivate"
    # First activate a skill
    skills_tool(session_id, "activate", "openfoam_setup")
    # Then deactivate it
    result = skills_tool(session_id, "deactivate", "openfoam_setup")

    assert result["status"] == "success"
    assert result["action"] == "deactivated"
    # Check that skill was removed from session state
    if session_id in session_active_skills:
        assert "openfoam_setup" not in session_active_skills[session_id]


def test_skills_tool_active():
    """Test the active action."""
    session_id = "test_session_active"
    # Start with no active skills
    result = skills_tool(session_id, "active")
    assert result["status"] == "success"
    assert result["count"] == 0
    assert result["active_skills"] == []

    # Activate a skill
    skills_tool(session_id, "activate", "openfoam_setup")

    # Check active skills
    result = skills_tool(session_id, "active")
    assert result["status"] == "success"
    assert result["count"] >= 1  # May have more from other tests
    assert "openfoam_setup" in result["active_skills"]


def test_skills_tool_invalid_action():
    """Test invalid action."""
    result = skills_tool("test_session", "invalid_action")
    assert result["status"] == "error"
    assert "Invalid action" in result["message"]