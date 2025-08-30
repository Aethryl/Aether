import json
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import yaml
from typer.testing import CliRunner

from aether.cli import app
from aether.schemas.state_schema import InstallType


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
def mock_environment(temp_dir, monkeypatch):
    """Setup complete mocked environment."""
    monkeypatch.setenv("DEV_DIR", "true")
    monkeypatch.setattr("pathlib.Path.cwd", lambda: temp_dir)

    # Create scrolls directory
    scrolls_dir = temp_dir / "scrolls"
    scrolls_dir.mkdir()
    monkeypatch.setattr("cli.SCROLLS_DIR", scrolls_dir)

    return {
        "temp_dir": temp_dir,
        "scrolls_dir": scrolls_dir,
        "state_file": temp_dir / "state.json",
        "config_file": temp_dir / "aether.yaml",
    }


class TestBrewCommandMocking:
    """Test mocking of brew commands."""

    @patch("subprocess.run")
    def test_install_brew_formula_success(self, mock_run):
        """Test successful brew formula installation."""
        from cli import install_package

        # Mock check returns 1 (not installed)
        # Mock install returns success
        mock_run.side_effect = [
            Mock(returncode=1),  # Check if installed
            Mock(returncode=0),  # Install command
        ]

        with patch("cli.run_command", return_value=True) as mock_run_cmd:
            result = install_package("node", InstallType.BREW_FORMULA, {})

            assert result is True
            mock_run_cmd.assert_called_once_with(
                ["brew", "install", "node"], "install node"
            )

    @patch("subprocess.run")
    def test_install_brew_cask_already_installed(self, mock_run):
        """Test brew cask installation when already installed."""
        from cli import install_package

        # Mock check returns 0 (already installed)
        mock_run.return_value = Mock(returncode=0)

        result = install_package("visual-studio-code", InstallType.BREW_CASK, {})

        assert result is True
        mock_run.assert_called_once_with(
            ["brew", "list", "--cask", "visual-studio-code"],
            capture_output=True,
            text=True,
        )

    @patch("subprocess.run")
    def test_uninstall_brew_formula_not_installed(self, mock_run):
        """Test brew formula uninstallation when not installed."""
        from cli import uninstall_package

        # Mock check returns 1 (not installed)
        mock_run.return_value = Mock(returncode=1)

        result = uninstall_package("node", InstallType.BREW_FORMULA)

        assert result is True
        mock_run.assert_called_once_with(
            ["brew", "list", "node"], capture_output=True, text=True
        )

    @patch("subprocess.run")
    def test_brew_command_failure(self, mock_run):
        """Test brew command failure handling."""
        from cli import run_command

        mock_run.side_effect = subprocess.CalledProcessError(
            1, ["brew", "install", "nonexistent"], stderr="Error: No such package"
        )

        result = run_command(["brew", "install", "nonexistent"], "install nonexistent")

        assert result is False

    @patch("subprocess.run")
    def test_brew_not_found(self, mock_run):
        """Test handling when brew command is not found."""
        from cli import run_command

        mock_run.side_effect = FileNotFoundError()

        result = run_command(["brew", "install", "something"], "install something")

        assert result is False


