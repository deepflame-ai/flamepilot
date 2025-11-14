"""
Paper Analysis Core Extractor Module

Core extraction functionality for paper analysis using Instructor and LLM-based template filling.
Separated from tool interface for better modularity and testing.
"""

import json
import os
from typing import Dict, List, Any, Optional
from pathlib import Path

try:
    import instructor
    from openai import OpenAI, AzureOpenAI
    from pydantic import ValidationError
    import yaml
except ImportError as e:
    print(f"Missing required dependencies: {e}")
    print("Please install: pip install instructor openai pydantic pyyaml")
    exit(1)

from dflagentic.agent_types.paper_analysis_types import (
    PaperExtractionResult,
    ExtractionRequest,
    ExtractionResponse,
    serialize_extraction_result
)


class PaperExtractor:
    """Core paper extraction functionality using Instructor and LLM"""

    def __init__(self, api_key: Optional[str] = None, azure_base: Optional[str] = None,
                 azure_version: Optional[str] = None, model: str = "gpt-4o-mini"):
        """
        Initialize the paper extractor

        Args:
            api_key: OpenAI API key (will use env vars if not provided)
            azure_base: Azure OpenAI base URL
            azure_version: Azure API version
            model: Model to use for extraction
        """
        self.api_key = api_key or os.environ.get('OPENAI_API_KEY') or os.environ.get('AZURE_API_KEY')
        self.azure_base = azure_base or os.environ.get('AZURE_API_BASE')
        self.azure_version = azure_version or os.environ.get('AZURE_API_VERSION', '2024-12-01-preview')
        self.model = model
        self._client = None

    def _get_client(self):
        """Get or create the OpenAI client"""
        if self._client is not None:
            return self._client

        if not self.api_key:
            raise ValueError("API key not provided and not found in environment variables")

        if self.azure_base:
            # Use Azure OpenAI
            self._client = AzureOpenAI(
                api_key=self.api_key,
                azure_endpoint=self.azure_base,
                api_version=self.azure_version,
            )
        else:
            # Use standard OpenAI
            self._client = OpenAI(api_key=self.api_key)

        return self._client

    def extract_from_markdown(self, markdown_path: str, system_prompt: str,
                            max_content_length: int = 12000) -> PaperExtractionResult:
        """
        Extract structured data from markdown using LLM

        Args:
            markdown_path: Absolute path to markdown file
            system_prompt: System prompt with extraction instructions
            max_content_length: Maximum content length to process

        Returns:
            PaperExtractionResult with extracted data

        Raises:
            ValueError: If paths are invalid or API key missing
            FileNotFoundError: If markdown file doesn't exist
        """
        # Validate inputs
        if not os.path.isabs(markdown_path):
            raise ValueError("markdown_path must be absolute")
        if not os.path.exists(markdown_path):
            raise FileNotFoundError(f"Markdown file not found: {markdown_path}")

        # Load markdown content
        with open(markdown_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Truncate if too long
        if len(content) > max_content_length:
            content = content[:max_content_length]
            print(f"Warning: Content truncated to {max_content_length} characters")

        # Initialize Instructor client
        client = instructor.from_openai(self._get_client())

        # Extract structured data
        try:
            result = client.chat.completions.create(
                model=self.model,
                response_model=PaperExtractionResult,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Extract structured CFD information from this research paper:\n\n{content}"}
                ],
                max_retries=3
            )
            return result
        except Exception as e:
            raise RuntimeError(f"Extraction failed: {str(e)}")

    def save_extraction_result(self, result: PaperExtractionResult, output_path: str,
                             output_format: str = "json") -> str:
        """
        Save extraction result to file

        Args:
            result: Extraction result to save
            output_path: Absolute path to save file
            output_format: Output format ("json" or "yaml")

        Returns:
            Path where file was saved

        Raises:
            ValueError: If output_path is not absolute or format is invalid
        """
        if not os.path.isabs(output_path):
            raise ValueError("output_path must be absolute")

        if output_format not in ["json", "yaml"]:
            raise ValueError("output_format must be 'json' or 'yaml'")

        # Convert to dict
        output_data = serialize_extraction_result(result)

        # Save to file
        with open(output_path, 'w', encoding='utf-8') as f:
            if output_format == 'yaml':
                yaml.dump(output_data, f, default_flow_style=False, allow_unicode=True, sort_keys=False)
            else:
                json.dump(output_data, f, indent=2, ensure_ascii=False)

        return output_path

    def extract_and_save(self, request: ExtractionRequest, system_prompt: str) -> ExtractionResponse:
        """
        Complete extraction workflow: extract from markdown and save to file

        Args:
            request: Extraction request parameters
            system_prompt: System prompt for LLM

        Returns:
            ExtractionResponse with operation results
        """
        try:
            # Extract data
            result = self.extract_from_markdown(
                request.markdown_path,
                system_prompt,
                max_content_length=12000
            )

            # Save to file
            saved_path = self.save_extraction_result(
                result,
                request.output_path,
                request.output_format
            )

            # Count extracted fields (non-empty)
            field_count = sum(1 for field in result.dict().values()
                            if isinstance(field, dict) and any(v for v in field.values() if v))

            return ExtractionResponse(
                status="success",
                output_path=saved_path,
                extraction_summary=f"Extracted {field_count} top-level fields",
                field_count=field_count
            )

        except Exception as e:
            return ExtractionResponse(
                status="error",
                error_message=str(e)
            )

    def validate_api_access(self) -> bool:
        """
        Validate that API access is working

        Returns:
            True if API access is valid, False otherwise
        """
        try:
            client = self._get_client()
            # Try a simple API call to validate access
            response = client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=5
            )
            return True
        except Exception:
            return False


def create_extractor_from_env(model: str = "gpt-4o-mini") -> PaperExtractor:
    """
    Create a PaperExtractor using environment variables

    Args:
        model: Model to use for extraction

    Returns:
        Configured PaperExtractor instance
    """
    return PaperExtractor(model=model)


def extract_paper_data(markdown_path: str, template_path: str, output_path: str,
                      output_format: str = "json", system_prompt: str = "") -> ExtractionResponse:
    """
    Convenience function for paper extraction (legacy compatibility)

    Args:
        markdown_path: Absolute path to markdown file
        template_path: Absolute path to template (for future use)
        output_path: Absolute path to save results
        output_format: Output format ("json" or "yaml")
        system_prompt: System prompt for extraction

    Returns:
        ExtractionResponse with results
    """
    # Create request
    request = ExtractionRequest(
        markdown_path=markdown_path,
        template_path=template_path,
        output_path=output_path,
        output_format=output_format
    )

    # Create extractor
    extractor = create_extractor_from_env()

    # Extract and save
    return extractor.extract_and_save(request, system_prompt)