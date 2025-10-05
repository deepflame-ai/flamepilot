from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm # For multi-model support
from google.adk.tools.agent_tool import AgentTool

from config import load_config

config = load_config()
AGENT_MODEL = LiteLlm(model=f"{config['model']['provider']}/{config['model']['name']}")

from . import prompt
from .tools.todo_tools import todowrite, todoread
from .tools.read_tool import read
from .tools.grep_tool import grep
from .tools.glob_tool import glob
from .tools.list_tool import list
from .tools.edit_tool import edit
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
    tools=[todowrite, todoread, read, grep, glob, list, edit, openfoam_bash, deepflame_bash, list_openfoam_utils, list_deepflame_utils],
)