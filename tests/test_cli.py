import json
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import yaml
from typer.testing import CliRunner

from cli import (
    app,
    get_config_file,
    get_state_file,
    install_package,
    run_command,
    scroll_exists,
    uninstall_package,
)
from schemas.state_schema import InstallType


@pytest.fixture
def runner():
    """Create a CLI runner for testing."""
    return CliRunner()


@pytest.fixture
def temp_dir():
    """Create a temporary directory for testing."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        yield Path(tmp_dir)


@pytest.fixture
def mock_scrolls_dir(temp_dir, monkeypatch):
    """Mock the SCROLLS_DIR to use temp directory."""
    scrolls_dir = temp_dir / "scrolls"
    scrolls_dir.mkdir()
    monkeypatch.setattr("cli.SCROLLS_DIR", scrolls_dir)
    return scrolls_dir


@pytest.fixture
def sample_state_data():
    """Sample state data for testing."""
    return {
        "apps": {
            "git": {
                "install_type": "brew_formula",
                "version": "2.39.0",
                "managed_by_aether": True,
            },
            "visual-studio-code": {
                "install_type": "brew_cask",
                "version": "1.75.0",
                "managed_by_aether": True,
            },
            "xcode": {
                "install_type": "macstore",
                "id": "497799835",
                "managed_by_aether": False,
            },
        }
    }


@pytest.fixture
def sample_config_data():
    """Sample config data for testing."""
    return {
        "packages": [
            {"name": "git"},
            {"name": "visual-studio-code"},
            {"name": "node", "prefer": "brew_formula"},
        ]
    }


class TestFileUtilities:
    """Test file utility functions."""

    def test_get_state_file_dev_mode(self, temp_dir, monkeypatch):
        """Test state file path in dev mode."""
        monkeypatch.setenv("DEV_DIR", "true")
        monkeypatch.setattr("pathlib.Path.cwd", lambda: temp_dir)

        result = get_state_file()
        assert result == temp_dir / "state.json"

    def test_get_state_file_production(self, monkeypatch):
        """Test state file path in production mode."""
        monkeypatch.setenv("DEV_DIR", "false")

        result = get_state_file()
        assert result == Path.home() / ".config/aether/state.json"

    def test_get_config_file_dev_mode(self, temp_dir, monkeypatch):
        """Test config file path in dev mode."""
        monkeypatch.setenv("DEV_DIR", "true")
        monkeypatch.setattr("pathlib.Path.cwd", lambda: temp_dir)

        result = get_config_file()
        assert result == temp_dir / "aether.yaml"

    def test_get_config_file_production(self, monkeypatch):
        """Test config file path in production mode."""
        monkeypatch.setenv("DEV_DIR", "false")

        result = get_config_file()
        assert result == Path.home() / ".config/aether/aether.yaml"

    def test_scroll_exists_true(self, mock_scrolls_dir):
        """Test scroll_exists returns True when scroll file exists."""
        scroll_file = mock_scrolls_dir / "git.yaml"
        scroll_file.write_text("name: git\n")

        assert scroll_exists("git") is True

    def test_scroll_exists_false(self, mock_scrolls_dir):
        """Test scroll_exists returns False when scroll file doesn't exist."""
        assert scroll_exists("nonexistent") is False


class TestCommandExecution:
    """Test command execution functions."""

    @patch("subprocess.run")
    def test_run_command_success(self, mock_run):
        """Test successful command execution."""
        mock_run.return_value = Mock(returncode=0)

        result = run_command(["echo", "test"], "test command")
        assert result is True
        mock_run.assert_called_once_with(
            ["echo", "test"], capture_output=True, text=True, check=True
        )

    @patch("subprocess.run")
    def test_run_command_failure(self, mock_run):
        """Test failed command execution."""
        mock_run.side_effect = subprocess.CalledProcessError(
            1, ["false"], stderr="Command failed"
        )

        result = run_command(["false"], "fail command")
        assert result is False

    @patch("subprocess.run")
    def test_run_command_not_found(self, mock_run):
        """Test command not found."""
        mock_run.side_effect = FileNotFoundError()

        result = run_command(["nonexistent"], "missing command")
        assert result is False


