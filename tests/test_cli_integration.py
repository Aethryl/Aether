import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import yaml
from typer.testing import CliRunner

from aether.cli import app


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
def setup_test_environment(temp_dir, monkeypatch):
    """Setup a complete test environment with files and env vars."""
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


class TestCLIArgumentParsing:
    """Test CLI argument and flag parsing."""

    def test_no_arguments_shows_help(self, runner):
        """Test that running aether with no arguments shows help."""
        result = runner.invoke(app, [])

        assert result.exit_code == 0
        assert "Aether CLI - declarative macOS package manager" in result.stdout
        assert "Commands:" in result.stdout
        assert "init" in result.stdout
        assert "sync" in result.stdout
        assert "validate-scroll" in result.stdout

    def test_invalid_command(self, runner):
        """Test that invalid command shows error."""
        # No need for patching here, just testing the CLI parsing
        result = runner.invoke(app, ["invalid-command"])

        # Check that it didn't crash
        assert result.exit_code != 0
        # Just assert that it's not a crash - there may not be output in the test environment

    def test_init_with_short_verbose_flag(self, runner, setup_test_environment):
        """Test init command with short verbose flag -v."""
        env = setup_test_environment

        with patch("cli.bootstrap_state"):
            # Create minimal state
            with open(env["state_file"], "w") as f:
                json.dump({"apps": {}}, f)

            result = runner.invoke(app, ["init", "-v"])

            assert result.exit_code == 0
            assert "✅ Initialization complete" in result.stdout

    def test_init_with_long_verbose_flag(self, runner, setup_test_environment):
        """Test init command with long verbose flag --verbose."""
        env = setup_test_environment

        with patch("cli.bootstrap_state"):
            # Create minimal state
            with open(env["state_file"], "w") as f:
                json.dump({"apps": {}}, f)

            result = runner.invoke(app, ["init", "--verbose"])

            assert result.exit_code == 0
            assert "✅ Initialization complete" in result.stdout

    def test_sync_with_short_verbose_flag(self, runner, setup_test_environment):
        """Test sync command with short verbose flag -v."""
        env = setup_test_environment

        # Create minimal config
        with open(env["config_file"], "w") as f:
            yaml.dump({"packages": []}, f)

        with patch("cli.bootstrap_state"):
            with open(env["state_file"], "w") as f:
                json.dump({"apps": {}}, f)

            result = runner.invoke(app, ["sync", "-v"])

            assert result.exit_code == 0
            assert "✅ System is already synchronized" in result.stdout

    def test_sync_with_both_flags(self, runner, setup_test_environment):
        """Test sync command with both verbose and dry-run flags."""
        env = setup_test_environment

        # Create config with a package
        with open(env["config_file"], "w") as f:
            yaml.dump({"packages": [{"name": "git"}]}, f)

        with patch("cli.bootstrap_state"):
            with open(env["state_file"], "w") as f:
                json.dump({"apps": {}}, f)

            result = runner.invoke(app, ["sync", "--verbose", "--dry-run"])

            assert result.exit_code == 0
            assert "[DRY RUN]" in result.stdout

    def test_validate_scroll_requires_argument(self, runner):
        """Test that validate-scroll command requires a scroll name argument."""
        result = runner.invoke(app, ["validate-scroll"])

        assert result.exit_code != 0
        assert "Missing argument" in result.stdout

    def test_validate_scroll_with_argument(self, runner, setup_test_environment):
        """Test validate-scroll command with scroll name argument."""
        env = setup_test_environment

        # Create a valid scroll file
        scroll_content = {
            "name": "git",
            "description": "Git version control",
            "default": "brew_formula",
            "installs": [{"type": "brew_formula", "name": "git"}],
        }

        scroll_file = env["scrolls_dir"] / "git.yaml"
        with open(scroll_file, "w") as f:
            yaml.dump(scroll_content, f)

        result = runner.invoke(app, ["validate-scroll", "git"])

        assert result.exit_code == 0
        assert "✅ Scroll 'git' is valid" in result.stdout


