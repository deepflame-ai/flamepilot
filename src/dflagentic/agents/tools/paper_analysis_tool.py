#!/usr/bin/env python3
"""
Paper Analysis Tool for DeepFlame Agent System

Provides paper analysis capabilities through the agent tool interface.
Supports extraction, validation, and template management operations.
"""

import os
from typing import Dict, Any, Optional

from dflagentic.config import get_project_root
from dflagentic.core.paper_analysis.extractor import PaperExtractor, create_extractor_from_env
from dflagentic.agents.tools.paper_analysis.template_loader import TemplateLoader
from dflagentic.agents.tools.paper_analysis.contextual_prompt_generator import ContextualPromptGenerator, create_prompt_generator_from_file
from dflagentic.agent_types.paper_analysis_types import (
    ExtractionRequest,
    ExtractionResponse,
    TemplateLoadResponse,
    ValidationResult
)


def paper_analysis_tool(**kwargs) -> Dict[str, Any]:
    """
    Main paper analysis tool function with action-based interface

    Args:
        **kwargs: Parameters including:
            - action: Action to perform ("extract", "validate", "list_templates")
            - Other action-specific parameters

    Returns:
        Dict with status and results/error information

    Actions:
        - extract: Extract data from paper using template
          Required: markdown_path, template_path, output_path
          Optional: output_format (default: "json")
        - validate: Validate extraction results or template
          Required: path (to results or template file)
          Optional: validation_type ("results" or "template", default: "results")
        - list_templates: List available templates
          Optional: template_dir (default: search in skills/paper_analysis/templates/)
    """
    action = kwargs.pop('action', None)
    if not action:
        return {
            "status": "error",
            "error_message": "Missing required 'action' parameter. Supported actions: extract, validate, list_templates"
        }

    try:
        if action == "extract":
            return _extract_paper_data(**kwargs)
        elif action == "validate":
            return _validate_data(**kwargs)
        elif action == "list_templates":
            return _list_templates(**kwargs)
        else:
            return {
                "status": "error",
                "error_message": f"Unknown action: {action}. Supported actions: extract, validate, list_templates"
            }
    except Exception as e:
        return {
            "status": "error",
            "error_message": f"Tool execution failed: {str(e)}"
        }


def _extract_paper_data(markdown_path: str, template_path: str, output_path: str,
                       output_format: str = "json") -> Dict[str, Any]:
    """
    Extract structured data from a research paper

    Args:
        markdown_path: Absolute path to converted markdown file
        template_path: Absolute path to YAML or JSON template
        output_path: Absolute path to save extracted data
        output_format: Output format ("json" or "yaml")

    Returns:
        Dict with extraction results
    """
    # Validate required parameters
    if not all([markdown_path, template_path, output_path]):
        return {
            "status": "error",
            "error_message": "Missing required parameters: markdown_path, template_path, output_path"
        }

    # Validate absolute paths
    for path_param in [markdown_path, template_path, output_path]:
        if not os.path.isabs(path_param):
            return {
                "status": "error",
                "error_message": f"Path must be absolute: {path_param}"
            }

    # Validate output format
    if output_format not in ["json", "yaml"]:
        return {
            "status": "error",
            "error_message": "output_format must be 'json' or 'yaml'"
        }

    try:
        # Load template and create prompt generator
        prompt_generator = create_prompt_generator_from_file(template_path)
        if not prompt_generator:
            return {
                "status": "error",
                "error_message": "Failed to load template or create prompt generator"
            }

        # Generate system prompt
        system_prompt = prompt_generator.generate_system_prompt()

        # Create extraction request
        request = ExtractionRequest(
            markdown_path=markdown_path,
            template_path=template_path,
            output_path=output_path,
            output_format=output_format
        )

        # Create extractor and perform extraction
        extractor = create_extractor_from_env()
        response = extractor.extract_and_save(request, system_prompt)

        # Convert response to dict
        return {
            "status": response.status,
            "output_path": response.output_path,
            "extraction_summary": response.extraction_summary,
            "field_count": response.field_count,
            "error_message": response.error_message
        }

    except Exception as e:
        return {
            "status": "error",
            "error_message": f"Extraction failed: {str(e)}"
        }


def _validate_data(path: str, validation_type: str = "results") -> Dict[str, Any]:
    """
    Validate extraction results or template

    Args:
        path: Absolute path to file to validate
        validation_type: Type of validation ("results" or "template")

    Returns:
        Dict with validation results
    """
    if not path:
        return {
            "status": "error",
            "error_message": "Missing required parameter: path"
        }

    if not os.path.isabs(path):
        return {
            "status": "error",
            "error_message": f"Path must be absolute: {path}"
        }

    if not os.path.exists(path):
        return {
            "status": "error",
            "error_message": f"File not found: {path}"
        }

    try:
        if validation_type == "results":
            return _validate_extraction_results(path)
        elif validation_type == "template":
            return _validate_template(path)
        else:
            return {
                "status": "error",
                "error_message": f"Unknown validation type: {validation_type}. Supported: results, template"
            }
    except Exception as e:
        return {
            "status": "error",
            "error_message": f"Validation failed: {str(e)}"
        }


