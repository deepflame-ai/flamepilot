"""Common type definitions and base schemas.

This module contains shared type definitions used across the DeepFlame Agent system.
"""

import pathlib
from typing import Any, Dict, Optional, Union
from pydantic import BaseModel

# Placeholder for common types
class BaseResponse(BaseModel):
    """Base response model for API responses."""
    status: str
    message: Optional[str] = None
    data: Optional[Any] = None


def is_contained(target: pathlib.Path, container: pathlib.Path) -> bool:
    """Check if target path is within container path."""
    try:
        target.relative_to(container)
        return True
    except ValueError:
        return False

__all__ = ["BaseResponse", "is_contained"]