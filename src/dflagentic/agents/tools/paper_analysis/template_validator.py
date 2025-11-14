#!/usr/bin/env python3
"""
Template Validator for Paper Analysis Skill

Validates extraction templates and extracted data against schema rules and cross-field constraints.
"""

from typing import Dict, List, Any, Optional, Tuple
import re
from template_loader import ExtractionTemplate, TemplateLoader


class TemplateValidator:
    """Validates templates and extraction results against schema rules"""

    def __init__(self, template: ExtractionTemplate):
        """
        Initialize with a validated extraction template

        Args:
            template: Validated ExtractionTemplate instance
        """
        self.template = template

    def validate_template_schema(self) -> List[str]:
        """
        Validate the template itself against schema requirements

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []

        # Check template metadata
        if not self.template.template.name.strip():
            errors.append("Template name cannot be empty")

        if not self.template.template.version.strip():
            errors.append("Template version cannot be empty")

        # Check extraction fields
        if not self.template.extraction_fields:
            errors.append("Template must have at least one extraction field section")
            return errors

        # Validate each field
        for section_name, section_fields in self.template.extraction_fields.items():
            section_errors = self._validate_section(section_name, section_fields)
            errors.extend(section_errors)

        # Check required sections exist
        existing_sections = set(self.template.extraction_fields.keys())
        required_sections = set(self.template.validation.required_sections)

        missing_sections = required_sections - existing_sections
        if missing_sections:
            errors.append(f"Required sections missing from template: {missing_sections}")

        # Validate cross-field rules
        rule_errors = self._validate_cross_field_rules()
        errors.extend(rule_errors)

        return errors

    def _validate_section(self, section_name: str, section_fields: Dict[str, Any]) -> List[str]:
        """Validate a single section of fields"""
        errors = []

        if not section_fields:
            errors.append(f"Section '{section_name}' has no fields defined")
            return errors

        for field_name, field_config in section_fields.items():
            field_errors = self._validate_field(section_name, field_name, field_config)
            errors.extend(field_errors)

        return errors

    def _validate_field(self, section_name: str, field_name: str, field_config: Any) -> List[str]:
        """Validate a single field configuration"""
        errors = []

        # Check required attributes
        if not hasattr(field_config, 'type') or not field_config.type:
            errors.append(f"Field {section_name}.{field_name} missing 'type' attribute")

        if not hasattr(field_config, 'description') or not field_config.description:
            errors.append(f"Field {section_name}.{field_name} missing 'description' attribute")

        # Validate enum fields have options
        if field_config.type == "enum":
            if not field_config.options or len(field_config.options) == 0:
                errors.append(f"Enum field {section_name}.{field_name} must have 'options' defined")

        # Validate pattern if provided
        if field_config.pattern:
            try:
                re.compile(field_config.pattern)
            except re.error as e:
                errors.append(f"Invalid regex pattern in {section_name}.{field_name}: {e}")

        return errors

    def _validate_cross_field_rules(self) -> List[str]:
        """Validate cross-field validation rules"""
        errors = []

        for rule in self.template.validation.cross_field_rules:
            # Check that the field referenced in the rule exists
            if not self._field_exists(rule.if_field):
                errors.append(f"Cross-field rule references non-existent field: {rule.if_field}")

            # Check that the rule has required attributes
            if not rule.then_suggest.strip():
                errors.append(f"Cross-field rule for {rule.if_field} has empty suggestion")

        return errors

    def _field_exists(self, field_path: str) -> bool:
        """Check if a field path exists in the template"""
        parts = field_path.split('.')
        if len(parts) != 2:
            return False

        section_name, field_name = parts
        if section_name not in self.template.extraction_fields:
            return False

        return field_name in self.template.extraction_fields[section_name]

    def validate_extraction_result(self, extraction_result: Dict[str, Any]) -> Tuple[List[str], List[str]]:
        """
        Validate an extraction result against template rules

        Args:
            extraction_result: The extracted data to validate

        Returns:
            Tuple of (errors, warnings) - errors are critical, warnings are suggestions
        """
        errors = []
        warnings = []

        # Check required fields
        required_fields = self._get_required_fields()
        for field_path in required_fields:
            if not self._check_field_present(extraction_result, field_path):
                errors.append(f"Missing required field: {field_path}")

        # Check field types and constraints
        type_errors, type_warnings = self._validate_field_types(extraction_result)
        errors.extend(type_errors)
        warnings.extend(type_warnings)

        # Apply cross-field validation rules
        rule_warnings = self._apply_cross_field_rules(extraction_result)
        warnings.extend(rule_warnings)

        return errors, warnings

    def _get_required_fields(self) -> List[str]:
        """Get list of all required field paths"""
        required = []
        for section_name, section_fields in self.template.extraction_fields.items():
            for field_name, field_config in section_fields.items():
                if field_config.required:
                    required.append(f"{section_name}.{field_name}")
        return required

    def _check_field_present(self, data: Dict[str, Any], field_path: str) -> bool:
        """Check if a field path exists and has a non-empty value"""
        parts = field_path.split('.')
        if len(parts) != 2:
            return False

        section_name, field_name = parts

        if section_name not in data:
            return False

        section_data = data[section_name]
        if not isinstance(section_data, dict):
            return False

        if field_name not in section_data:
            return False

        # Check if value is non-empty
        value = section_data[field_name]
        if value is None or value == "":
            return False

        # For lists, check if non-empty
        if isinstance(value, list) and len(value) == 0:
            return False

        return True

    def _validate_field_types(self, extraction_result: Dict[str, Any]) -> Tuple[List[str], List[str]]:
        """Validate field types and constraints"""
        errors = []
        warnings = []

        for section_name, section_data in extraction_result.items():
            if section_name not in self.template.extraction_fields:
                continue

            section_template = self.template.extraction_fields[section_name]

            for field_name, field_value in section_data.items():
                if field_name not in section_template:
                    continue

                field_config = section_template[field_name]
                field_errors, field_warnings = self._validate_single_field(
                    section_name, field_name, field_value, field_config
                )
                errors.extend(field_errors)
                warnings.extend(field_warnings)

        return errors, warnings

    def _validate_single_field(self, section_name: str, field_name: str, value: Any, config: Any) -> Tuple[List[str], List[str]]:
        """Validate a single field value"""
        errors = []
        warnings = []

        field_path = f"{section_name}.{field_name}"

        # Type validation
        if config.type == "string":
            if not isinstance(value, str):
                errors.append(f"Field {field_path} should be string, got {type(value).__name__}")

        elif config.type == "array":
            if not isinstance(value, list):
                errors.append(f"Field {field_path} should be array, got {type(value).__name__}")

        elif config.type == "enum":
            if config.options and value not in config.options:
                errors.append(f"Field {field_path} value '{value}' not in allowed options: {config.options}")

        # Pattern validation
        if config.pattern and isinstance(value, str):
            if not re.match(config.pattern, value):
                errors.append(f"Field {field_path} value '{value}' does not match required pattern")

        # Length warnings for very long fields
        if isinstance(value, str) and len(value) > 1000:
            warnings.append(f"Field {field_path} is very long ({len(value)} chars) - consider if all content is relevant")

        return errors, warnings

    def _apply_cross_field_rules(self, extraction_result: Dict[str, Any]) -> List[str]:
        """Apply cross-field validation rules and return suggestions"""
        warnings = []

        for rule in self.template.validation.cross_field_rules:
            if self._check_field_present(extraction_result, rule.if_field):
                # Get the actual value
                section, field = rule.if_field.split('.')
                actual_value = extraction_result[section][field]

                # Check if rule condition is met
                if actual_value == rule.equals:
                    warnings.append(f"Suggestion for {rule.if_field}='{actual_value}': {rule.then_suggest}")

        return warnings

    def get_validation_summary(self, extraction_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get a comprehensive validation summary

        Args:
            extraction_result: The extracted data to validate

        Returns:
            Dict with validation results and statistics
        """
        errors, warnings = self.validate_extraction_result(extraction_result)

        # Calculate completion statistics
        total_fields = 0
        completed_fields = 0

        for section_name, section_fields in self.template.extraction_fields.items():
            for field_name, field_config in section_fields.items():
                total_fields += 1
                if self._check_field_present(extraction_result, f"{section_name}.{field_name}"):
                    completed_fields += 1

        completion_rate = (completed_fields / total_fields * 100) if total_fields > 0 else 0

        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "completion": {
                "total_fields": total_fields,
                "completed_fields": completed_fields,
                "completion_rate": round(completion_rate, 1)
            },
            "required_sections": self.template.validation.required_sections,
            "cross_field_rules_applied": len(self.template.validation.cross_field_rules)
        }


