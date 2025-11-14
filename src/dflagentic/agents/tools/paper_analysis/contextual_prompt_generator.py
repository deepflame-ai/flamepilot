#!/usr/bin/env python3
"""
Contextual Prompt Generator for Paper Analysis Skill

Generates field-specific LLM prompts from YAML templates to improve extraction accuracy.
Provides contextual guidance for each extraction field based on template configuration.
"""

from typing import Dict, List, Any, Optional
from .template_loader import ExtractionTemplate, TemplateLoader


class ContextualPromptGenerator:
    """Generates contextual prompts for LLM-based paper extraction"""

    def __init__(self, template: ExtractionTemplate):
        """
        Initialize with a validated extraction template

        Args:
            template: Validated ExtractionTemplate instance
        """
        self.template = template
        self.field_cache = {}  # Cache for generated prompts

    def generate_system_prompt(self) -> str:
        """
        Generate the main system prompt for paper extraction

        Returns:
            Complete system prompt with template-specific guidance
        """
        template_info = self.template.template

        prompt_parts = [
            f"You are an expert CFD engineer analyzing research papers about {template_info.description.lower()}.",
            "",
            "Your task is to extract structured information using the following template:",
            f"Template: {template_info.name} v{template_info.version}",
            "",
            "EXTRACTION GUIDELINES:",
            "- Focus on technical details, not generic descriptions",
            "- Extract actual modeling choices, parameters, and methodologies",
            "- Use evidence from the paper text to support your extractions",
            "- Leave fields empty if information is not available (don't make assumptions)",
            "- Be precise and specific in your responses",
            "",
            "For each field, follow the specific guidance provided in the field prompts.",
            "Use the 'notes' field for additional context and the 'reference_to_previous_papers'",
            "field for DOIs or paper titles cited in that specific technical context.",
            "",
            "REQUIRED SECTIONS (must be completed):"
        ]

        # Add required sections
        for section in self.template.validation.required_sections:
            prompt_parts.append(f"- {section.replace('_', ' ').title()}")

        prompt_parts.extend([
            "",
            "VALIDATION RULES:"
        ])

        # Add cross-field validation rules
        for rule in self.template.validation.cross_field_rules:
            prompt_parts.append(f"- If {rule.if_field.replace('_', ' ').replace('.', ' > ')} = '{rule.equals}', then: {rule.then_suggest}")

        return "\n".join(prompt_parts)

    def generate_field_prompt(self, section_name: str, field_name: str) -> Optional[str]:
        """
        Generate a contextual prompt for a specific field

        Args:
            section_name: Name of the section containing the field
            field_name: Name of the field

        Returns:
            Contextual prompt string or None if field not found
        """
        cache_key = f"{section_name}.{field_name}"
        if cache_key in self.field_cache:
            return self.field_cache[cache_key]

        try:
            field_config = self.template.extraction_fields[section_name][field_name]
        except KeyError:
            return None

        # Build contextual prompt
        prompt_parts = [
            f"Extract the {field_config.description.lower()}:",
            "",
            field_config.prompt,
        ]

        # Add type-specific guidance
        if field_config.type == "enum" and field_config.options:
            prompt_parts.extend([
                "",
                f"Allowed values: {', '.join(field_config.options)}"
            ])

        if field_config.pattern:
            prompt_parts.extend([
                "",
                f"Expected format: {field_config.pattern}"
            ])

        if field_config.examples:
            prompt_parts.extend([
                "",
                "Examples:",
                *[f"- {example}" for example in field_config.examples[:3]]  # Limit examples
            ])

        if field_config.required:
            prompt_parts.append("")
            prompt_parts.append("⚠️  This field is REQUIRED - do not leave empty if information exists in the paper.")

        # Cache and return
        full_prompt = "\n".join(prompt_parts)
        self.field_cache[cache_key] = full_prompt
        return full_prompt

    def generate_section_prompt(self, section_name: str) -> str:
        """
        Generate a prompt for an entire section

        Args:
            section_name: Name of the section

        Returns:
            Section-level prompt with all field prompts
        """
        if section_name not in self.template.extraction_fields:
            return f"Section '{section_name}' not found in template."

        section_fields = self.template.extraction_fields[section_name]

        prompt_parts = [
            f"SECTION: {section_name.replace('_', ' ').upper()}",
            "=" * 50,
            "",
            f"Extract the following {len(section_fields)} fields for this section:",
            ""
        ]

        for field_name, field_config in section_fields.items():
            field_prompt = self.generate_field_prompt(section_name, field_name)
            if field_prompt:
                prompt_parts.extend([
                    f"• {field_name.upper()}:",
                    field_prompt,
                    ""
                ])

        return "\n".join(prompt_parts)

    def generate_extraction_prompt(self, paper_content: str, max_length: int = 12000) -> str:
        """
        Generate the complete extraction prompt for LLM consumption

        Args:
            paper_content: Full paper content to extract from
            max_length: Maximum content length to include

        Returns:
            Complete prompt ready for LLM
        """
        system_prompt = self.generate_system_prompt()

        # Truncate content if too long
        truncated_content = paper_content[:max_length]
        if len(paper_content) > max_length:
            truncated_content += f"\n\n[CONTENT TRUNCATED - {len(paper_content) - max_length} characters removed]"

        user_prompt = f"""Extract structured CFD information from this research paper:

{truncated_content}

Please provide your extraction results in the exact format specified by the template."""

        return f"{system_prompt}\n\n{'='*80}\n\n{user_prompt}"

    def get_field_validation_info(self, section_name: str, field_name: str) -> Dict[str, Any]:
        """
        Get validation information for a specific field

        Args:
            section_name: Section name
            field_name: Field name

        Returns:
            Dict with validation rules and constraints
        """
        try:
            field = self.template.extraction_fields[section_name][field_name]
            return {
                "required": field.required,
                "type": field.type,
                "pattern": field.pattern,
                "options": field.options or [],
                "has_examples": bool(field.examples)
            }
        except KeyError:
            return {}

    def validate_extraction_result(self, extraction_result: Dict[str, Any]) -> List[str]:
        """
        Validate an extraction result against template rules

        Args:
            extraction_result: The extracted data to validate

        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []

        # Check required fields
        loader = TemplateLoader()
        required_fields = loader.get_required_fields(self.template)

        for field_path in required_fields:
            section, field = field_path.split('.')
            if section not in extraction_result:
                errors.append(f"Missing required section: {section}")
                continue

            section_data = extraction_result[section]
            if not isinstance(section_data, dict):
                errors.append(f"Section {section} is not a valid object")
                continue

            if field not in section_data or not section_data[field]:
                errors.append(f"Missing required field: {section}.{field}")

        # Check cross-field validation rules
        for rule in self.template.validation.cross_field_rules:
            section, field = rule.if_field.split('.')
            if section in extraction_result and field in extraction_result[section]:
                actual_value = extraction_result[section][field]
                if actual_value == rule.equals:
                    # This is just a suggestion, not an error
                    pass  # Could log suggestions if needed

        return errors


def create_prompt_generator_from_file(template_path: str) -> Optional[ContextualPromptGenerator]:
    """
    Create a ContextualPromptGenerator from a template file

    Args:
        template_path: Path to YAML or JSON template file

    Returns:
        ContextualPromptGenerator instance or None if loading fails
    """
    loader = TemplateLoader()
    result = loader.load_template(template_path)

    if result["status"] != "success":
        print(f"Failed to load template: {result.get('error_message', 'Unknown error')}")
        return None

    return ContextualPromptGenerator(result["template"])


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Test contextual prompt generation")
    parser.add_argument("template_path", help="Path to template file")
    parser.add_argument("--section", help="Generate prompt for specific section")
    parser.add_argument("--field", help="Generate prompt for specific field (requires --section)")
    parser.add_argument("--system-only", action="store_true", help="Generate only system prompt")

    args = parser.parse_args()

    generator = create_prompt_generator_from_file(args.template_path)
    if not generator:
        exit(1)

    if args.system_only:
        print("=== SYSTEM PROMPT ===")
        print(generator.generate_system_prompt())

    elif args.section and args.field:
        prompt = generator.generate_field_prompt(args.section, args.field)
        if prompt:
            print(f"=== FIELD PROMPT: {args.section}.{args.field} ===")
            print(prompt)
        else:
            print(f"Field {args.section}.{args.field} not found")

    elif args.section:
        print(f"=== SECTION PROMPT: {args.section} ===")
        print(generator.generate_section_prompt(args.section))

    else:
        print("=== TEMPLATE OVERVIEW ===")
        print(f"Template: {generator.template.template.name}")
        print(f"Sections: {list(generator.template.extraction_fields.keys())}")
        print(f"Required sections: {generator.template.validation.required_sections}")

        print("\n=== SYSTEM PROMPT PREVIEW ===")
        system_prompt = generator.generate_system_prompt()
        print(system_prompt[:500] + "..." if len(system_prompt) > 500 else system_prompt)