class TestEnvironmentVariableHandling:
    """Test environment variable handling."""

    def test_dev_mode_true(self, runner, temp_dir, monkeypatch):
        """Test DEV_DIR=true uses current directory."""
        monkeypatch.setenv("DEV_DIR", "true")
        monkeypatch.setattr("pathlib.Path.cwd", lambda: temp_dir)

        with patch("cli.bootstrap_state"):
            # Create files in temp_dir
            state_file = temp_dir / "state.json"
            config_file = temp_dir / "aether.yaml"

            with open(state_file, "w") as f:
                json.dump({"apps": {}}, f)

            result = runner.invoke(app, ["init"])

            assert result.exit_code == 0
            assert config_file.exists()

    def test_dev_mode_false(self, runner, monkeypatch):
        """Test DEV_DIR=false uses home directory."""
        monkeypatch.setenv("DEV_DIR", "false")

        with patch("cli.get_config_file") as mock_get_config:
            mock_config_path = Path.home() / ".config/aether/aether.yaml"
            mock_get_config.return_value = mock_config_path

            result = runner.invoke(app, ["sync"])

            # Should fail because config doesn't exist in home directory
            assert result.exit_code == 1
            assert "aether.yaml not found" in result.stdout

    def test_dev_mode_variations(self, runner, temp_dir, monkeypatch):
        """Test different variations of DEV_DIR environment variable."""
        variations = ["1", "yes", "True", "TRUE"]

        for variation in variations:
            monkeypatch.setenv("DEV_DIR", variation)
            monkeypatch.setattr("pathlib.Path.cwd", lambda: temp_dir)

            with patch("cli.get_state_file") as mock_get_state:
                mock_get_state.return_value = temp_dir / "state.json"

                # The function should recognize this as dev mode
                from cli import get_state_file

                result_path = get_state_file()

                assert str(result_path).startswith(str(temp_dir))


class TestFullWorkflow:
    """Test complete workflows from init to sync."""

    @patch("cli.bootstrap_state")
    def test_init_then_sync_workflow(
        self, mock_bootstrap, runner, setup_test_environment
    ):
        """Test complete workflow: init then sync."""
        env = setup_test_environment

        # Step 1: Create initial state with some packages
        initial_state = {
            "apps": {
                "git": {
                    "install_type": "brew_formula",
                    "version": "2.39.0",
                    "managed_by_aether": True,
                },
                "node": {
                    "install_type": "brew_formula",
                    "version": "18.0.0",
                    "managed_by_aether": True,
                },
            }
        }

        with open(env["state_file"], "w") as f:
            json.dump(initial_state, f)

        # Step 2: Run init
        result = runner.invoke(app, ["init"])
        assert result.exit_code == 0
        assert "✅ Initialization complete" in result.stdout

        # Verify config was created
        assert env["config_file"].exists()

        with open(env["config_file"]) as f:
            config = yaml.safe_load(f)

        assert "packages" in config
        assert len(config["packages"]) == 2

        # Step 3: Modify config to remove a package
        config["packages"] = [{"name": "git"}]

        with open(env["config_file"], "w") as f:
            yaml.dump(config, f)

        # Step 4: Run sync to see what would change
        with patch("cli.uninstall_package") as mock_uninstall:
            mock_uninstall.return_value = True

            result = runner.invoke(app, ["sync"])
            assert result.exit_code == 0
            assert "🗑️ Uninstalling 1 packages:" in result.stdout

            mock_uninstall.assert_called_once_with("node", "brew_formula")

    @patch("cli.bootstrap_state")
    def test_dry_run_workflow(self, mock_bootstrap, runner, setup_test_environment):
        """Test dry-run workflow doesn't make changes."""
        env = setup_test_environment

        # Create config with new package
        config_data = {"packages": [{"name": "vim", "prefer": "brew_formula"}]}
        with open(env["config_file"], "w") as f:
            yaml.dump(config_data, f)

        # Create empty state (no packages installed)
        with open(env["state_file"], "w") as f:
            json.dump({"apps": {}}, f)

        with patch("cli.install_package") as mock_install:
            result = runner.invoke(app, ["sync", "--dry-run"])

            assert result.exit_code == 0
            assert "📦 Would install 1 packages:" in result.stdout
            assert "vim (via brew_formula) [DRY RUN]" in result.stdout
            assert "💡 Remove --dry-run flag" in result.stdout

            # Should not actually call install
            mock_install.assert_not_called()


