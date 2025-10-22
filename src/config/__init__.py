"""Configuration management package.

This package provides centralized configuration loading, validation, and management
for the DeepFlame Agent system.
"""

__version__ = "1.0.0"

from .loader import load_config

__all__ = ["load_config"]