def validate_template_file(template_path: str) -> Dict[str, Any]:
    """
    Validate a template file and return results

    Args:
        template_path: Path to template file

    Returns:
        Dict with validation results
    """
    loader = TemplateLoader()
    load_result = loader.load_template(template_path)

    if load_result["status"] != "success":
        return {
            "valid": False,
            "errors": [f"Failed to load template: {load_result['error_message']}"],
            "warnings": [],
            "template_info": None
        }

    template = load_result["template"]
    validator = TemplateValidator(template)
    errors = validator.validate_template_schema()

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": [],
        "template_info": {
            "name": template.template.name,
            "version": template.template.version,
            "sections": list(template.extraction_fields.keys()),
            "required_sections": template.validation.required_sections
        }
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Validate extraction templates")
    parser.add_argument("template_path", help="Path to template file to validate")
    parser.add_argument("--extraction-result", help="Path to JSON extraction result to validate against template")

    args = parser.parse_args()

    # Validate template
    template_validation = validate_template_file(args.template_path)

    print("=== TEMPLATE VALIDATION ===")
    print(f"Valid: {template_validation['valid']}")
    print(f"Errors: {len(template_validation['errors'])}")

    if template_validation['errors']:
        print("\nErrors:")
        for error in template_validation['errors']:
            print(f"  ❌ {error}")

    if template_validation['template_info']:
        info = template_validation['template_info']
        print(f"\nTemplate: {info['name']} v{info['version']}")
        print(f"Sections: {', '.join(info['sections'])}")
        print(f"Required sections: {', '.join(info['required_sections'])}")

    # Validate extraction result if provided
    if args.extraction_result:
        import json

        try:
            with open(args.extraction_result, 'r') as f:
                extraction_data = json.load(f)

            loader = TemplateLoader()
            load_result = loader.load_template(args.template_path)

            if load_result["status"] == "success":
                template = load_result["template"]
                validator = TemplateValidator(template)
                summary = validator.get_validation_summary(extraction_data)

                print("\n=== EXTRACTION VALIDATION ===")
                print(f"Valid: {summary['valid']}")
                print(f"Completion: {summary['completion']['completed_fields']}/{summary['completion']['total_fields']} ({summary['completion']['completion_rate']}%)")

                if summary['errors']:
                    print(f"\nErrors ({len(summary['errors'])}):")
                    for error in summary['errors']:
                        print(f"  ❌ {error}")

                if summary['warnings']:
                    print(f"\nWarnings ({len(summary['warnings'])}):")
                    for warning in summary['warnings']:
                        print(f"  ⚠️  {warning}")

        except Exception as e:
            print(f"❌ Failed to validate extraction result: {e}")