class TestPackageInstallation:
    """Test package installation functions."""

    @patch("subprocess.run")
    def test_install_brew_formula_already_installed(self, mock_run):
        """Test installing brew formula when already installed."""
        # Mock successful check (package already installed)
        mock_run.return_value = Mock(returncode=0)

        result = install_package("git", InstallType.BREW_FORMULA, {})
        assert result is True

        # Should only check, not install
        mock_run.assert_called_once_with(
            ["brew", "list", "git"], capture_output=True, text=True
        )

    @patch("cli.run_command")
    @patch("subprocess.run")
    def test_install_brew_formula_new(self, mock_check, mock_install):
        """Test installing new brew formula."""
        # Mock check shows not installed
        mock_check.return_value = Mock(returncode=1)
        # Mock successful install
        mock_install.return_value = True

        result = install_package("node", InstallType.BREW_FORMULA, {})
        assert result is True

        mock_install.assert_called_once_with(
            ["brew", "install", "node"], "install node"
        )

    @patch("subprocess.run")
    def test_install_brew_cask_already_installed(self, mock_run):
        """Test installing brew cask when already installed."""
        mock_run.return_value = Mock(returncode=0)

        result = install_package("vscode", InstallType.BREW_CASK, {})
        assert result is True

        mock_run.assert_called_once_with(
            ["brew", "list", "--cask", "vscode"], capture_output=True, text=True
        )

    @patch("cli.run_command")
    @patch("subprocess.run")
    def test_install_brew_cask_new(self, mock_check, mock_install):
        """Test installing new brew cask."""
        mock_check.return_value = Mock(returncode=1)
        mock_install.return_value = True

        result = install_package("discord", InstallType.BREW_CASK, {})
        assert result is True

        mock_install.assert_called_once_with(
            ["brew", "install", "--cask", "discord"], "install discord"
        )

    def test_install_macstore_not_implemented(self):
        """Test Mac App Store installation returns False (not implemented)."""
        result = install_package("xcode", InstallType.MACSTORE, {})
        assert result is False

    def test_install_unsupported_type(self):
        """Test installing with unsupported type."""
        result = install_package("manual-app", "unsupported_type", {})
        assert result is False


class TestPackageUninstallation:
    """Test package uninstallation functions."""

    @patch("subprocess.run")
    def test_uninstall_brew_formula_not_installed(self, mock_run):
        """Test uninstalling brew formula when not installed."""
        mock_run.return_value = Mock(returncode=1)

        result = uninstall_package("git", InstallType.BREW_FORMULA)
        assert result is True

        mock_run.assert_called_once_with(
            ["brew", "list", "git"], capture_output=True, text=True
        )

    @patch("cli.run_command")
    @patch("subprocess.run")
    def test_uninstall_brew_formula_installed(self, mock_check, mock_uninstall):
        """Test uninstalling installed brew formula."""
        mock_check.return_value = Mock(returncode=0)
        mock_uninstall.return_value = True

        result = uninstall_package("node", InstallType.BREW_FORMULA)
        assert result is True

        mock_uninstall.assert_called_once_with(
            ["brew", "uninstall", "node"], "uninstall node"
        )

    @patch("subprocess.run")
    def test_uninstall_brew_cask_not_installed(self, mock_run):
        """Test uninstalling brew cask when not installed."""
        mock_run.return_value = Mock(returncode=1)

        result = uninstall_package("vscode", InstallType.BREW_CASK)
        assert result is True

        mock_run.assert_called_once_with(
            ["brew", "list", "--cask", "vscode"], capture_output=True, text=True
        )

    @patch("cli.run_command")
    @patch("subprocess.run")
    def test_uninstall_brew_cask_installed(self, mock_check, mock_uninstall):
        """Test uninstalling installed brew cask."""
        mock_check.return_value = Mock(returncode=0)
        mock_uninstall.return_value = True

        result = uninstall_package("discord", InstallType.BREW_CASK)
        assert result is True

        mock_uninstall.assert_called_once_with(
            ["brew", "uninstall", "--cask", "discord"], "uninstall discord"
        )

    def test_uninstall_macstore_not_implemented(self):
        """Test Mac App Store uninstallation returns False (not implemented)."""
        result = uninstall_package("xcode", InstallType.MACSTORE)
        assert result is False


