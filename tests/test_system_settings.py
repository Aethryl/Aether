"""Tests for system settings functionality."""

import subprocess
from unittest.mock import MagicMock, patch

import pytest

from aether.core.system_settings import (
    MacOSSettingsHandler,
    SystemSettingsError,
    SystemSettingsManager,
)


class TestMacOSSettingsHandler:
    """Tests for MacOSSettingsHandler class."""

    def test_init(self):
        """Test initialization of handler."""
        handler = MacOSSettingsHandler()
        assert handler.dry_run is False
        assert handler.applied_settings == []
        assert handler.failed_settings == []

        handler_dry = MacOSSettingsHandler(dry_run=True)
        assert handler_dry.dry_run is True

    def test_convert_value_bool(self):
        """Test converting boolean values."""
        handler = MacOSSettingsHandler()

        assert handler._convert_value(True) == ["-bool", "true"]
        assert handler._convert_value(False) == ["-bool", "false"]

    def test_convert_value_int(self):
        """Test converting integer values."""
        handler = MacOSSettingsHandler()

        assert handler._convert_value(42) == ["-int", "42"]
        assert handler._convert_value(0) == ["-int", "0"]
        assert handler._convert_value(-10) == ["-int", "-10"]

    def test_convert_value_float(self):
        """Test converting float values."""
        handler = MacOSSettingsHandler()

        assert handler._convert_value(3.14) == ["-float", "3.14"]
        assert handler._convert_value(0.0) == ["-float", "0.0"]

    def test_convert_value_string(self):
        """Test converting string values."""
        handler = MacOSSettingsHandler()

        assert handler._convert_value("test") == ["-string", "test"]
        assert handler._convert_value("") == ["-string", ""]
        assert handler._convert_value("with spaces") == ["-string", "with spaces"]

    def test_convert_value_list(self):
        """Test converting list values."""
        handler = MacOSSettingsHandler()

        assert handler._convert_value([1, 2, 3]) == ["-array", "1", "2", "3"]
        assert handler._convert_value(["a", "b"]) == ["-array", "a", "b"]
        assert handler._convert_value([]) == ["-array"]

    @patch("subprocess.run")
    def test_run_defaults_command_success(self, mock_run):
        """Test successful defaults command execution."""
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

        handler = MacOSSettingsHandler()
        result = handler._run_defaults_command(
            ["write", "test.domain", "key", "-bool", "true"], "test setting"
        )

        assert result is True
        mock_run.assert_called_once_with(
            ["defaults", "write", "test.domain", "key", "-bool", "true"],
            capture_output=True,
            text=True,
            check=True,
        )

    @patch("subprocess.run")
    def test_run_defaults_command_failure(self, mock_run):
        """Test failed defaults command execution."""
        mock_run.side_effect = subprocess.CalledProcessError(
            1, "defaults", stderr="Error message"
        )

        handler = MacOSSettingsHandler()
        result = handler._run_defaults_command(
            ["write", "test.domain", "key", "-bool", "true"], "test setting"
        )

        assert result is False

    def test_run_defaults_command_dry_run(self):
        """Test defaults command in dry run mode."""
        handler = MacOSSettingsHandler(dry_run=True)
        result = handler._run_defaults_command(
            ["write", "test.domain", "key", "-bool", "true"], "test setting"
        )

        assert result is True

    @patch("subprocess.run")
    def test_apply_setting_success(self, mock_run):
        """Test successful setting application."""
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

        handler = MacOSSettingsHandler()
        result = handler.apply_setting("com.apple.dock", "autohide", True)

        assert result is True
        assert "com.apple.dock autohide" in handler.applied_settings
        assert len(handler.failed_settings) == 0

    @patch("subprocess.run")
    def test_apply_setting_failure(self, mock_run):
        """Test failed setting application."""
        mock_run.side_effect = subprocess.CalledProcessError(
            1, "defaults", stderr="Error"
        )

        handler = MacOSSettingsHandler()
        result = handler.apply_setting("com.apple.dock", "autohide", True)

        assert result is False
        assert len(handler.applied_settings) == 0
        assert "com.apple.dock autohide" in handler.failed_settings

    @patch("subprocess.run")
    def test_apply_setting_global_domain(self, mock_run):
        """Test applying setting to global domain."""
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

        handler = MacOSSettingsHandler()
        handler.apply_setting("NSGlobalDomain", "AppleShowAllExtensions", True)

        # Verify the command was called with -g flag
        expected_cmd = [
            "defaults",
            "write",
            "-g",
            "AppleShowAllExtensions",
            "-bool",
            "true",
        ]
        mock_run.assert_called_once_with(
            expected_cmd, capture_output=True, text=True, check=True
        )

    @patch("subprocess.run")
    def test_get_current_setting_success(self, mock_run):
        """Test getting current setting value successfully."""
        mock_run.return_value = MagicMock(returncode=0, stdout="true\n", stderr="")

        handler = MacOSSettingsHandler()
        result = handler.get_current_setting("com.apple.dock", "autohide")

        assert result is True

    @patch("subprocess.run")
    def test_get_current_setting_integer(self, mock_run):
        """Test getting integer setting value."""
        mock_run.return_value = MagicMock(returncode=0, stdout="64\n", stderr="")

        handler = MacOSSettingsHandler()
        result = handler.get_current_setting("com.apple.dock", "tilesize")

        assert result == 64

    @patch("subprocess.run")
    def test_get_current_setting_string(self, mock_run):
        """Test getting string setting value."""
        mock_run.return_value = MagicMock(returncode=0, stdout="bottom\n", stderr="")

        handler = MacOSSettingsHandler()
        result = handler.get_current_setting("com.apple.dock", "orientation")

        assert result == "bottom"

    @patch("subprocess.run")
    def test_get_current_setting_not_found(self, mock_run):
        """Test getting non-existent setting."""
        mock_run.side_effect = subprocess.CalledProcessError(1, "defaults")

        handler = MacOSSettingsHandler()
        result = handler.get_current_setting("com.apple.dock", "nonexistent")

        assert result is None

    @patch("subprocess.run")
    def test_apply_settings_flat_format(self, mock_run):
        """Test applying settings in flat format (domain.key: value)."""
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

        handler = MacOSSettingsHandler()
        settings = {
            "com.apple.dock.autohide": True,
            "com.apple.dock.tilesize": 64,
            "NSGlobalDomain.AppleShowAllExtensions": True,
        }

        result = handler.apply_settings(settings)

        assert result is True
        assert len(handler.applied_settings) == 3
        assert "com.apple.dock autohide" in handler.applied_settings
        assert "com.apple.dock tilesize" in handler.applied_settings
        assert "NSGlobalDomain AppleShowAllExtensions" in handler.applied_settings

    @patch("subprocess.run")
    def test_apply_settings_nested_format(self, mock_run):
        """Test applying settings in nested format (domain: {key: value})."""
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

        handler = MacOSSettingsHandler()
        settings = {
            "com.apple.dock": {
                "autohide": True,
                "tilesize": 64,
            },
            "NSGlobalDomain": {
                "AppleShowAllExtensions": True,
            },
        }

        result = handler.apply_settings(settings)

        assert result is True
        assert len(handler.applied_settings) == 3

    @patch("subprocess.run")
    def test_apply_settings_mixed_success_failure(self, mock_run):
        """Test applying settings with some failures."""

        def side_effect(cmd, **kwargs):
            # Fail on tilesize setting
            if "tilesize" in cmd:
                raise subprocess.CalledProcessError(1, "defaults", stderr="Error")
            return MagicMock(returncode=0, stdout="", stderr="")

        mock_run.side_effect = side_effect

        handler = MacOSSettingsHandler()
        settings = {
            "com.apple.dock.autohide": True,
            "com.apple.dock.tilesize": 64,
        }

        result = handler.apply_settings(settings)

        assert result is False
        assert len(handler.applied_settings) == 1
        assert len(handler.failed_settings) == 1

    def test_apply_settings_empty(self):
        """Test applying empty settings."""
        handler = MacOSSettingsHandler()
        result = handler.apply_settings({})

        assert result is True

    def test_apply_settings_invalid_format(self):
        """Test applying settings with invalid format."""
        handler = MacOSSettingsHandler()
        settings = {"invalid_key_without_dot": "value"}

        result = handler.apply_settings(settings)

        assert result is False


