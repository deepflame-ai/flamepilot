import os
import sys
import logging
from pathlib import Path
import yaml
from typing import Optional
from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm # For multi-model support
from google.adk.tools.agent_tool import AgentTool

from dflagentic.config import load_config

def load_credentials():
    """Load stored credentials from the credentials file."""
    credentials_file = Path.home() / '.df-agent' / 'credentials.yaml'
    if not credentials_file.exists():
        return {}

    try:
        with open(credentials_file, 'r') as f:
            return yaml.safe_load(f) or {}
    except Exception:
        return {}

config = load_config()

# Load credentials for the current provider and set environment variables
credentials = load_credentials()
provider_creds = credentials.get(config['model']['provider'], {})

# Set environment variables for LiteLLM based on provider
if config['model']['provider'] == 'azure':
    if provider_creds.get('api_key'):
        os.environ['AZURE_API_KEY'] = provider_creds['api_key']
    if provider_creds.get('api_base'):
        os.environ['AZURE_API_BASE'] = provider_creds['api_base']
    if provider_creds.get('api_version'):
        os.environ['AZURE_API_VERSION'] = provider_creds['api_version']
elif config['model']['provider'] == 'deepseek':
    if provider_creds.get('api_key'):
        os.environ['DEEPSEEK_API_KEY'] = provider_creds['api_key']

# Create model
model_name = "{}/{}".format(config['model']['provider'], config['model']['name'])
AGENT_MODEL = LiteLlm(model=model_name)

from . import prompt

from .tools.todo_tools import todowrite, todoread
from .tools.read_tool import read
from .tools.grep_tool import grep
from .tools.glob_tool import glob
from .tools.list_tool import list
from .tools.edit_tool import edit
from .tools.write_tool import write
from .tools.bash_tool import bash
from .tools.openfoam_bash_tool import openfoam_bash
from .tools.deepflame_bash_tool import deepflame_bash
from .tools.list_openfoam_utils import list_openfoam_utils
from .tools.list_deepflame_utils import list_deepflame_utils
from .tools.skills_tool import skills_tool
from .tools.paper_analysis_tool import paper_analysis_tool

# Set names for tools
todowrite.__name__ = "todowrite"
todoread.__name__ = "todoread"
read.__name__ = "read"
grep.__name__ = "grep"
glob.__name__ = "glob"
list.__name__ = "list"
edit.__name__ = "edit"
write.__name__ = "write"
bash.__name__ = "bash"
openfoam_bash.__name__ = "openfoam_bash"
deepflame_bash.__name__ = "deepflame_bash"
list_openfoam_utils.__name__ = "list_openfoam_utils"
list_deepflame_utils.__name__ = "list_deepflame_utils"
skills_tool.__name__ = "skills_tool"
paper_analysis_tool.__name__ = "paper_analysis_tool"

def log_llm_request(callback_context, llm_request):
    """Log the complete LLM request before sending to model (dev mode only)."""
    try:
        # Log basic request info
        logging.info("LLM Request intercepted - Type: %s", type(llm_request))

        # Try to access model attribute safely
        model_info = getattr(llm_request, 'model', 'unknown')
        logging.info("LLM Request - Model: %s", model_info)

        # Log full request details at debug level
        if hasattr(llm_request, 'model_dump'):
            logging.debug("Full Request: %s", llm_request.model_dump())
        else:
            logging.debug("Full Request: %s", llm_request)

    except Exception as e:
        logging.warning("Error logging LLM request: %s", e)

    return None