class TestInitCommand:
    """Test the init command."""

    @patch("cli.bootstrap_state")
    @patch("cli.scroll_exists")
    def test_init_success(
        self,
        mock_scroll_exists,
        mock_bootstrap,
        runner,
        temp_dir,
        monkeypatch,
        sample_state_data,
    ):
        """Test successful init command."""
        # Setup environment
        monkeypatch.setenv("DEV_DIR", "true")
        monkeypatch.setattr("pathlib.Path.cwd", lambda: temp_dir)

        # Mock scroll existence
        mock_scroll_exists.side_effect = lambda name: name == "git"

        # Create state file with sample data
        state_file = temp_dir / "state.json"
        with open(state_file, "w") as f:
            json.dump(sample_state_data, f)

        result = runner.invoke(app, ["init"])

        assert result.exit_code == 0
        assert "✅ Initialization complete" in result.stdout

        # Check that config file was created
        config_file = temp_dir / "aether.yaml"
        assert config_file.exists()

        with open(config_file) as f:
            config = yaml.safe_load(f)

        assert "packages" in config
        assert (
            len(config["packages"]) == 2
        )  # git and visual-studio-code (xcode not managed)

    @patch("cli.bootstrap_state")
    def test_init_verbose_shows_missing_scrolls(
        self, mock_bootstrap, runner, temp_dir, monkeypatch, sample_state_data
    ):
        """Test init with verbose flag shows missing scrolls."""
        monkeypatch.setenv("DEV_DIR", "true")
        monkeypatch.setattr("pathlib.Path.cwd", lambda: temp_dir)

        # Create state file
        state_file = temp_dir / "state.json"
        with open(state_file, "w") as f:
            json.dump(sample_state_data, f)

        result = runner.invoke(app, ["init", "--verbose"])

        assert result.exit_code == 0
        assert "⚠️ Missing scroll files for:" in result.stdout

    @patch("cli.bootstrap_state")
    def test_init_config_exists_no_overwrite(
        self, mock_bootstrap, runner, temp_dir, monkeypatch, sample_state_data
    ):
        """Test init when config exists and user chooses not to overwrite."""
        monkeypatch.setenv("DEV_DIR", "true")
        monkeypatch.setattr("pathlib.Path.cwd", lambda: temp_dir)

        # Create existing config
        config_file = temp_dir / "aether.yaml"
        config_file.write_text("existing: config\n")

        # Create state file
        state_file = temp_dir / "state.json"
        with open(state_file, "w") as f:
            json.dump(sample_state_data, f)

        result = runner.invoke(app, ["init"], input="n\n")

        assert result.exit_code == 0
        assert "⚠️ Skipped creating aether.yaml" in result.stdout


