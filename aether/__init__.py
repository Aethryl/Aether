"""
Aether - A modern, declarative CLI tool for managing apps, packages, and system setup across platforms.
"""

__version__ = "0.1.0"
__author__ = "Aether Team"
__description__ = "Declarative macOS package and system settings manager"

# Main exports
from .cli import app as cli_app

__all__ = ["cli_app", "__version__"]