class TestSystemSettingsManager:
    """Tests for SystemSettingsManager class."""

    def test_init_macos(self):
        """Test initialization on macOS platform."""
        with patch("sys.platform", "darwin"):
            manager = SystemSettingsManager()
            assert isinstance(manager.platform_handler, MacOSSettingsHandler)

    def test_init_unsupported_platform(self):
        """Test initialization on unsupported platform."""
        with patch("sys.platform", "linux"):
            with pytest.raises(
                SystemSettingsError, match="Platform linux not supported"
            ):
                SystemSettingsManager()

    @patch("sys.platform", "darwin")
    @patch("subprocess.run")
    def test_apply_settings(self, mock_run):
        """Test applying settings through manager."""
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

        manager = SystemSettingsManager()
        settings = {"com.apple.dock.autohide": True}

        result = manager.apply_settings(settings)

        assert result is True

    @patch("sys.platform", "darwin")
    @patch("subprocess.run")
    def test_get_current_setting(self, mock_run):
        """Test getting current setting through manager."""
        mock_run.return_value = MagicMock(returncode=0, stdout="true\n", stderr="")

        manager = SystemSettingsManager()
        result = manager.get_current_setting("com.apple.dock", "autohide")

        assert result is True

    def test_apply_settings_empty(self):
        """Test applying empty settings."""
        with patch("sys.platform", "darwin"):
            manager = SystemSettingsManager()
            result = manager.apply_settings({})

            assert result is True