class TestScrollValidationMocking:
    """Test scroll validation with various scenarios."""

    def test_validate_valid_brew_formula_scroll(self, runner, mock_environment):
        """Test validating a valid brew formula scroll."""
        env = mock_environment

        scroll_content = {
            "name": "git",
            "description": "Distributed version control system",
            "default": "brew_formula",
            "installs": [{"type": "brew_formula", "name": "git"}],
        }

        scroll_file = env["scrolls_dir"] / "git.yaml"
        with open(scroll_file, "w") as f:
            yaml.dump(scroll_content, f)

        result = runner.invoke(app, ["validate-scroll", "git"])

        assert result.exit_code == 0
        assert "✅ Scroll 'git' is valid" in result.stdout

    def test_validate_valid_brew_cask_scroll(self, runner, mock_environment):
        """Test validating a valid brew cask scroll."""
        env = mock_environment

        scroll_content = {
            "name": "visual-studio-code",
            "description": "Code editor",
            "default": "brew_cask",
            "installs": [{"type": "brew_cask", "name": "visual-studio-code"}],
        }

        scroll_file = env["scrolls_dir"] / "visual-studio-code.yaml"
        with open(scroll_file, "w") as f:
            yaml.dump(scroll_content, f)

        result = runner.invoke(app, ["validate-scroll", "visual-studio-code"])

        assert result.exit_code == 0
        assert "✅ Scroll 'visual-studio-code' is valid" in result.stdout

    def test_validate_valid_macstore_scroll(self, runner, mock_environment):
        """Test validating a valid Mac App Store scroll."""
        env = mock_environment

        scroll_content = {
            "name": "xcode",
            "description": "Apple's IDE",
            "default": "macstore",
            "installs": [{"type": "macstore", "app_id": 497799835}],
        }

        scroll_file = env["scrolls_dir"] / "xcode.yaml"
        with open(scroll_file, "w") as f:
            yaml.dump(scroll_content, f)

        result = runner.invoke(app, ["validate-scroll", "xcode"])

        assert result.exit_code == 0
        assert "✅ Scroll 'xcode' is valid" in result.stdout

    def test_validate_valid_dmg_scroll(self, runner, mock_environment):
        """Test validating a valid DMG scroll."""
        env = mock_environment

        scroll_content = {
            "name": "firefox",
            "description": "Web browser",
            "default": "dmg",
            "installs": [
                {
                    "type": "dmg",
                    "url": "https://download.mozilla.org/firefox.dmg",
                    "app": "Firefox.app",
                }
            ],
        }

        scroll_file = env["scrolls_dir"] / "firefox.yaml"
        with open(scroll_file, "w") as f:
            yaml.dump(scroll_content, f)

        result = runner.invoke(app, ["validate-scroll", "firefox"])

        assert result.exit_code == 0
        assert "✅ Scroll 'firefox' is valid" in result.stdout

    def test_validate_scroll_missing_required_field(self, runner, mock_environment):
        """Test validating scroll missing required field."""
        env = mock_environment

        scroll_content = {
            "description": "Missing name field",
            "default": "brew_formula",
            "installs": [],
        }

        scroll_file = env["scrolls_dir"] / "invalid.yaml"
        with open(scroll_file, "w") as f:
            yaml.dump(scroll_content, f)

        result = runner.invoke(app, ["validate-scroll", "invalid"])

        assert result.exit_code == 1
        assert "❌ Scroll 'invalid' validation failed" in result.stdout

    def test_validate_scroll_invalid_install_type(self, runner, mock_environment):
        """Test validating scroll with invalid install type."""
        env = mock_environment

        scroll_content = {
            "name": "invalid",
            "default": "invalid_type",
            "installs": [{"type": "invalid_type", "name": "something"}],
        }

        scroll_file = env["scrolls_dir"] / "invalid.yaml"
        with open(scroll_file, "w") as f:
            yaml.dump(scroll_content, f)

        result = runner.invoke(app, ["validate-scroll", "invalid"])

        assert result.exit_code == 1
        assert "validation failed" in result.stdout

    def test_validate_scroll_multiple_install_methods(self, runner, mock_environment):
        """Test validating scroll with multiple install methods."""
        env = mock_environment

        scroll_content = {
            "name": "python",
            "description": "Python programming language",
            "default": "brew_formula",
            "installs": [
                {"type": "brew_formula", "name": "python"},
                {"type": "brew_cask", "name": "python"},
                {"type": "macstore", "app_id": 123456789},
            ],
        }

        scroll_file = env["scrolls_dir"] / "python.yaml"
        with open(scroll_file, "w") as f:
            yaml.dump(scroll_content, f)

        result = runner.invoke(app, ["validate-scroll", "python"])

        assert result.exit_code == 0
        assert "✅ Scroll 'python' is valid" in result.stdout