class TestSyncCommand:
    """Test the sync command."""

    def test_sync_no_config_file(self, runner, temp_dir, monkeypatch):
        """Test sync command when config file doesn't exist."""
        monkeypatch.setenv("DEV_DIR", "true")
        monkeypatch.setattr("pathlib.Path.cwd", lambda: temp_dir)

        result = runner.invoke(app, ["sync"])

        assert result.exit_code == 1
        assert "aether.yaml not found" in result.stdout

    @patch("cli.bootstrap_state")
    @patch("cli.install_package")
    @patch("cli.scroll_exists")
    def test_sync_install_missing_packages(
        self,
        mock_scroll_exists,
        mock_install,
        mock_bootstrap,
        runner,
        temp_dir,
        monkeypatch,
    ):
        """Test sync installs missing packages."""
        monkeypatch.setenv("DEV_DIR", "true")
        monkeypatch.setattr("pathlib.Path.cwd", lambda: temp_dir)

        # Create config file
        config_data = {"packages": [{"name": "node", "prefer": "brew_formula"}]}
        config_file = temp_dir / "aether.yaml"
        with open(config_file, "w") as f:
            yaml.dump(config_data, f)

        # Create empty state file (no packages installed)
        state_file = temp_dir / "state.json"
        with open(state_file, "w") as f:
            json.dump({"apps": {}}, f)

        mock_scroll_exists.return_value = False
        mock_install.return_value = True

        result = runner.invoke(app, ["sync"])

        assert result.exit_code == 0
        assert "📦 Installing 1 packages:" in result.stdout
        assert "✅ Synchronization complete" in result.stdout

        mock_install.assert_called_once_with(
            "node", "brew_formula", {"name": "node", "prefer": "brew_formula"}
        )

    @patch("cli.bootstrap_state")
    @patch("cli.uninstall_package")
    def test_sync_uninstall_unwanted_packages(
        self, mock_uninstall, mock_bootstrap, runner, temp_dir, monkeypatch
    ):
        """Test sync uninstalls packages not in config."""
        monkeypatch.setenv("DEV_DIR", "true")
        monkeypatch.setattr("pathlib.Path.cwd", lambda: temp_dir)

        # Create empty config file
        config_data = {"packages": []}
        config_file = temp_dir / "aether.yaml"
        with open(config_file, "w") as f:
            yaml.dump(config_data, f)

        # Create state with managed package
        state_data = {
            "apps": {
                "unwanted-app": {
                    "install_type": "brew_formula",
                    "managed_by_aether": True,
                }
            }
        }
        state_file = temp_dir / "state.json"
        with open(state_file, "w") as f:
            json.dump(state_data, f)

        mock_uninstall.return_value = True

        result = runner.invoke(app, ["sync"])

        assert result.exit_code == 0
        assert "🗑️ Uninstalling 1 packages:" in result.stdout

        mock_uninstall.assert_called_once_with("unwanted-app", "brew_formula")

    @patch("cli.bootstrap_state")
    def test_sync_already_synchronized(
        self, mock_bootstrap, runner, temp_dir, monkeypatch
    ):
        """Test sync when system is already synchronized."""
        monkeypatch.setenv("DEV_DIR", "true")
        monkeypatch.setattr("pathlib.Path.cwd", lambda: temp_dir)

        # Create config with git
        config_data = {"packages": [{"name": "git"}]}
        config_file = temp_dir / "aether.yaml"
        with open(config_file, "w") as f:
            yaml.dump(config_data, f)

        # Create state with git already installed
        state_data = {
            "apps": {"git": {"install_type": "brew_formula", "managed_by_aether": True}}
        }
        state_file = temp_dir / "state.json"
        with open(state_file, "w") as f:
            json.dump(state_data, f)

        result = runner.invoke(app, ["sync"])

        assert result.exit_code == 0
        assert "✅ System is already synchronized with desired state" in result.stdout

    @patch("cli.bootstrap_state")
    @patch("cli.install_package")
    @patch("cli.scroll_exists")
    def test_sync_dry_run(
        self,
        mock_scroll_exists,
        mock_install,
        mock_bootstrap,
        runner,
        temp_dir,
        monkeypatch,
    ):
        """Test sync with dry-run flag."""
        monkeypatch.setenv("DEV_DIR", "true")
        monkeypatch.setattr("pathlib.Path.cwd", lambda: temp_dir)

        # Create config with new package
        config_data = {"packages": [{"name": "node"}]}
        config_file = temp_dir / "aether.yaml"
        with open(config_file, "w") as f:
            yaml.dump(config_data, f)

        # Create empty state
        state_file = temp_dir / "state.json"
        with open(state_file, "w") as f:
            json.dump({"apps": {}}, f)

        mock_scroll_exists.return_value = False

        result = runner.invoke(app, ["sync", "--dry-run"])

        assert result.exit_code == 0
        assert "📦 Would install 1 packages:" in result.stdout
        assert "[DRY RUN]" in result.stdout
        assert "💡 Remove --dry-run flag" in result.stdout

        # Should not actually install
        mock_install.assert_not_called()

    @patch("cli.bootstrap_state")
    @patch("cli.scroll_exists")
    def test_sync_verbose_shows_missing_scrolls(
        self, mock_scroll_exists, mock_bootstrap, runner, temp_dir, monkeypatch
    ):
        """Test sync with verbose flag shows missing scrolls."""
        monkeypatch.setenv("DEV_DIR", "true")
        monkeypatch.setattr("pathlib.Path.cwd", lambda: temp_dir)

        # Create config
        config_data = {"packages": [{"name": "node"}]}
        config_file = temp_dir / "aether.yaml"
        with open(config_file, "w") as f:
            yaml.dump(config_data, f)

        # Create state with node already installed
        state_data = {
            "apps": {
                "node": {"install_type": "brew_formula", "managed_by_aether": True}
            }
        }
        state_file = temp_dir / "state.json"
        with open(state_file, "w") as f:
            json.dump(state_data, f)

        mock_scroll_exists.return_value = False

        result = runner.invoke(app, ["sync", "--verbose"])

        assert result.exit_code == 0
        assert "⚠️ Missing scroll files for: node" in result.stdout


