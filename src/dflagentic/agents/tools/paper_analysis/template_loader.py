#!/usr/bin/env python3
"""
Template Loader for Paper Analysis Skill

Handles loading and validation of YAML and JSON templates for paper extraction.
Provides backward compatibility with existing JSON templates.
"""

import json
import os
from typing import Dict, List, Any, Optional, Union
from pathlib import Path

try:
    import yaml
    from pydantic import ValidationError
except ImportError as e:
    print(f"Missing required dependencies: {e}")
    print("Please install: pip install pyyaml pydantic")
    exit(1)

# Import types from centralized module
from dflagentic.agent_types.paper_analysis_types import (
    TemplateMetadata,
    ExtractionField,
    ValidationRule,
    TemplateValidation,
    ExtractionTemplate
)


class TemplateLoader:
    """Loads and validates extraction templates from YAML or JSON files"""

    def __init__(self):
        self.supported_formats = ['.yaml', '.yml', '.json']

    def load_template(self, template_path: str) -> Dict[str, Any]:
        """
        Load template from file path with automatic format detection

        Args:
            template_path: Absolute path to template file

        Returns:
            Dict containing template data and metadata

        Raises:
            ValueError: If template format is unsupported or validation fails
        """
        if not os.path.isabs(template_path):
            raise ValueError("template_path must be absolute")

        if not os.path.exists(template_path):
            raise FileNotFoundError(f"Template file not found: {template_path}")

        file_extension = Path(template_path).suffix.lower()
        if file_extension not in self.supported_formats:
            raise ValueError(f"Unsupported template format: {file_extension}. Supported: {self.supported_formats}")

        try:
            # Load raw data based on format
            if file_extension in ['.yaml', '.yml']:
                raw_data = self._load_yaml(template_path)
                template_format = 'yaml'
            else:  # .json
                raw_data = self._load_json(template_path)
                template_format = 'json'

            # Validate template structure
            validated_template = self._validate_template(raw_data)

            return {
                "status": "success",
                "template": validated_template,
                "format": template_format,
                "path": template_path,
                "metadata": {
                    "name": validated_template.template.name,
                    "version": validated_template.template.version,
                    "field_count": len(validated_template.extraction_fields),
                    "required_sections": validated_template.validation.required_sections
                }
            }

        except Exception as e:
            return {
                "status": "error",
                "error_message": f"Failed to load template: {str(e)}",
                "path": template_path
            }

    def _load_yaml(self, path: str) -> Dict[str, Any]:
        """Load YAML file with error handling"""
        with open(path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)

    def _load_json(self, path: str) -> Dict[str, Any]:
        """Load JSON file with error handling"""
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _validate_template(self, raw_data: Dict[str, Any]) -> ExtractionTemplate:
        """
        Validate template structure using Pydantic models

        Args:
            raw_data: Raw template data from file

        Returns:
            Validated ExtractionTemplate instance

        Raises:
            ValidationError: If template structure is invalid
        """
        try:
            # Convert raw extraction fields to proper structure
            processed_data = self._process_extraction_fields(raw_data)

            # Validate with Pydantic
            template = ExtractionTemplate(**processed_data)

            # Additional custom validation
            self._validate_template_logic(template)

            return template

        except ValidationError as e:
            raise ValueError(f"Template validation failed: {e}")

    def _process_extraction_fields(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process raw extraction fields into proper structure for Pydantic validation

        Args:
            raw_data: Raw template data

        Returns:
            Processed data ready for Pydantic validation
        """
        processed = raw_data.copy()

        # Process extraction_fields section
        if 'extraction_fields' in processed:
            for section_name, section_fields in processed['extraction_fields'].items():
                if isinstance(section_fields, dict):
                    for field_name, field_config in section_fields.items():
                        if isinstance(field_config, dict):
                            # Convert string types to proper format
                            if 'type' in field_config and field_config['type'] == 'array':
                                # Handle array types (convert to list)
                                if 'default_factory' not in field_config:
                                    field_config['default_factory'] = 'list'

        return processed

    def _validate_template_logic(self, template: ExtractionTemplate) -> None:
        """
        Perform custom validation logic beyond Pydantic

        Args:
            template: Validated template instance

        Raises:
            ValueError: If custom validation fails
        """
        # Check that required sections exist
        existing_sections = set(template.extraction_fields.keys())
        required_sections = set(template.validation.required_sections)

        missing_sections = required_sections - existing_sections
        if missing_sections:
            raise ValueError(f"Required sections missing from template: {missing_sections}")

        # Validate cross-field rules reference existing fields
        for rule in template.validation.cross_field_rules:
            if not self._field_exists(template, rule.if_field):
                raise ValueError(f"Cross-field rule references non-existent field: {rule.if_field}")

    def _field_exists(self, template: ExtractionTemplate, field_path: str) -> bool:
        """
        Check if a field path exists in the template

        Args:
            template: Template to check
            field_path: Dot-separated field path (e.g., "turbulence_modeling.rans_les_approach")

        Returns:
            True if field exists, False otherwise
        """
        parts = field_path.split('.')
        if len(parts) != 2:
            return False

        section_name, field_name = parts
        if section_name not in template.extraction_fields:
            return False

        return field_name in template.extraction_fields[section_name]

    def get_field_prompt(self, template: ExtractionTemplate, section_name: str, field_name: str) -> Optional[str]:
        """
        Get the extraction prompt for a specific field

        Args:
            template: Template instance
            section_name: Section name
            field_name: Field name

        Returns:
            Field prompt string or None if not found
        """
        try:
            field = template.extraction_fields[section_name][field_name]
            return field.prompt
        except KeyError:
            return None

    def get_required_fields(self, template: ExtractionTemplate) -> List[str]:
        """
        Get list of all required field paths

        Args:
            template: Template instance

        Returns:
            List of required field paths (section.field format)
        """
        required = []
        for section_name, section_fields in template.extraction_fields.items():
            for field_name, field_config in section_fields.items():
                if field_config.required:
                    required.append(f"{section_name}.{field_name}")
        return required




if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Test template loading functionality")
    parser.add_argument("template_path", help="Path to template file to load")
    parser.add_argument("--validate-only", action="store_true", help="Only validate, don't print full template")

    args = parser.parse_args()

    loader = TemplateLoader()
    result = loader.load_template(args.template_path)

    if result["status"] == "success":
        print("✅ Template loaded successfully!")
        print(f"📄 Format: {result['format']}")
        print(f"🏷️  Name: {result['metadata']['name']}")
        print(f"📊 Fields: {result['metadata']['field_count']}")
        print(f"🔒 Required sections: {result['metadata']['required_sections']}")

        if not args.validate_only:
            print(f"\n📋 Template structure:")
            template = result['template']
            for section_name in template.extraction_fields:
                print(f"  • {section_name}")
                for field_name in template.extraction_fields[section_name]:
                    field = template.extraction_fields[section_name][field_name]
                    required = " (required)" if field.required else ""
                    print(f"    - {field_name}{required}: {field.description}")
    else:
        print(f"❌ Template loading failed: {result['error_message']}")
        exit(1)