"""Integration tests for CLI system settings functionality."""

import json
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import yaml
from typer.testing import CliRunner

from aether.cli import app


class TestCLISettingsIntegration:
    """Integration tests for system settings in CLI."""

    def setup_method(self):
        """Set up test environment."""
        self.runner = CliRunner()
        self.temp_dir = tempfile.mkdtemp()
        self.config_file = Path(self.temp_dir) / "aether.yaml"
        self.state_file = Path(self.temp_dir) / "state.json"

    @patch("cli.get_config_file")
    @patch("cli.get_state_file")
    @patch("subprocess.run")
    def test_settings_command_list_common(
        self, mock_run, mock_state_file, mock_config_file
    ):
        """Test settings command with --list-common flag."""
        mock_config_file.return_value = self.config_file
        mock_state_file.return_value = self.state_file

        result = self.runner.invoke(app, ["settings", "--list-common"])

        assert result.exit_code == 0
        assert "Common macOS Settings Reference" in result.stdout
        assert "com.apple.dock.tilesize" in result.stdout
        assert "com.apple.finder.AppleShowAllFiles" in result.stdout

    @patch("cli.get_config_file")
    @patch("cli.get_state_file")
    @patch("subprocess.run")
    def test_settings_command_get_setting(
        self, mock_run, mock_state_file, mock_config_file
    ):
        """Test settings command with --get flag."""
        mock_config_file.return_value = self.config_file
        mock_state_file.return_value = self.state_file
        mock_run.return_value = MagicMock(returncode=0, stdout="true\n", stderr="")

        result = self.runner.invoke(
            app, ["settings", "--get", "com.apple.dock.autohide"]
        )

        assert result.exit_code == 0
        assert "com.apple.dock.autohide = True" in result.stdout
        mock_run.assert_called_once_with(
            ["defaults", "read", "com.apple.dock", "autohide"],
            capture_output=True,
            text=True,
            check=True,
        )

    @patch("cli.get_config_file")
    @patch("cli.get_state_file")
    def test_settings_command_get_invalid_format(
        self, mock_state_file, mock_config_file
    ):
        """Test settings command with invalid setting format."""
        mock_config_file.return_value = self.config_file
        mock_state_file.return_value = self.state_file

        result = self.runner.invoke(app, ["settings", "--get", "invalid_format"])

        assert result.exit_code == 1
        assert "Setting format should be 'domain.key'" in result.stdout

    @patch("cli.get_config_file")
    @patch("cli.get_state_file")
    @patch("subprocess.run")
    def test_settings_command_apply_from_config(
        self, mock_run, mock_state_file, mock_config_file
    ):
        """Test applying settings from aether.yaml configuration."""
        mock_config_file.return_value = self.config_file
        mock_state_file.return_value = self.state_file
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

        # Create config file with settings
        config_data = {
            "packages": [{"name": "git", "prefer": "brew_formula"}],
            "settings": {
                "macos": {
                    "com.apple.dock": {"autohide": True, "tilesize": 64},
                    "NSGlobalDomain": {"KeyRepeat": 2},
                }
            },
        }

        with open(self.config_file, "w") as f:
            yaml.dump(config_data, f)

        result = self.runner.invoke(app, ["settings"])

        assert result.exit_code == 0
        assert "Applying macOS system settings" in result.stdout
        assert "Successfully applied 3 system settings" in result.stdout

    @patch("cli.get_config_file")
    @patch("cli.get_state_file")
    def test_settings_command_no_settings_in_config(
        self, mock_state_file, mock_config_file
    ):
        """Test settings command when no settings are in config."""
        mock_config_file.return_value = self.config_file
        mock_state_file.return_value = self.state_file

        # Create config file without settings
        config_data = {"packages": [{"name": "git", "prefer": "brew_formula"}]}

        with open(self.config_file, "w") as f:
            yaml.dump(config_data, f)

        result = self.runner.invoke(app, ["settings"])

        assert result.exit_code == 0
        assert "No macOS settings found in aether.yaml" in result.stdout

    @patch("cli.get_config_file")
    @patch("cli.get_state_file")
    @patch("subprocess.run")
    def test_settings_command_dry_run(
        self, mock_run, mock_state_file, mock_config_file
    ):
        """Test settings command in dry-run mode."""
        mock_config_file.return_value = self.config_file
        mock_state_file.return_value = self.state_file
        # Don't mock subprocess.run since dry-run shouldn't execute commands

        config_data = {
            "settings": {
                "macos": {
                    "com.apple.dock": {"autohide": True},
                }
            }
        }

        with open(self.config_file, "w") as f:
            yaml.dump(config_data, f)

        result = self.runner.invoke(app, ["settings", "--dry-run"])

        assert result.exit_code == 0
        assert "[DRY RUN]" in result.stdout
        # Should not call subprocess.run in dry-run mode
        mock_run.assert_not_called()

    @patch("cli.get_config_file")
    @patch("cli.get_state_file")
    @patch("cli.bootstrap_state")
    @patch("subprocess.run")
    def test_sync_command_with_settings(
        self, mock_run, mock_bootstrap, mock_state_file, mock_config_file
    ):
        """Test sync command applies settings along with packages."""
        mock_config_file.return_value = self.config_file
        mock_state_file.return_value = self.state_file
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

        # Create initial state
        state_data = {"apps": {}}
        with open(self.state_file, "w") as f:
            json.dump(state_data, f)

        # Create config with both packages and settings
        config_data = {
            "packages": [{"name": "git", "prefer": "brew_formula"}],
            "settings": {
                "macos": {
                    "com.apple.dock": {"autohide": True},
                }
            },
        }

        with open(self.config_file, "w") as f:
            yaml.dump(config_data, f)

        result = self.runner.invoke(app, ["sync", "--dry-run"])

        assert result.exit_code == 0
        assert "System is already synchronized with desired state" in result.stdout
        # Should mention settings in dry-run
        assert "[DRY RUN]" in result.stdout

    @patch("cli.get_config_file")
    @patch("cli.get_state_file")
    @patch("cli.bootstrap_state")
    @patch("subprocess.run")
    def test_sync_command_skip_settings(
        self, mock_run, mock_bootstrap, mock_state_file, mock_config_file
    ):
        """Test sync command with --skip-settings flag."""
        mock_config_file.return_value = self.config_file
        mock_state_file.return_value = self.state_file
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

        # Create initial state
        state_data = {"apps": {}}
        with open(self.state_file, "w") as f:
            json.dump(state_data, f)

        # Create config with settings
        config_data = {
            "packages": [{"name": "git", "prefer": "brew_formula"}],
            "settings": {
                "macos": {
                    "com.apple.dock": {"autohide": True},
                }
            },
        }

        with open(self.config_file, "w") as f:
            yaml.dump(config_data, f)

        result = self.runner.invoke(app, ["sync", "--skip-settings"])

        assert result.exit_code == 0
        assert "System is already synchronized with desired state" in result.stdout
        # Should not mention applying settings
        assert "Applying macOS system settings" not in result.stdout

    @patch("cli.get_config_file")
    @patch("cli.get_state_file")
    def test_config_validation_failure(self, mock_state_file, mock_config_file):
        """Test that invalid config causes validation failure."""
        mock_config_file.return_value = self.config_file
        mock_state_file.return_value = self.state_file

        # Create invalid config (packages should be array, not dict)
        config_data = {"packages": {"invalid": "format"}}

        with open(self.config_file, "w") as f:
            yaml.dump(config_data, f)

        result = self.runner.invoke(app, ["settings"])

        assert result.exit_code == 1
        assert "Configuration validation failed" in result.stdout

    @patch("cli.get_config_file")
    @patch("cli.get_state_file")
    @patch("subprocess.run")
    def test_settings_command_handles_exceptions(
        self, mock_run, mock_state_file, mock_config_file
    ):
        """Test that settings command handles exceptions gracefully."""
        mock_config_file.return_value = self.config_file
        mock_state_file.return_value = self.state_file
        mock_run.side_effect = Exception("Test exception")

        config_data = {
            "settings": {
                "macos": {
                    "com.apple.dock": {"autohide": True},
                }
            }
        }

        with open(self.config_file, "w") as f:
            yaml.dump(config_data, f)

        result = self.runner.invoke(app, ["settings"])

        assert result.exit_code == 1
        assert "Failed to apply system settings" in result.stdout

    def test_empty_config_file(self):
        """Test handling of empty config file."""
        with patch("cli.get_config_file", return_value=self.config_file):
            # Create empty config file
            self.config_file.touch()

            result = self.runner.invoke(app, ["settings"])

            assert result.exit_code == 0
            assert "No macOS settings found" in result.stdout


