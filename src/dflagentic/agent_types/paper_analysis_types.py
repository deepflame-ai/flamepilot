"""
Paper Analysis Types Module

Comprehensive type definitions for the paper analysis feature using Pydantic models.
Includes extraction results, template schemas, and validation types.
"""

from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field


# =============================================================================
# EXTRACTION RESULT MODELS
# =============================================================================

class PaperMetadata(BaseModel):
    """Metadata extraction for the paper"""
    title: str = Field(description="Paper title")
    authors: str = Field(description="Author names")
    journal: str = Field(description="Journal or conference name")
    year: str = Field(description="Publication year")
    doi: str = Field(description="DOI identifier if available")
    notes: str = Field(description="Additional metadata notes")
    reference_to_previous_papers: List[str] = Field(
        default_factory=list,
        description="Papers this paper builds upon"
    )


class SimulationCase(BaseModel):
    """Simulation case configuration"""
    burner_configuration: str = Field(description="Burner or combustor configuration")
    fuel_composition: str = Field(description="Fuel mixture and composition")
    operating_conditions: str = Field(description="Temperature, pressure, flow rates")
    notes: str = Field(description="Additional case setup details")
    reference_to_previous_papers: List[str] = Field(
        default_factory=list,
        description="Papers with similar case configurations"
    )


class GeometryMesh(BaseModel):
    """Geometry and mesh configuration"""
    domain_dimensions: str = Field(description="Computational domain size and shape")
    mesh_type_resolution: str = Field(description="Mesh type and resolution details")
    boundary_conditions: str = Field(description="Boundary condition specifications")
    notes: str = Field(description="Mesh generation and quality details")
    reference_to_previous_papers: List[str] = Field(
        default_factory=list,
        description="Papers with similar geometry/mesh approaches"
    )


class TurbulenceModeling(BaseModel):
    """Turbulence modeling approach"""
    rans_les_approach: str = Field(description="RANS vs LES vs other approaches")
    specific_models: str = Field(description="Specific turbulence model names")
    wall_treatment: str = Field(description="Wall boundary layer treatment")
    notes: str = Field(description="Turbulence modeling rationale and validation")
    reference_to_previous_papers: List[str] = Field(
        default_factory=list,
        description="Papers using similar turbulence approaches"
    )


class CombustionModeling(BaseModel):
    """Combustion modeling approach"""
    model_approach: str = Field(description="Overall combustion modeling strategy")
    finite_rate_flamelet_edc: str = Field(description="Specific model types used")
    notes: str = Field(description="Combustion model selection rationale")
    reference_to_previous_papers: List[str] = Field(
        default_factory=list,
        description="Papers using similar combustion models"
    )


class ChemistryModeling(BaseModel):
    """Chemical kinetics modeling"""
    mechanism_details: str = Field(description="Chemical mechanism name and source")
    species_count: str = Field(description="Number of species in mechanism")
    reduction_methods: str = Field(description="Mechanism reduction techniques")
    notes: str = Field(description="Chemistry modeling details and validation")
    reference_to_previous_papers: List[str] = Field(
        default_factory=list,
        description="Papers using similar chemical mechanisms"
    )


class SolverSettings(BaseModel):
    """Solver configuration and numerical settings"""
    time_integration: str = Field(description="Time integration scheme and timestep")
    convergence_criteria: str = Field(description="Convergence criteria and tolerances")
    numerical_schemes: str = Field(description="Spatial discretization schemes")
    notes: str = Field(description="Solver settings rationale and performance")
    reference_to_previous_papers: List[str] = Field(
        default_factory=list,
        description="Papers with similar solver configurations"
    )


class PaperExtractionResult(BaseModel):
    """Complete extraction result"""
    paper_metadata: PaperMetadata
    simulation_case: SimulationCase
    geometry_mesh: GeometryMesh
    turbulence_modeling: TurbulenceModeling
    combustion_modeling: CombustionModeling
    chemistry_modeling: ChemistryModeling
    solver_settings: SolverSettings


# =============================================================================
# TEMPLATE SCHEMA MODELS
# =============================================================================

class TemplateMetadata(BaseModel):
    """Template metadata model"""
    name: str = Field(description="Template name")
    version: str = Field(description="Template version")
    description: str = Field(description="Template description")
    schema_version: str = Field(description="Schema version")
    author: str = Field(description="Template author")
    created: str = Field(description="Creation date")


