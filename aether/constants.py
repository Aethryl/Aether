"""
Constants and configuration values for Aether CLI.

This module centralizes all magic variables, paths, and configuration values
used throughout the Aether codebase to improve maintainability and consistency.
"""

import os
from pathlib import Path

# =============================================================================
# Environment Variables
# =============================================================================

# Environment variable to enable development mode
DEV_MODE_ENV_VAR = "DEV_DIR"
DEV_MODE_VALUES = ["true", "1", "yes"]

# =============================================================================
# File Extensions
# =============================================================================

YAML_EXTENSION = ".yaml"
JSON_EXTENSION = ".json"
APP_BUNDLE_EXTENSION = ".app"

# =============================================================================
# File Names
# =============================================================================

STATE_FILE_NAME = "state.json"
CONFIG_FILE_NAME = "aether.yaml"

# =============================================================================
# Directory Names and Paths
# =============================================================================

# Application directory name
APP_DIR_NAME = "aether"

# Configuration directory structure
CONFIG_DIR_BASE = Path.home() / ".config"
CONFIG_DIR = CONFIG_DIR_BASE / APP_DIR_NAME

# Data directory within package
DATA_DIR_NAME = "data"
SCROLLS_DIR_NAME = "scrolls"

# macOS specific paths
MACOS_APPLICATIONS_DIR = Path("/Applications")
MACOS_USER_APPLICATIONS_DIR = Path.home() / "Applications"

# =============================================================================
# Configuration File Paths
# =============================================================================


def get_state_file_path() -> Path:
    """Get the path to the state file based on environment."""
    if os.getenv(DEV_MODE_ENV_VAR, "").lower() in DEV_MODE_VALUES:
        return Path.cwd() / STATE_FILE_NAME
    return CONFIG_DIR / STATE_FILE_NAME


def get_config_file_path() -> Path:
    """Get the path to the config file based on environment."""
    if os.getenv(DEV_MODE_ENV_VAR, "").lower() in DEV_MODE_VALUES:
        return Path.cwd() / CONFIG_FILE_NAME
    return CONFIG_DIR / CONFIG_FILE_NAME


def get_scrolls_directory() -> Path:
    """Get the path to the scrolls directory."""
    return Path(__file__).parent / DATA_DIR_NAME / SCROLLS_DIR_NAME


# =============================================================================
# Package Manager Types
# =============================================================================

from enum import StrEnum


class InstallType(StrEnum):
    """Package manager and installation type constants."""

    BREW_FORMULA = "brew_formula"
    BREW_CASK = "brew_cask"
    MACSTORE = "macstore"
    APT = "apt"
    DMG = "dmg"
    MANUAL = "manual"


# List of all supported install types
SUPPORTED_INSTALL_TYPES = [
    InstallType.BREW_FORMULA,
    InstallType.BREW_CASK,
    InstallType.MACSTORE,
    InstallType.APT,
    InstallType.DMG,
    InstallType.MANUAL,
]

# =============================================================================
# System Commands
# =============================================================================

# Package manager commands
BREW_COMMAND = "brew"
MAS_COMMAND = "mas"

# System commands
DEFAULTS_COMMAND = "defaults"
KILLALL_COMMAND = "killall"

# =============================================================================
# macOS System Settings
# =============================================================================

# Common macOS preference domains
MACOS_DOMAINS = {
    "dock": "com.apple.dock",
    "finder": "com.apple.finder",
    "global": "NSGlobalDomain",
    "safari": "com.apple.Safari",
    "screenshots": "com.apple.screencapture",
}

# Common dock settings
DOCK_SETTINGS = {
    "autohide": "autohide",
    "tilesize": "tilesize",
    "show_recents": "show-recents",
    "magnification": "magnification",
    "orientation": "orientation",
}

# Common finder settings
FINDER_SETTINGS = {
    "show_all_files": "AppleShowAllFiles",
    "show_path_bar": "ShowPathbar",
    "show_status_bar": "ShowStatusBar",
    "show_tab_view": "ShowTabView",
}

# Common global settings
GLOBAL_SETTINGS = {
    "show_all_extensions": "AppleShowAllExtensions",
    "key_repeat": "KeyRepeat",
    "initial_key_repeat": "InitialKeyRepeat",
    "apple_action_on_double_click": "AppleActionOnDoubleClick",
}

# =============================================================================
# CLI Output Symbols
# =============================================================================

# Success/failure indicators
SUCCESS_SYMBOL = "✅"
FAILURE_SYMBOL = "❌"
WARNING_SYMBOL = "⚠️"
INFO_SYMBOL = "💡"

# Progress indicators
PROGRESS_SYMBOL = "🔄"
INSTALL_SYMBOL = "📦"
UNINSTALL_SYMBOL = "🗑️"
SETTINGS_SYMBOL = "🔧"

# =============================================================================
# Default Values
# =============================================================================

# Default dock icon size
DEFAULT_DOCK_SIZE = 64

# Default key repeat settings
DEFAULT_KEY_REPEAT = 2
DEFAULT_INITIAL_KEY_REPEAT = 15

# Maximum number of parallel operations
MAX_PARALLEL_OPERATIONS = 4

# =============================================================================
# Validation Patterns
# =============================================================================

# Valid package name pattern (alphanumeric, hyphens, underscores, dots)
VALID_PACKAGE_NAME_PATTERN = r"^[a-zA-Z0-9._-]+$"

# Valid preference domain pattern
VALID_DOMAIN_PATTERN = r"^[a-zA-Z0-9.-]+$"

# =============================================================================
# Error Messages
# =============================================================================

ERROR_MESSAGES = {
    "config_not_found": "Configuration file not found",
    "state_not_found": "State file not found",
    "scroll_not_found": "Scroll file not found",
    "invalid_yaml": "Invalid YAML format",
    "invalid_json": "Invalid JSON format",
    "permission_denied": "Permission denied",
    "command_not_found": "Command not found",
    "installation_failed": "Installation failed",
    "uninstallation_failed": "Uninstallation failed",
}

# =============================================================================
# Success Messages
# =============================================================================

SUCCESS_MESSAGES = {
    "config_created": "Configuration file created successfully",
    "state_updated": "State updated successfully",
    "installation_complete": "Installation completed successfully",
    "uninstallation_complete": "Uninstallation completed successfully",
    "sync_complete": "Synchronization completed successfully",
    "settings_applied": "System settings applied successfully",
}

# =============================================================================
# File Templates
# =============================================================================

# Default configuration template
DEFAULT_CONFIG_TEMPLATE = """# Aether Configuration
# Define your packages and system settings here

packages:
  # Example packages
  # - name: git
  # - name: visual-studio-code
  #   prefer: brew_cask

settings:
  macos:
    # Example dock settings
    # com.apple.dock:
    #   autohide: true
    #   tilesize: 48

    # Example finder settings
    # com.apple.finder:
    #   AppleShowAllFiles: true
    #   ShowPathbar: true
"""

# Default state template
DEFAULT_STATE_TEMPLATE = {
    "apps": {},
    "packages": {},
    "last_updated": None,
    "version": "1.0.0",
}
