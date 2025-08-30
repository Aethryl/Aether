# validate_aether.py
"""
Validate an Aether YAML configuration using Pydantic schemas.

Dependencies:
    pip install pyyaml pydantic
"""

import os
import sys
from pathlib import Path

import yaml

from ..schemas.config_schema import Config
from ..schemas.scroll_schema import Scroll


def load_yaml(file_path: Path) -> dict:
    """Load a YAML file into a Python dict using PyYAML."""
    with open(file_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def validate_config(file_path: Path):
    """Load and validate the YAML config against the Aether schema."""
    try:
        data = load_yaml(file_path)
        config = Config.model_validate(data)
        print(f"✅ YAML is valid: {file_path}")
        return config
    except Exception as e:
        print(f"❌ Validation failed: {e}")
        sys.exit(1)


def validate_scroll_file(file_path: Path):
    """Load and validate a YAML scroll file against the Scroll schema."""
    try:
        data = load_yaml(file_path)
        scroll = Scroll.model_validate(data)
        print(f"✅ Scroll is valid: {file_path}")
        return scroll
    except Exception as e:
        print(f"❌ Scroll validation failed: {e}")
        sys.exit(1)


def validate_config_file(file_path: Path):
    """Wrapper function for config validation to match expected API."""
    return validate_config(file_path)


if __name__ == "__main__":
    # Default config location
    if os.getenv("DEV_DIR", "").lower() in ["true", "1", "yes"]:
        print("Using local aether.yml in current directory")
        config_file = Path.cwd() / "aether.yaml"
    else:
        config_file = Path.home() / ".config/aether/aether.yaml"

    # Allow override via CLI arg
    if len(sys.argv) > 1:
        config_file = Path(sys.argv[1])

    validate_config(config_file)
