#!/usr/bin/env python3
"""
PDF to Markdown Converter for Paper Analysis Skill

Converts PDF files to markdown format using markitdown or mineru tools.
Implements standardized output structure for seamless integration with paper analysis workflow.

Usage:
    python convert_pdf_to_md.py --input_pdf /path/to/input.pdf --output_dir /path/to/output --method markitdown
    python convert_pdf_to_md.py --input_pdf /path/to/input.pdf --output_dir /path/to/output --method mineru
"""

import os
import sys
import argparse
import subprocess
import tempfile
import shutil
from pathlib import Path
import json


def main():
    """Main entry point for PDF conversion."""
    parser = argparse.ArgumentParser(description="Convert PDF to markdown")
    parser.add_argument("--input_pdf", required=True, help="Absolute path to input PDF file")
    parser.add_argument("--output_dir", required=True, help="Absolute path to output directory")
    parser.add_argument("--method", choices=["markitdown", "mineru"], default="markitdown",
                       help="PDF processing method to use")
    parser.add_argument("--china_source", action="store_true",
                       help="Use China source for mineru (modelscope)")

    args = parser.parse_args()

    try:
        result = process_pdf(args.input_pdf, args.output_dir, args.method, args.china_source)
        print(json.dumps(result, indent=2))
        sys.exit(0 if result["status"] == "success" else 1)
    except Exception as e:
        error_result = {
            "status": "error",
            "method": args.method,
            "error": f"Unexpected error: {str(e)}"
        }
        print(json.dumps(error_result, indent=2))
        sys.exit(1)


def process_pdf(input_pdf: str, output_dir: str, method: str = "markitdown", china_source: bool = False) -> dict:
    """
    Unified PDF processing with standardized output structure.

    Args:
        input_pdf: Absolute path to input PDF file
        output_dir: Absolute path to output directory
        method: Processing method ("markitdown" or "mineru")
        china_source: Use China source for mineru

    Returns:
        Dict with processing results
    """
    # Validate inputs
    if not os.path.isabs(input_pdf):
        return {
            "status": "error",
            "method": method,
            "error": "input_pdf must be an absolute path"
        }

    if not os.path.isabs(output_dir):
        return {
            "status": "error",
            "method": method,
            "error": "output_dir must be an absolute path"
        }

    if not os.path.exists(input_pdf):
        return {
            "status": "error",
            "method": method,
            "error": f"Input PDF not found: {input_pdf}"
        }

    # Create standardized directory structure
    pdf_basename = Path(input_pdf).stem
    target_dir = Path(output_dir) / pdf_basename / "auto"
    target_md = target_dir / f"{pdf_basename}.md"

    try:
        target_dir.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        return {
            "status": "error",
            "method": method,
            "error": f"Failed to create output directory: {str(e)}"
        }

    # Choose method and process
    if method == "markitdown":
        return _process_markitdown(input_pdf, target_md)
    elif method == "mineru":
        return _process_mineru(input_pdf, output_dir, target_md, china_source)
    else:
        return {
            "status": "error",
            "method": method,
            "error": f"Unknown method: {method}"
        }


def _process_markitdown(input_pdf: str, target_md: Path) -> dict:
    """
    Process PDF with markitdown.

    Args:
        input_pdf: Path to input PDF
        target_md: Path to target markdown file

    Returns:
        Dict with processing results
    """
    try:
        # Import markitdown
        try:
            from markitdown import MarkItDown
        except ImportError:
            return {
                "status": "error",
                "method": "markitdown",
                "error": "markitdown library not installed. Install with: pip install markitdown"
            }

        # Initialize markitdown
        markitdown = MarkItDown()

        # Convert PDF to markdown
        result = markitdown.convert(input_pdf)

        # Write to target file
        with open(target_md, 'w', encoding='utf-8') as f:
            f.write(result.text_content)

        # Check if target file exists and has content
        if target_md.exists() and target_md.stat().st_size > 0:
            return {
                "status": "success",
                "method": "markitdown",
                "output_file": str(target_md),
                "output_dir_structure": str(target_md.parent.parent)
            }
        else:
            return {
                "status": "error",
                "method": "markitdown",
                "error": "Target markdown file not created or empty"
            }

    except Exception as e:
        return {
            "status": "error",
            "method": "markitdown",
            "error": str(e)
        }


def _process_mineru(input_pdf: str, output_dir: str, target_md: Path, china_source: bool = False) -> dict:
    """
    Process PDF with MinerU.

    Args:
        input_pdf: Path to input PDF
        output_dir: Base output directory
        target_md: Path to target markdown file
        china_source: Use China source

    Returns:
        Dict with processing results
    """
    try:
        # Check if mineru is available (will be validated by command execution)
        pass

        # Use temp directory for MinerU processing
        with tempfile.TemporaryDirectory() as temp_dir:
            # Prepare command
            cmd = [
                "magic-pdf",
                "-p", input_pdf,
                "-o", temp_dir,
                "-m", "auto"  # Use auto mode for markdown output
            ]

            if china_source:
                cmd.extend(["--model", "modelscope"])

            try:
                # Run mineru command
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=600  # 10 minutes timeout
                )

                if result.returncode == 0:
                    # Find MinerU's output markdown
                    mineru_md = Path(temp_dir) / Path(input_pdf).stem / "auto" / f"{Path(input_pdf).stem}.md"

                    if mineru_md.exists():
                        # Copy to standardized location
                        target_md.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(mineru_md, target_md)

                        return {
                            "status": "success",
                            "method": "mineru",
                            "output_file": str(target_md),
                            "output_dir_structure": str(target_md.parent.parent)
                        }
                    else:
                        return {
                            "status": "error",
                            "method": "mineru",
                            "error": "MinerU completed but output markdown not found",
                            "stdout": result.stdout,
                            "stderr": result.stderr
                        }
                else:
                    return {
                        "status": "error",
                        "method": "mineru",
                        "error": "MinerU command failed",
                        "stdout": result.stdout,
                        "stderr": result.stderr
                    }

            except subprocess.TimeoutExpired:
                return {
                    "status": "error",
                    "method": "mineru",
                    "error": "MinerU processing timed out after 10 minutes"
                }

    except Exception as e:
        return {
            "status": "error",
            "method": "mineru",
            "error": str(e)
        }


if __name__ == "__main__":
    main()