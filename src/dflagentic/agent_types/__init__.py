"""Type definitions and schemas package.

This package contains all type definitions, Pydantic models, and validation schemas
used throughout the DeepFlame Agent system.
"""

from .skill_types import SkillMetadata, SkillContent
from .paper_analysis_types import (
    PaperMetadata,
    SimulationCase,
    GeometryMesh,
    TurbulenceModeling,
    CombustionModeling,
    ChemistryModeling,
    SolverSettings,
    PaperExtractionResult,
    TemplateMetadata,
    ExtractionField,
    ValidationRule,
    TemplateValidation,
    ExtractionTemplate,
    ExtractionRequest,
    ExtractionResponse,
    TemplateLoadResponse,
    ValidationResult,
    serialize_extraction_result,
    deserialize_extraction_result,
    validate_template_data,
    create_empty_extraction_result
)

__version__ = "1.0.0"

__all__ = [
    "SkillMetadata",
    "SkillContent",
    # Paper Analysis Types
    "PaperMetadata",
    "SimulationCase",
    "GeometryMesh",
    "TurbulenceModeling",
    "CombustionModeling",
    "ChemistryModeling",
    "SolverSettings",
    "PaperExtractionResult",
    "TemplateMetadata",
    "ExtractionField",
    "ValidationRule",
    "TemplateValidation",
    "ExtractionTemplate",
    "ExtractionRequest",
    "ExtractionResponse",
    "TemplateLoadResponse",
    "ValidationResult",
    "serialize_extraction_result",
    "deserialize_extraction_result",
    "validate_template_data",
    "create_empty_extraction_result"
]