class TestCommonSettings:
    """Tests for common settings functionality."""

    def test_common_settings_dict_exists(self):
        """Test that common settings dictionary is available."""
        from system_settings import COMMON_MACOS_SETTINGS

        assert isinstance(COMMON_MACOS_SETTINGS, dict)
        assert len(COMMON_MACOS_SETTINGS) > 0

        # Check some expected settings
        assert "com.apple.dock.tilesize" in COMMON_MACOS_SETTINGS
        assert "com.apple.finder.AppleShowAllFiles" in COMMON_MACOS_SETTINGS
        assert "NSGlobalDomain.AppleShowAllExtensions" in COMMON_MACOS_SETTINGS

    def test_print_common_settings(self, capsys):
        """Test printing common settings reference."""
        from system_settings import print_common_settings

        print_common_settings()
        captured = capsys.readouterr()

        assert "Common macOS Settings Reference" in captured.out
        assert "Dock:" in captured.out
        assert "Finder:" in captured.out
        assert "com.apple.dock.tilesize" in captured.out


@pytest.fixture
def sample_settings():
    """Sample settings for testing."""
    return {
        "com.apple.dock": {
            "autohide": True,
            "tilesize": 64,
            "orientation": "bottom",
        },
        "com.apple.finder": {
            "AppleShowAllFiles": True,
            "ShowPathbar": True,
        },
        "NSGlobalDomain": {
            "AppleShowAllExtensions": True,
            "KeyRepeat": 2,
        },
    }


class TestIntegration:
    """Integration tests for system settings."""

    @patch("sys.platform", "darwin")
    @patch("subprocess.run")
    def test_full_settings_application(self, mock_run, sample_settings):
        """Test full settings application workflow."""
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

        manager = SystemSettingsManager()
        result = manager.apply_settings(sample_settings)

        assert result is True
        # Should have been called 7 times (3 + 2 + 2 settings)
        assert mock_run.call_count == 7

    @patch("sys.platform", "darwin")
    def test_dry_run_workflow(self, sample_settings):
        """Test dry run workflow doesn't execute commands."""
        manager = SystemSettingsManager(dry_run=True)
        result = manager.apply_settings(sample_settings)

        assert result is True