class TestValidateScrollCommand:
    """Test the validate-scroll command."""

    def test_validate_scroll_not_exists(self, runner, mock_scrolls_dir):
        """Test validating non-existent scroll."""
        result = runner.invoke(app, ["validate-scroll", "nonexistent"])

        assert result.exit_code == 1
        assert "❌ Scroll file does not exist" in result.stdout

    def test_validate_scroll_invalid(self, runner, mock_scrolls_dir):
        """Test validating invalid scroll."""
        scroll_file = mock_scrolls_dir / "invalid.yaml"
        scroll_file.write_text("invalid: yaml\n")

        result = runner.invoke(app, ["validate-scroll", "invalid"])

        assert result.exit_code == 1
        assert "❌ Scroll 'invalid' validation failed" in result.stdout

    def test_validate_scroll_valid(self, runner, mock_scrolls_dir):
        """Test validating valid scroll."""
        scroll_content = {
            "name": "git",
            "description": "Distributed version control system",
            "default": "brew_formula",
            "installs": [{"type": "brew_formula", "name": "git"}],
        }

        scroll_file = mock_scrolls_dir / "git.yaml"
        with open(scroll_file, "w") as f:
            yaml.dump(scroll_content, f)

        result = runner.invoke(app, ["validate-scroll", "git"])

        assert result.exit_code == 0
        assert "✅ Scroll 'git' is valid" in result.stdout