def select_skill_for_query(query: str) -> Optional[str]:
    """Determine which skill to activate based on query content."""
    query_lower = query.lower()

    # Explicit solver triggers
    deepflame_solvers = ['dflowmachfoam', 'dfhighspeedfoam', 'dfsprayfoam', 'df0dfoam', 'deepflame', 'df']
    openfoam_solvers = ['simplefoam', 'pimplefoam', 'icofoam', 'sonicfoam', 'rhopimplefoam',
                       'rhosimplefoam', 'buoyantpimplefoam', 'buoyantsimplefoam',
                       'interfoam', 'multiphaseinterfoam', 'cavitatingfoam',
                       'compressibleinterfoam', 'driftfluxfoam', 'twophaseeulerfoam',
                       'openfoam', 'foam']

    for solver in deepflame_solvers:
        if solver in query_lower:
            return 'deepflame_setup'

    for solver in openfoam_solvers:
        if solver in query_lower:
            return 'openfoam_setup'

    # Physics-based detection
    combustion_keywords = ['combustion', 'flame', 'chemistry', 'fuel', 'ignition', 'species',
                          'burning', 'deflagration', 'detonation', 'premixed', 'diffusion',
                          'autoignition', 'chemical kinetics', 'heat release', 'equivalence ratio',
                          'fuel-air mixture', 'combustion chamber', 'burner', 'gas turbine',
                          'internal combustion', 'spray combustion', 'droplet combustion', 'vaporization']

    # Check for explicit "reacting" but not "non-reacting"
    if 'reacting' in query_lower and 'non-reacting' not in query_lower:
        return 'deepflame_setup'

    general_cfd_keywords = ['incompressible', 'heat transfer', 'natural convection',
                           'forced convection', 'buoyancy', 'thermal', 'temperature', 'conduction',
                           'radiation', 'multiphase', 'two-phase', 'free surface', 'interface',
                           'cavitation', 'boiling', 'condensation', 'particle', 'lagrangian',
                           'eulerian', 'volume of fluid', 'vof', 'level set', 'phase change',
                           'turbulence', 'rans', 'les', 'dns', 'boundary layer', 'separation',
                           'wake', 'shear flow', 'mixing', 'advection', 'convection',
                           'pressure gradient', 'velocity field', 'streamlines', 'pathlines',
                           'streaklines', 'vorticity', 'circulation', 'potential flow',
                           'viscous flow', 'inviscid flow', 'laminar', 'transitional',
                           'pipe flow', 'channel flow', 'external flow', 'aerodynamics',
                           'hydrodynamics', 'cfd', 'simulation', 'flow']

    # Check for non-reacting flows explicitly
    if 'non-reacting' in query_lower or 'non reacting' in query_lower:
        return 'openfoam_setup'

    combustion_score = sum(1 for kw in combustion_keywords if kw in query_lower)
    general_cfd_score = sum(1 for kw in general_cfd_keywords if kw in query_lower)

    # Prioritize combustion for clear combustion queries
    if combustion_score > 0:
        return 'deepflame_setup'
    elif general_cfd_score > 0:
        return 'openfoam_setup'

    return None


def create_root_agent(dev_mode=False):
    """Create the root agent with optional dev-mode features."""

    # Discover available skills on agent startup
    from .tools.skill_registry import discover_skills
    discover_skills()

    # Define callbacks - only add logging callback in dev mode
    callbacks = []
    if dev_mode:
        # callbacks.append(log_llm_request)
        pass

    # Get working directory context for prompt injection
    working_dir = os.environ.get('AGENT_WORKING_DIR', os.getcwd())
    working_dir_context = f"""
# Working Directory Context
You are working in directory: {working_dir}
- Use this as your base directory for all file operations
- You can use relative paths from this directory
- For absolute paths, resolve them relative to: {working_dir}
"""

    # Inject working directory context into the prompt
    full_instruction = working_dir_context + prompt.ROOT_AGENT_INSTR

    # Create agent with conditional callbacks
    agent = Agent(
        model=AGENT_MODEL,
        name="deepflame_agent",
        description="An agent system focused on combustion CFD using OpenFOAM",
        instruction=full_instruction,
        tools=[todowrite, todoread, read, grep, glob, list, edit, write, bash, openfoam_bash, deepflame_bash, list_openfoam_utils, list_deepflame_utils, skills_tool, paper_analysis_tool],
        before_model_callback=callbacks,
    )

    return agent

    return agent


# Create default agent (non-dev mode) for backward compatibility
root_agent = create_root_agent(dev_mode=False)

# Agent registry for dynamic discovery
AGENT_REGISTRY = {
    "deepflame_agent": root_agent
}