class ExtractionField(BaseModel):
    """Individual extraction field configuration"""
    type: str = Field(description="Field data type")
    required: bool = Field(default=False, description="Whether field is required")
    description: str = Field(description="Field description")
    prompt: str = Field(description="LLM extraction prompt")
    pattern: Optional[str] = Field(default=None, description="Regex pattern for validation")
    options: Optional[List[str]] = Field(default=None, description="Allowed values for enum types")
    examples: Optional[List[str]] = Field(default=None, description="Example values")


class ValidationRule(BaseModel):
    """Cross-field validation rule"""
    if_field: str = Field(description="Field to check condition on")
    equals: str = Field(description="Expected value")
    then_suggest: str = Field(description="Suggestion message if condition met")


class TemplateValidation(BaseModel):
    """Template validation configuration"""
    required_sections: List[str] = Field(default_factory=list, description="Required sections")
    cross_field_rules: List[ValidationRule] = Field(default_factory=list, description="Cross-field validation rules")


class ExtractionTemplate(BaseModel):
    """Complete extraction template model"""
    template: TemplateMetadata
    extraction_fields: Dict[str, Dict[str, ExtractionField]]
    validation: TemplateValidation = Field(default_factory=TemplateValidation)


# =============================================================================
# UTILITY AND RESPONSE TYPES
# =============================================================================

class ExtractionRequest(BaseModel):
    """Request parameters for paper extraction"""
    markdown_path: str = Field(description="Absolute path to converted markdown file")
    template_path: str = Field(description="Absolute path to YAML or JSON template")
    output_path: str = Field(description="Absolute path to save extracted data")
    output_format: str = Field(default="json", description="Output format (json or yaml)")


class ExtractionResponse(BaseModel):
    """Response from extraction operation"""
    status: str = Field(description="Operation status (success or error)")
    output_path: Optional[str] = Field(default=None, description="Path where results were saved")
    extraction_summary: Optional[str] = Field(default=None, description="Summary of extraction results")
    error_message: Optional[str] = Field(default=None, description="Error message if operation failed")
    field_count: Optional[int] = Field(default=None, description="Number of fields extracted")


class TemplateLoadResponse(BaseModel):
    """Response from template loading operation"""
    status: str = Field(description="Operation status (success or error)")
    template: Optional[ExtractionTemplate] = Field(default=None, description="Loaded template instance")
    format: Optional[str] = Field(default=None, description="Template format (yaml or json)")
    path: Optional[str] = Field(default=None, description="Template file path")
    error_message: Optional[str] = Field(default=None, description="Error message if loading failed")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Template metadata")


class ValidationResult(BaseModel):
    """Result of validation operation"""
    is_valid: bool = Field(description="Whether validation passed")
    errors: List[str] = Field(default_factory=list, description="List of validation errors")
    warnings: List[str] = Field(default_factory=list, description="List of validation warnings")


# =============================================================================
# SERIALIZATION HELPERS
# =============================================================================

def serialize_extraction_result(result: PaperExtractionResult) -> Dict[str, Any]:
    """Convert extraction result to dictionary for JSON/YAML serialization"""
    return result.dict()


def deserialize_extraction_result(data: Dict[str, Any]) -> PaperExtractionResult:
    """Convert dictionary back to extraction result"""
    return PaperExtractionResult(**data)


def validate_template_data(data: Dict[str, Any]) -> ExtractionTemplate:
    """Validate raw template data against schema"""
    return ExtractionTemplate(**data)


def create_empty_extraction_result() -> PaperExtractionResult:
    """Create an empty extraction result with default values"""
    return PaperExtractionResult(
        paper_metadata=PaperMetadata(title="", authors="", journal="", year="", doi="", notes=""),
        simulation_case=SimulationCase(burner_configuration="", fuel_composition="", operating_conditions="", notes=""),
        geometry_mesh=GeometryMesh(domain_dimensions="", mesh_type_resolution="", boundary_conditions="", notes=""),
        turbulence_modeling=TurbulenceModeling(rans_les_approach="", specific_models="", wall_treatment="", notes=""),
        combustion_modeling=CombustionModeling(model_approach="", finite_rate_flamelet_edc="", notes=""),
        chemistry_modeling=ChemistryModeling(mechanism_details="", species_count="", reduction_methods="", notes=""),
        solver_settings=SolverSettings(time_integration="", convergence_criteria="", numerical_schemes="", notes="")
    )