"""Agent integration utilities for the CLI."""

import asyncio
import sys
import json
from typing import Dict, Any, Optional, List, Callable, AsyncGenerator, Literal, Union
import time

from google.genai import types
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService

from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.sessions import InMemorySessionService

from pydantic import Field
from dflagentic.config.loader import load_config

# Import from dflagentic.core modules
from dflagentic.core.session.processor import (
    SessionProcessor,
    _estimate_tool_complexity,
    _format_todo_list,
    _analyze_tool_result_for_todo_update,
    _generate_tool_result_summary
)
from dflagentic.core.streaming.events import StreamingEvent

# Dynamic agent loading will be implemented later
# For now, use hardcoded agents that match the registry

# Global session service
session_service = InMemorySessionService()

# Agent model
AGENT_MODEL = LiteLlm(model="deepseek/deepseek-chat")

# Event types imported from dflagentic.core module


# Helper functions moved to core modules


# ToolProcessor moved to core modules
async def call_agent_async_streaming(
    runner: Runner,
    user_id: str,
    session_id: str,
    query: str
) -> AsyncGenerator[StreamingEvent, None]:
    """Call the agent asynchronously with streaming events for real-time feedback.

    Focuses on tool transparency and final results rather than intermediate text streaming.

    Yields events as they occur during agent processing:
    - tool_call_start: Enhanced tool initiation with args and metadata
    - tool_call_complete: Tool completion with results, timing, and status
    - tool_call_progress: Optional progress updates for long-running tools
    - iteration_start/complete: Multi-step reasoning progress
    - delegation_start/complete: Sub-agent delegation
    - error: Processing errors
    - final_response: Complete final response text (no intermediate chunks)
    """
    # Initialize session processor for the current agent
    session_processor = SessionProcessor(runner, session_id)

    # Delegate to the session processor
    async for event in session_processor.call_agent_async_streaming(user_id, query):
        yield event


async def call_agent_async(runner: Runner, user_id: str, session_id: str, query: str, streaming: bool = False) -> Optional[str]:
    """Call the agent asynchronously with the user's query using iterative problem-solving logic.

    This implements the core orchestrator pattern described in main_logic.md:
    - Iterative loop for multi-step problem solving
    - Tool call detection and execution
    - Sub-agent delegation
    - State management across iterations

    Args:
        runner: The agent runner instance
        user_id: User identifier
        session_id: Session identifier
        query: User query
        streaming: If True, returns streaming events instead of final response

    Returns:
        Final response string if streaming=False, otherwise yields StreamingEvent objects
    """
    if streaming:
        # When streaming is requested, this function now acts as a generator
        # But since the return type is still Optional[str] for backwards compatibility,
        # we'll raise an error to indicate the caller should use call_agent_async_streaming
        raise ValueError("Use call_agent_async_streaming() for streaming responses")

    # Initialize session processor and delegate
    session_processor = SessionProcessor(runner, session_id)
    return await session_processor.call_agent_async(user_id, query)


def detect_delegation(response: str) -> tuple[bool, Optional[str]]:
    """Detect if the response indicates delegation to a sub-agent.

    Returns:
        Tuple of (delegation_detected, agent_name)
    """
    response_lower = response.lower()

    # Check for delegation patterns
    delegation_patterns = [
        "transferring to",
        "let me connect you with",
        "i'll transfer you to",
        "delegating to",
        "switching to",
        "connecting you with",
        "let me search",
        "i'll look up",
        "let me find",
        "i'll get",
        "let me check"
    ]

    for pattern in delegation_patterns:
        if pattern in response_lower:
            # Try to extract agent name based on content
            if any(word in response_lower for word in ["tutorial", "article", "knowledge", "explain", "concept"]):
                return True, "knowledge_aggregation"
            elif any(word in response_lower for word in ["code", "source", "analyze", "debug"]):
                return True, "code_analysis"
            elif any(word in response_lower for word in ["setup", "simulation", "troubleshoot", "help", "assist"]):
                return True, "user_assistance"

    return False, None


def get_available_agents(dev_mode: bool = False) -> Dict[str, str]:
    """Get the mapping of available agents from the agent registry."""
    # Create agents dynamically based on dev_mode
    from dflagentic.agents.agent import create_root_agent
    root_agent = create_root_agent(dev_mode=dev_mode)

    agents = {
        "deepflame_agent": root_agent
    }
    return {name: agent.description for name, agent in agents.items()}


def get_agent_objects(dev_mode: bool = False) -> Dict[str, Agent]:
    """Get the mapping of agent objects from the agent registry."""
    # Create agents dynamically based on dev_mode
    from dflagentic.agents.agent import create_root_agent
    root_agent = create_root_agent(dev_mode=dev_mode)

    return {
        "deepflame_agent": root_agent
    }


def get_session_service() -> InMemorySessionService:
    """Get the global session service."""
    return session_service