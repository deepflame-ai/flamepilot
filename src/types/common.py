"""Common type definitions and base schemas.

This module contains shared type definitions used across the DeepFlame Agent system.
"""

from typing import Any, Dict, Optional, Union
from pydantic import BaseModel

# Placeholder for common types
class BaseResponse(BaseModel):
    """Base response model for API responses."""
    status: str
    message: Optional[str] = None
    data: Optional[Any] = None

__all__ = ["BaseResponse"]