class TestStateBootstrapMocking:
    """Test state bootstrap functionality with mocking."""

    @patch("cli.bootstrap_state")
    def test_init_calls_bootstrap_state(self, mock_bootstrap, runner, mock_environment):
        """Test that init command calls bootstrap_state."""
        env = mock_environment

        # Create minimal state after bootstrap
        with open(env["state_file"], "w") as f:
            json.dump({"apps": {}}, f)

        result = runner.invoke(app, ["init"])

        assert result.exit_code == 0
        mock_bootstrap.assert_called_once()

    @patch("cli.bootstrap_state")
    def test_sync_calls_bootstrap_state(self, mock_bootstrap, runner, mock_environment):
        """Test that sync command calls bootstrap_state."""
        env = mock_environment

        # Create config file
        with open(env["config_file"], "w") as f:
            yaml.dump({"packages": []}, f)

        # Create state file after bootstrap
        with open(env["state_file"], "w") as f:
            json.dump({"apps": {}}, f)

        result = runner.invoke(app, ["sync"])

        assert result.exit_code == 0
        mock_bootstrap.assert_called_once()

    @patch("cli.bootstrap_state")
    def test_bootstrap_state_removes_existing_state(
        self, mock_bootstrap, runner, mock_environment
    ):
        """Test that bootstrap removes existing state file."""
        env = mock_environment

        # Create existing state file
        with open(env["state_file"], "w") as f:
            json.dump({"apps": {"old": "data"}}, f)

        # Mock bootstrap to create new state
        def mock_bootstrap_side_effect():
            with open(env["state_file"], "w") as f:
                json.dump({"apps": {"new": "data"}}, f)

        mock_bootstrap.side_effect = mock_bootstrap_side_effect

        result = runner.invoke(app, ["init"])

        assert result.exit_code == 0
        mock_bootstrap.assert_called_once()

        # Verify state file was recreated
        with open(env["state_file"]) as f:
            state = json.load(f)

        assert "old" not in state["apps"]
        assert "new" in state["apps"]


class TestPackageManagementMocking:
    """Test package management with comprehensive mocking."""

    @patch("cli.install_package")
    @patch("cli.bootstrap_state")
    def test_sync_install_package_success(
        self, mock_bootstrap, mock_install, runner, mock_environment
    ):
        """Test sync successfully installs packages."""
        env = mock_environment

        # Setup config with package to install
        config_data = {"packages": [{"name": "vim", "prefer": "brew_formula"}]}
        with open(env["config_file"], "w") as f:
            yaml.dump(config_data, f)

        # Setup empty state (package not installed)
        with open(env["state_file"], "w") as f:
            json.dump({"apps": {}}, f)

        # Mock successful installation
        mock_install.return_value = True

        result = runner.invoke(app, ["sync"])

        assert result.exit_code == 0
        assert "📦 Installing 1 packages:" in result.stdout
        assert "✅ Successfully installed vim" in result.stdout

        mock_install.assert_called_once_with(
            "vim", "brew_formula", {"name": "vim", "prefer": "brew_formula"}
        )

    @patch("cli.install_package")
    @patch("cli.bootstrap_state")
    def test_sync_install_package_failure(
        self, mock_bootstrap, mock_install, runner, mock_environment
    ):
        """Test sync handles package installation failure."""
        env = mock_environment

        # Setup config
        config_data = {"packages": [{"name": "nonexistent"}]}
        with open(env["config_file"], "w") as f:
            yaml.dump(config_data, f)

        # Setup empty state
        with open(env["state_file"], "w") as f:
            json.dump({"apps": {}}, f)

        # Mock failed installation
        mock_install.return_value = False

        result = runner.invoke(app, ["sync"])

        assert result.exit_code == 0  # Command succeeds but installation fails
        assert "❌ Failed to install nonexistent" in result.stdout
        assert "Installation complete: 0/1 successful" in result.stdout

    @patch("cli.uninstall_package")
    @patch("cli.bootstrap_state")
    def test_sync_uninstall_package_success(
        self, mock_bootstrap, mock_uninstall, runner, mock_environment
    ):
        """Test sync successfully uninstalls packages."""
        env = mock_environment

        # Setup empty config (no packages desired)
        with open(env["config_file"], "w") as f:
            yaml.dump({"packages": []}, f)

        # Setup state with managed package to uninstall
        state_data = {
            "apps": {
                "unwanted": {"install_type": "brew_formula", "managed_by_aether": True}
            }
        }
        with open(env["state_file"], "w") as f:
            json.dump(state_data, f)

        # Mock successful uninstallation
        mock_uninstall.return_value = True

        result = runner.invoke(app, ["sync"])

        assert result.exit_code == 0
        assert "🗑️ Uninstalling 1 packages:" in result.stdout
        assert "✅ Successfully uninstalled unwanted" in result.stdout

        mock_uninstall.assert_called_once_with("unwanted", "brew_formula")

    @patch("cli.uninstall_package")
    @patch("cli.bootstrap_state")
    def test_sync_uninstall_package_failure(
        self, mock_bootstrap, mock_uninstall, runner, mock_environment
    ):
        """Test sync handles package uninstallation failure."""
        env = mock_environment

        # Setup empty config
        with open(env["config_file"], "w") as f:
            yaml.dump({"packages": []}, f)

        # Setup state with package to uninstall
        state_data = {
            "apps": {
                "problematic": {"install_type": "brew_cask", "managed_by_aether": True}
            }
        }
        with open(env["state_file"], "w") as f:
            json.dump(state_data, f)

        # Mock failed uninstallation
        mock_uninstall.return_value = False

        result = runner.invoke(app, ["sync"])

        assert result.exit_code == 0
        assert "❌ Failed to uninstall problematic" in result.stdout
        assert "Uninstallation complete: 0/1 successful" in result.stdout


