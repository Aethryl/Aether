"""
System settings management for Aether.

This module handles applying system configuration settings across platforms.
Currently focuses on macOS with expandable architecture for future platforms.
"""

import subprocess
import sys
from typing import Any, Dict, List, Optional

import typer


class SystemSettingsError(Exception):
    """Raised when system settings operations fail."""

    pass


class MacOSSettingsHandler:
    """Handler for macOS system settings using the defaults command."""

    def __init__(self, dry_run: bool = False):
        self.dry_run = dry_run
        self.applied_settings: List[str] = []
        self.failed_settings: List[str] = []

    def _run_defaults_command(self, args: List[str], description: str) -> bool:
        """
        Run a defaults command and return success status.

        Args:
            args: Command arguments for defaults
            description: Description for logging

        Returns:
            True if command succeeded, False otherwise
        """
        cmd = ["defaults"] + args

        if self.dry_run:
            typer.echo(f"     [DRY RUN] Would run: {' '.join(cmd)}")
            return True

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            return True
        except subprocess.CalledProcessError as e:
            typer.echo(f"     ❌ Failed to {description}: {e.stderr.strip()}")
            return False
        except FileNotFoundError:
            typer.echo("     ❌ defaults command not found")
            return False

    def _convert_value(self, value: Any) -> List[str]:
        """
        Convert a Python value to defaults command arguments.

        Args:
            value: The value to convert

        Returns:
            List of string arguments for the defaults command
        """
        if isinstance(value, bool):
            return ["-bool", "true" if value else "false"]
        elif isinstance(value, int):
            return ["-int", str(value)]
        elif isinstance(value, float):
            return ["-float", str(value)]
        elif isinstance(value, str):
            return ["-string", value]
        elif isinstance(value, list):
            # For arrays, we need to handle them specially
            return ["-array"] + [str(item) for item in value]
        elif isinstance(value, dict):
            # For dictionaries, convert to JSON and use -dict
            return ["-dict"] + [
                f"{k} {self._format_dict_value(v)}" for k, v in value.items()
            ]
        else:
            # Default to string representation
            return ["-string", str(value)]

    def _format_dict_value(self, value: Any) -> str:
        """Format a dictionary value for the defaults command."""
        if isinstance(value, bool):
            return "-bool " + ("true" if value else "false")
        elif isinstance(value, int):
            return f"-int {value}"
        elif isinstance(value, float):
            return f"-float {value}"
        else:
            return f"-string {value}"

    def apply_setting(self, domain: str, key: str, value: Any) -> bool:
        """
        Apply a single macOS setting using defaults.

        Args:
            domain: The domain (app identifier) for the setting
            key: The preference key
            value: The value to set

        Returns:
            True if setting was applied successfully
        """
        setting_desc = f"set {domain} {key}"

        # Handle special case for global domain
        if domain.lower() in ["nsglobaldomain", "global", "-g"]:
            domain_args = ["-g"]
        else:
            domain_args = [domain]

        # Convert value to appropriate defaults command format
        value_args = self._convert_value(value)

        # Build the complete command
        args = ["write"] + domain_args + [key] + value_args

        success = self._run_defaults_command(args, setting_desc)

        if success:
            self.applied_settings.append(f"{domain} {key}")
        else:
            self.failed_settings.append(f"{domain} {key}")

        return success

    def get_current_setting(self, domain: str, key: str) -> Optional[Any]:
        """
        Get the current value of a macOS setting.

        Args:
            domain: The domain (app identifier) for the setting
            key: The preference key

        Returns:
            Current value or None if not found/error
        """
        if domain.lower() in ["nsglobaldomain", "global", "-g"]:
            domain_args = ["-g"]
        else:
            domain_args = [domain]

        cmd = ["defaults", "read"] + domain_args + [key]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            # Try to parse the result as different types
            output = result.stdout.strip()

            # Boolean values
            if output in ["1", "true", "TRUE", "YES"]:
                return True
            elif output in ["0", "false", "FALSE", "NO"]:
                return False

            # Try integer
            try:
                return int(output)
            except ValueError:
                pass

            # Try float
            try:
                return float(output)
            except ValueError:
                pass

            # Return as string
            return output

        except subprocess.CalledProcessError:
            return None

    def apply_settings(self, settings: Dict[str, Any]) -> bool:
        """
        Apply a collection of macOS settings.

        Args:
            settings: Dictionary of settings where keys are in format "domain.key"
                     or nested dict with domain -> {key: value}

        Returns:
            True if all settings were applied successfully
        """
        if not settings:
            return True

        typer.echo("🔧 Applying macOS system settings...")

        all_success = True
        settings_count = 0

        for setting_key, value in settings.items():
            if isinstance(value, dict):
                # Nested format: domain -> {key: value, key2: value2}
                domain = setting_key
                for key, val in value.items():
                    settings_count += 1
                    typer.echo(f"   Setting {domain} {key} = {val}")
                    if not self.apply_setting(domain, key, val):
                        all_success = False
            else:
                # Flat format: "domain.key" -> value
                if "." in setting_key:
                    domain, key = setting_key.rsplit(".", 1)
                    settings_count += 1
                    typer.echo(f"   Setting {domain} {key} = {value}")
                    if not self.apply_setting(domain, key, value):
                        all_success = False
                else:
                    typer.echo(
                        f"   ⚠️ Invalid setting format: {setting_key} (should be 'domain.key' or nested)"
                    )
                    all_success = False

        if all_success and settings_count > 0:
            typer.echo(f"✅ Successfully applied {settings_count} system settings")
            self._suggest_restart_if_needed()
        elif settings_count > 0:
            success_count = len(self.applied_settings)
            typer.echo(f"⚠️ Applied {success_count}/{settings_count} system settings")
            if self.failed_settings:
                typer.echo(f"   Failed settings: {', '.join(self.failed_settings)}")

        return all_success

    def _suggest_restart_if_needed(self):
        """Suggest restart/logout if settings that require it were changed."""
        restart_domains = [
            "com.apple.dock",
            "com.apple.finder",
            "com.apple.systemuiserver",
            "nsglobaldomain",
        ]

        needs_restart = any(
            any(domain in setting for domain in restart_domains)
            for setting in self.applied_settings
        )

        if needs_restart:
            typer.echo(
                "💡 Some settings may require logging out and back in to take effect"
            )