def _validate_extraction_results(results_path: str) -> Dict[str, Any]:
    """Validate extraction results file"""
    # Load results
    import json
    try:
        with open(results_path, 'r', encoding='utf-8') as f:
            if results_path.endswith('.json'):
                data = json.load(f)
            else:
                import yaml
                data = yaml.safe_load(f)
    except Exception as e:
        return {
            "status": "error",
            "error_message": f"Failed to load results file: {str(e)}"
        }

    # Basic validation - check required sections exist
    required_sections = [
        "paper_metadata", "simulation_case", "geometry_mesh",
        "turbulence_modeling", "combustion_modeling",
        "chemistry_modeling", "solver_settings"
    ]

    missing_sections = []
    for section in required_sections:
        if section not in data:
            missing_sections.append(section)

    if missing_sections:
        return {
            "status": "error",
            "error_message": f"Missing required sections: {', '.join(missing_sections)}",
            "is_valid": False,
            "errors": [f"Missing section: {s}" for s in missing_sections]
        }

    # Count populated fields
    populated_fields = 0
    total_fields = 0
    for section, section_data in data.items():
        if isinstance(section_data, dict):
            for field, value in section_data.items():
                total_fields += 1
                if value and str(value).strip():
                    populated_fields += 1

    return {
        "status": "success",
        "is_valid": True,
        "populated_fields": populated_fields,
        "total_fields": total_fields,
        "completion_rate": f"{populated_fields}/{total_fields} fields populated",
        "errors": [],
        "warnings": []
    }


def _validate_template(template_path: str) -> Dict[str, Any]:
    """Validate template file"""
    loader = TemplateLoader()
    result = loader.load_template(template_path)

    if result["status"] != "success":
        return {
            "status": "error",
            "error_message": result.get("error_message", "Template validation failed"),
            "is_valid": False
        }

    # Additional validation logic could be added here
    template = result["template"]
    field_count = len(template.extraction_fields)

    return {
        "status": "success",
        "is_valid": True,
        "template_name": template.template.name,
        "field_count": field_count,
        "required_sections": template.validation.required_sections,
        "errors": [],
        "warnings": []
    }


def _list_templates(template_dir: Optional[str] = None) -> Dict[str, Any]:
    """
    List available templates

    Args:
        template_dir: Directory to search for templates (optional)

    Returns:
        Dict with template information
    """
    if not template_dir:
        # Default to skills directory
        template_dir = os.path.join(get_project_root(), "skills", "paper_analysis", "templates")

    if not os.path.exists(template_dir):
        return {
            "status": "error",
            "error_message": f"Template directory not found: {template_dir}"
        }

    try:
        import glob
        template_files = []
        for pattern in ["*.yaml", "*.yml", "*.json"]:
            template_files.extend(glob.glob(os.path.join(template_dir, pattern)))

        templates_info = []
        loader = TemplateLoader()

        for template_file in template_files:
            try:
                result = loader.load_template(template_file)
                if result["status"] == "success":
                    metadata = result["metadata"]
                    templates_info.append({
                        "name": metadata["name"],
                        "path": template_file,
                        "format": result["format"],
                        "field_count": metadata["field_count"],
                        "required_sections": metadata["required_sections"]
                    })
            except Exception:
                # Skip invalid templates
                continue

        return {
            "status": "success",
            "template_count": len(templates_info),
            "templates": templates_info,
            "template_dir": template_dir
        }

    except Exception as e:
        return {
            "status": "error",
            "error_message": f"Failed to list templates: {str(e)}"
        }


# Legacy compatibility functions
def extract_paper_data(markdown_path: str, template_path: str, output_path: str,
                      output_format: str = "json") -> Dict[str, Any]:
    """Legacy function for backward compatibility"""
    return _extract_paper_data(markdown_path, template_path, output_path, output_format)


def load_doi_from_json(json_path: str) -> str:
    """Extract DOI from extraction results JSON (legacy)"""
    import json
    with open(json_path, 'r') as f:
        data = json.load(f)

    doi = data.get('paper_metadata', {}).get('doi', '').strip()
    doi = doi.replace(').', '').replace(')', '').strip()

    if not doi:
        raise ValueError(f"No DOI found in {json_path}")

    return doi