import os
from typing import Dict, Any, List

from dflagentic.config import load_config

def list_deepflame_utils() -> Dict[str, Any]:
    """List all available DeepFlame utilities from configured bin directories.

    Scans the DeepFlame bin paths specified in config.yaml and returns executable utilities.
    Use this to discover available commands before attempting execution.

    Returns:
        Dict containing status, utilities list, and metadata.
    """
    try:
        config = load_config()
        bins = config['deepflame']['bins']

        utilities = set()
        warnings = []

        for bin_path in bins:
            if not os.path.exists(bin_path):
                warnings.append(f"Bin directory not found: {bin_path}")
                continue

            try:
                for item in os.listdir(bin_path):
                    full_path = os.path.join(bin_path, item)
                    if os.path.isfile(full_path) and os.access(full_path, os.X_OK):
                        utilities.add(item)
            except (OSError, PermissionError) as e:
                warnings.append(f"Error scanning {bin_path}: {str(e)}")
                continue

        return {
            'status': 'success',
            'utilities': sorted(list(utilities)),
            'metadata': {
                'source': 'deepflame_bins',
                'bin_paths': bins,
                'warnings': warnings
            }
        }

    except Exception as e:
        return {
            'status': 'error',
            'error_message': f'Failed to list DeepFlame utilities: {str(e)}',
            'metadata': {}
        }