class TestErrorScenarioMocking:
    """Test error scenarios with comprehensive mocking."""

    @patch("builtins.open")
    def test_file_permission_error(self, mock_open, runner, mock_environment):
        """Test handling of file permission errors."""
        env = mock_environment

        # Mock permission error when opening config file
        mock_open.side_effect = PermissionError("Permission denied")

        result = runner.invoke(app, ["sync"])

        assert result.exit_code != 0

    @patch("yaml.safe_load")
    def test_yaml_parse_error(self, mock_yaml_load, runner, mock_environment):
        """Test handling of YAML parsing errors."""
        env = mock_environment

        # Create config file
        with open(env["config_file"], "w") as f:
            f.write("valid file content")

        # Mock YAML parsing error
        mock_yaml_load.side_effect = yaml.YAMLError("Invalid YAML")

        with patch("cli.bootstrap_state"):
            result = runner.invoke(app, ["sync"])

            assert result.exit_code != 0

    @patch("json.load")
    def test_json_parse_error(self, mock_json_load, runner, mock_environment):
        """Test handling of JSON parsing errors."""
        env = mock_environment

        # Create valid config
        with open(env["config_file"], "w") as f:
            yaml.dump({"packages": []}, f)

        # Mock JSON parsing error for state file
        mock_json_load.side_effect = json.JSONDecodeError("Invalid JSON", "", 0)

        with patch("cli.bootstrap_state"):
            result = runner.invoke(app, ["sync"])

            assert result.exit_code != 0

    def test_invalid_install_type_handling(self):
        """Test handling of invalid install types."""
        from cli import install_package, uninstall_package

        # Test install with invalid type
        result = install_package("test", "invalid_type", {})
        assert result is False

        # Test uninstall with invalid type
        result = uninstall_package("test", "invalid_type")
        assert result is False

    def test_macstore_not_implemented(self):
        """Test Mac App Store installation not implemented."""
        from cli import install_package, uninstall_package

        # Test install
        result = install_package("xcode", InstallType.MACSTORE, {})
        assert result is False

        # Test uninstall
        result = uninstall_package("xcode", InstallType.MACSTORE)
        assert result is False