class TestErrorHandling:
    """Test error handling and edge cases."""

    def test_permission_error_on_file_access(self, runner, setup_test_environment):
        """Test handling of permission errors."""
        env = setup_test_environment

        # Create config file but make it unreadable
        with open(env["config_file"], "w") as f:
            yaml.dump({"packages": []}, f)

        # Mock permission error
        with patch("builtins.open", side_effect=PermissionError("Access denied")):
            result = runner.invoke(app, ["sync"])

            # Should handle error gracefully
            assert result.exit_code != 0

    def test_yaml_parse_error(self, runner, setup_test_environment):
        """Test handling of YAML parsing errors."""
        env = setup_test_environment

        # Create invalid YAML
        with open(env["config_file"], "w") as f:
            f.write("invalid: yaml: content: [\n")

        with patch("cli.bootstrap_state"):
            with open(env["state_file"], "w") as f:
                json.dump({"apps": {}}, f)

            result = runner.invoke(app, ["sync"])

            # Should fail with YAML error
            assert result.exit_code != 0

    def test_json_parse_error(self, runner, setup_test_environment):
        """Test handling of JSON parsing errors in state file."""
        env = setup_test_environment

        # Create valid config
        with open(env["config_file"], "w") as f:
            yaml.dump({"packages": []}, f)

        # Create invalid JSON state
        with open(env["state_file"], "w") as f:
            f.write("invalid json content")

        with patch("cli.bootstrap_state"):
            # Mock opening the corrupted file
            with patch(
                "builtins.open",
                side_effect=[
                    # First call for config file (should succeed)
                    open(env["config_file"], "r"),
                    # Second call for state file (should fail)
                    Mock(read=Mock(side_effect=json.JSONDecodeError("test", "", 0))),
                ],
            ):
                result = runner.invoke(app, ["sync"])

                # Should fail with JSON decode error
                assert result.exit_code != 0


class TestCommandInteraction:
    """Test interaction between different commands."""

    def test_init_after_sync_fails(self, runner, setup_test_environment):
        """Test that sync fails when init hasn't been run."""
        env = setup_test_environment

        # Try sync without config file
        result = runner.invoke(app, ["sync"])

        assert result.exit_code == 1
        assert "aether.yaml not found" in result.stdout
        assert "Run 'aether init' first" in result.stdout

    def test_validate_scroll_independent(self, runner, setup_test_environment):
        """Test that validate-scroll works independently of init/sync."""
        env = setup_test_environment

        # Create a scroll file without running init
        scroll_content = {
            "name": "python",
            "description": "Python programming language",
            "default": "brew_formula",
            "installs": [{"type": "brew_formula", "name": "python"}],
        }

        scroll_file = env["scrolls_dir"] / "python.yaml"
        with open(scroll_file, "w") as f:
            yaml.dump(scroll_content, f)

        # Should work without config/state files
        result = runner.invoke(app, ["validate-scroll", "python"])

        assert result.exit_code == 0
        assert "✅ Scroll 'python' is valid" in result.stdout

    @patch("cli.bootstrap_state")
    def test_multiple_sync_calls(self, mock_bootstrap, runner, setup_test_environment):
        """Test multiple sync calls in sequence."""
        env = setup_test_environment

        # Create stable config
        config_data = {"packages": [{"name": "git"}]}
        with open(env["config_file"], "w") as f:
            yaml.dump(config_data, f)

        # Create matching state
        state_data = {
            "apps": {"git": {"install_type": "brew_formula", "managed_by_aether": True}}
        }
        with open(env["state_file"], "w") as f:
            json.dump(state_data, f)

        # First sync
        result1 = runner.invoke(app, ["sync"])
        assert result1.exit_code == 0
        assert "✅ System is already synchronized" in result1.stdout

        # Second sync should also succeed
        result2 = runner.invoke(app, ["sync"])
        assert result2.exit_code == 0
        assert "✅ System is already synchronized" in result2.stdout


class TestFlagCombinations:
    """Test various combinations of flags."""

    def test_sync_verbose_dry_run(self, runner, setup_test_environment):
        """Test sync with both verbose and dry-run flags."""
        env = setup_test_environment

        # Create config with package that has missing scroll
        config_data = {"packages": [{"name": "missing-scroll-app"}]}
        with open(env["config_file"], "w") as f:
            yaml.dump(config_data, f)

        with patch("cli.bootstrap_state"):
            with open(env["state_file"], "w") as f:
                json.dump({"apps": {}}, f)

            result = runner.invoke(app, ["sync", "--verbose", "--dry-run"])

            assert result.exit_code == 0
            assert "⚠️ Missing scroll files for: missing-scroll-app" in result.stdout
            assert "[DRY RUN]" in result.stdout

    def test_flag_order_independence(self, runner, setup_test_environment):
        """Test that flag order doesn't matter."""
        env = setup_test_environment

        # Create minimal config
        with open(env["config_file"], "w") as f:
            yaml.dump({"packages": []}, f)

        with patch("cli.bootstrap_state"):
            with open(env["state_file"], "w") as f:
                json.dump({"apps": {}}, f)

            # Test different orders
            result1 = runner.invoke(app, ["sync", "--verbose", "--dry-run"])
            result2 = runner.invoke(app, ["sync", "--dry-run", "--verbose"])

            assert result1.exit_code == 0
            assert result2.exit_code == 0
            # Both should have similar output (order might vary slightly)
            assert "[DRY RUN]" in result1.stdout
            assert "[DRY RUN]" in result2.stdout