class TestSettingsConfigurationFormats:
    """Test different configuration formats for settings."""

    def setup_method(self):
        """Set up test environment."""
        self.runner = CliRunner()
        self.temp_dir = tempfile.mkdtemp()
        self.config_file = Path(self.temp_dir) / "aether.yaml"

    @patch("cli.get_config_file")
    @patch("subprocess.run")
    def test_nested_format_settings(self, mock_run, mock_config_file):
        """Test nested format settings configuration."""
        mock_config_file.return_value = self.config_file
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

        config_data = {
            "settings": {
                "macos": {
                    "com.apple.dock": {
                        "autohide": True,
                        "tilesize": 64,
                        "orientation": "bottom",
                    },
                    "com.apple.finder": {"AppleShowAllFiles": True},
                }
            }
        }

        with open(self.config_file, "w") as f:
            yaml.dump(config_data, f)

        result = self.runner.invoke(app, ["settings", "--dry-run"])

        assert result.exit_code == 0
        assert "Setting com.apple.dock autohide = True" in result.stdout
        assert "Setting com.apple.dock tilesize = 64" in result.stdout
        assert "Setting com.apple.finder AppleShowAllFiles = True" in result.stdout

    @patch("cli.get_config_file")
    @patch("subprocess.run")
    def test_flat_format_settings(self, mock_run, mock_config_file):
        """Test flat format settings configuration."""
        mock_config_file.return_value = self.config_file
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

        config_data = {
            "settings": {
                "macos": {
                    "com.apple.dock.autohide": True,
                    "com.apple.dock.tilesize": 64,
                    "com.apple.finder.AppleShowAllFiles": True,
                }
            }
        }

        with open(self.config_file, "w") as f:
            yaml.dump(config_data, f)

        result = self.runner.invoke(app, ["settings", "--dry-run"])

        assert result.exit_code == 0
        assert "Setting com.apple.dock autohide = True" in result.stdout
        assert "Setting com.apple.dock tilesize = 64" in result.stdout
        assert "Setting com.apple.finder AppleShowAllFiles = True" in result.stdout

    @patch("cli.get_config_file")
    @patch("subprocess.run")
    def test_mixed_format_settings(self, mock_run, mock_config_file):
        """Test mixed format settings configuration."""
        mock_config_file.return_value = self.config_file
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

        config_data = {
            "settings": {
                "macos": {
                    # Nested format
                    "com.apple.dock": {
                        "autohide": True,
                        "tilesize": 64,
                    },
                    # Flat format
                    "com.apple.finder.AppleShowAllFiles": True,
                    "NSGlobalDomain.KeyRepeat": 2,
                }
            }
        }

        with open(self.config_file, "w") as f:
            yaml.dump(config_data, f)

        result = self.runner.invoke(app, ["settings", "--dry-run"])

        assert result.exit_code == 0
        assert "Setting com.apple.dock autohide = True" in result.stdout
        assert "Setting com.apple.dock tilesize = 64" in result.stdout
        assert "Setting com.apple.finder AppleShowAllFiles = True" in result.stdout
        assert "Setting NSGlobalDomain KeyRepeat = 2" in result.stdout