class TestCLIFlags:
    """Test CLI flags and options."""

    def test_init_help(self, runner):
        """Test init command help."""
        result = runner.invoke(app, ["init", "--help"])

        assert result.exit_code == 0
        assert "Initialize Aether by bootstrapping configuration" in result.stdout
        assert "--verbose" in result.stdout
        assert "-v" in result.stdout

    def test_sync_help(self, runner):
        """Test sync command help."""
        result = runner.invoke(app, ["sync", "--help"])

        assert result.exit_code == 0
        assert "Synchronize system to match desired state" in result.stdout
        assert "--verbose" in result.stdout
        assert "--dry-run" in result.stdout

    def test_validate_scroll_help(self, runner):
        """Test validate-scroll command help."""
        result = runner.invoke(app, ["validate-scroll", "--help"])

        assert result.exit_code == 0
        assert "Validate that a scroll exists and conforms" in result.stdout

    def test_main_help(self, runner):
        """Test main app help."""
        result = runner.invoke(app, ["--help"])

        assert result.exit_code == 0
        assert "Aether CLI - declarative macOS package manager" in result.stdout
        assert "init" in result.stdout
        assert "sync" in result.stdout
        assert "validate-scroll" in result.stdout

    def test_sync_verbose_flag(self, runner, temp_dir, monkeypatch):
        """Test sync with verbose flag."""
        monkeypatch.setenv("DEV_DIR", "true")
        monkeypatch.setattr("pathlib.Path.cwd", lambda: temp_dir)

        # Create minimal config to avoid missing file error
        config_file = temp_dir / "aether.yaml"
        config_file.write_text("packages: []\n")

        with patch("cli.bootstrap_state"):
            # Create empty state
            state_file = temp_dir / "state.json"
            with open(state_file, "w") as f:
                json.dump({"apps": {}}, f)

            result = runner.invoke(app, ["sync", "-v"])
            assert result.exit_code == 0

    def test_sync_dry_run_flag(self, runner, temp_dir, monkeypatch):
        """Test sync with dry-run flag."""
        monkeypatch.setenv("DEV_DIR", "true")
        monkeypatch.setattr("pathlib.Path.cwd", lambda: temp_dir)

        # Create minimal config
        config_file = temp_dir / "aether.yaml"
        config_file.write_text("packages: []\n")

        with patch("cli.bootstrap_state"):
            # Create empty state
            state_file = temp_dir / "state.json"
            with open(state_file, "w") as f:
                json.dump({"apps": {}}, f)

            result = runner.invoke(app, ["sync", "--dry-run"])
            assert result.exit_code == 0

    def test_init_verbose_flag(self, runner, temp_dir, monkeypatch):
        """Test init with verbose flag."""
        monkeypatch.setenv("DEV_DIR", "true")
        monkeypatch.setattr("pathlib.Path.cwd", lambda: temp_dir)

        with patch("cli.bootstrap_state"):
            # Create minimal state
            state_file = temp_dir / "state.json"
            with open(state_file, "w") as f:
                json.dump({"apps": {}}, f)

            result = runner.invoke(app, ["init", "-v"])
            assert result.exit_code == 0


class TestEdgeCases:
    """Test edge cases and error conditions."""

    @patch("cli.bootstrap_state")
    def test_sync_corrupted_state_file(
        self, mock_bootstrap, runner, temp_dir, monkeypatch
    ):
        """Test sync with corrupted state file."""
        monkeypatch.setenv("DEV_DIR", "true")
        monkeypatch.setattr("pathlib.Path.cwd", lambda: temp_dir)

        # Create config
        config_file = temp_dir / "aether.yaml"
        config_file.write_text("packages: []\n")

        # Create corrupted state file
        state_file = temp_dir / "state.json"
        state_file.write_text("invalid json")

        # Should handle the error gracefully (though this would raise in real scenario)
        # In this case, bootstrap_state should recreate the file
        with patch("builtins.open", side_effect=json.JSONDecodeError("test", "", 0)):
            result = runner.invoke(app, ["sync"])
            # The command should fail with a proper error, not crash
            assert result.exit_code != 0

    @patch("cli.bootstrap_state")
    def test_sync_corrupted_config_file(
        self, mock_bootstrap, runner, temp_dir, monkeypatch
    ):
        """Test sync with corrupted config file."""
        monkeypatch.setenv("DEV_DIR", "true")
        monkeypatch.setattr("pathlib.Path.cwd", lambda: temp_dir)

        # Create corrupted config
        config_file = temp_dir / "aether.yaml"
        config_file.write_text("invalid: yaml: content: [")

        # Create valid state
        state_file = temp_dir / "state.json"
        state_file.write_text('{"apps": {}}')

        result = runner.invoke(app, ["sync"])
        # Should fail with yaml parsing error
        assert result.exit_code != 0