class SystemSettingsManager:
    """Cross-platform system settings manager."""

    def __init__(self, dry_run: bool = False):
        self.dry_run = dry_run
        self.platform_handler = self._get_platform_handler()

    def _get_platform_handler(self):
        """Get the appropriate platform handler."""
        if sys.platform == "darwin":
            return MacOSSettingsHandler(dry_run=self.dry_run)
        else:
            raise SystemSettingsError(f"Platform {sys.platform} not supported yet")

    def apply_settings(self, settings: Dict[str, Any]) -> bool:
        """Apply system settings using the appropriate platform handler."""
        if not settings:
            return True

        return self.platform_handler.apply_settings(settings)

    def get_current_setting(self, domain: str, key: str) -> Optional[Any]:
        """Get current value of a system setting."""
        return self.platform_handler.get_current_setting(domain, key)


# Predefined common macOS settings for easy reference
COMMON_MACOS_SETTINGS = {
    # Dock settings
    "com.apple.dock.tilesize": "Dock icon size (default: 64)",
    "com.apple.dock.autohide": "Auto-hide dock (true/false)",
    "com.apple.dock.orientation": "Dock position (left/bottom/right)",
    "com.apple.dock.minimize-to-application": "Minimize windows to app icon (true/false)",
    "com.apple.dock.show-recents": "Show recent apps in dock (true/false)",
    # Finder settings
    "com.apple.finder.AppleShowAllFiles": "Show hidden files (true/false)",
    "com.apple.finder.ShowPathbar": "Show path bar (true/false)",
    "com.apple.finder.ShowStatusBar": "Show status bar (true/false)",
    "com.apple.finder._FXShowPosixPathInTitle": "Show full path in title (true/false)",
    # Global/System settings
    "NSGlobalDomain.AppleShowAllExtensions": "Show file extensions (true/false)",
    "NSGlobalDomain.com.apple.swipescrolldirection": "Natural scrolling (true/false)",
    "NSGlobalDomain.InitialKeyRepeat": "Key repeat delay (default: 15)",
    "NSGlobalDomain.KeyRepeat": "Key repeat rate (default: 2)",
    # Screenshots
    "com.apple.screencapture.location": "Screenshot save location (string path)",
    "com.apple.screencapture.type": "Screenshot format (png/jpg/tiff/pdf)",
    "com.apple.screencapture.show-thumbnail": "Show screenshot thumbnail (true/false)",
    # Menu bar
    "com.apple.systemuiserver.menuExtras": "Menu bar extras (array of paths)",
    "NSGlobalDomain._HIHideMenuBar": "Auto-hide menu bar (true/false)",
}


def print_common_settings():
    """Print a list of common macOS settings for reference."""
    from rich.console import Console
    from rich.table import Table

    console = Console()

    categories = {
        "Dock": ["com.apple.dock"],
        "Finder": ["com.apple.finder"],
        "Global/System": ["NSGlobalDomain"],
        "Screenshots": ["com.apple.screencapture"],
        "Menu Bar": ["com.apple.systemuiserver"],
    }

    table = Table(
        title="Common macOS Settings Reference",
        show_header=True,
        header_style="bold magenta",
    )
    table.add_column("Category", style="cyan")
    table.add_column("Setting Key", style="green")
    table.add_column("Description", style="white")

    for category, prefixes in categories.items():
        first_in_category = True
        for key, description in COMMON_MACOS_SETTINGS.items():
            if any(key.startswith(prefix) for prefix in prefixes):
                category_display = category if first_in_category else ""
                table.add_row(category_display, key, description)
                first_in_category = False

    console.print(table)
