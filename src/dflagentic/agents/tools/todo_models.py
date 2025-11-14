from pydantic import BaseModel
from typing import Literal

class TodoInfo(BaseModel):
    content: str
    status: Literal["pending", "in_progress", "completed", "cancelled"]
    priority: Literal["high", "medium", "low"]
    id: str