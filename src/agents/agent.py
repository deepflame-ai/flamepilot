import os
import sys
from pathlib import Path
import yaml
from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm # For multi-model support
from google.adk.tools.agent_tool import AgentTool

from config import load_config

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

# Create root agent
root_agent = Agent(
    model=AGENT_MODEL,
    name="openfoam_agent",
    description="An agent system focused on combustion CFD using OpenFOAM",
    instruction=prompt.ROOT_AGENT_INSTR,
    tools=[todowrite, todoread, read, grep, glob, list, edit, write, bash, openfoam_bash, deepflame_bash, list_openfoam_utils, list_deepflame_utils],
)

# Agent registry for dynamic discovery
AGENT_REGISTRY = {
    "openfoam_agent": root_agent
}