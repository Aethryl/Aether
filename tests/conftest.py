import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import yaml
from typer.testing import CliRunner

from aether.constants import (
    CONFIG_FILE_NAME,
    SCROLLS_DIR_NAME,
    STATE_FILE_NAME,
    YAML_EXTENSION,
    InstallType,
)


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
def mock_dev_environment(temp_dir, monkeypatch):
    """Setup a complete test environment in dev mode."""
    monkeypatch.setenv("DEV_DIR", "true")
    monkeypatch.setattr("pathlib.Path.cwd", lambda: temp_dir)

    # Create scrolls directory
    scrolls_dir = temp_dir / SCROLLS_DIR_NAME
    scrolls_dir.mkdir()
    monkeypatch.setattr("aether.cli.get_scrolls_directory", lambda: scrolls_dir)

    return {
        "temp_dir": temp_dir,
        "scrolls_dir": scrolls_dir,
        "state_file": temp_dir / STATE_FILE_NAME,
        "config_file": temp_dir / CONFIG_FILE_NAME,
    }


@pytest.fixture
def sample_state_data():
    """Sample state data for testing."""
    return {
        "apps": {
            "git": {
                "install_type": InstallType.BREW_FORMULA,
                "version": "2.39.0",
                "managed_by_aether": True,
            },
            "visual-studio-code": {
                "install_type": InstallType.BREW_CASK,
                "version": "1.75.0",
                "managed_by_aether": True,
            },
            "xcode": {
                "install_type": InstallType.MACSTORE,
                "id": "497799835",
                "managed_by_aether": False,
            },
            "unmanaged-app": {
                "install_type": "manual",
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
            {"name": "python", "prefer": "brew_cask"},
        ]
    }


@pytest.fixture
def valid_scroll_samples():
    """Collection of valid scroll samples for different install types."""
    return {
        "brew_formula": {
            "name": "git",
            "description": "Distributed version control system",
            "default": "brew_formula",
            "installs": [{"type": "brew_formula", "name": "git"}],
        },
        "brew_cask": {
            "name": "visual-studio-code",
            "description": "Code editor by Microsoft",
            "default": "brew_cask",
            "installs": [{"type": "brew_cask", "name": "visual-studio-code"}],
        },
        "macstore": {
            "name": "xcode",
            "description": "Apple's integrated development environment",
            "default": "macstore",
            "installs": [{"type": "macstore", "app_id": 497799835}],
        },
        "dmg": {
            "name": "firefox",
            "description": "Mozilla Firefox web browser",
            "default": "dmg",
            "installs": [
                {
                    "type": "dmg",
                    "url": "https://download.mozilla.org/pub/firefox/releases/latest/mac/en-US/Firefox.dmg",
                    "app": "Firefox.app",
                }
            ],
        },
        "multiple_methods": {
            "name": "python",
            "description": "Python programming language",
            "default": "brew_formula",
            "installs": [
                {"type": "brew_formula", "name": "python"},
                {"type": "brew_cask", "name": "python"},
                {"type": "macstore", "app_id": 123456789},
            ],
        },
    }


@pytest.fixture
def invalid_scroll_samples():
    """Collection of invalid scroll samples for testing validation."""
    return {
        "missing_name": {
            "description": "Missing name field",
            "default": "brew_formula",
            "installs": [{"type": "brew_formula", "name": "something"}],
        },
        "invalid_default": {
            "name": "invalid-default",
            "default": "invalid_type",
            "installs": [{"type": "brew_formula", "name": "something"}],
        },
        "empty_installs": {
            "name": "empty-installs",
            "default": "brew_formula",
            "installs": [],
        },
        "invalid_install_type": {
            "name": "invalid-install-type",
            "default": "brew_formula",
            "installs": [{"type": "invalid_type", "name": "something"}],
        },
        "missing_brew_name": {
            "name": "missing-brew-name",
            "default": "brew_formula",
            "installs": [{"type": "brew_formula"}],
        },
        "missing_macstore_app_id": {
            "name": "missing-app-id",
            "default": "macstore",
            "installs": [{"type": "macstore"}],
        },
        "invalid_url": {
            "name": "invalid-url",
            "default": "dmg",
            "installs": [{"type": "dmg", "url": "not-a-url", "app": "Something.app"}],
        },
    }


@pytest.fixture
def mock_subprocess_success():
    """Mock successful subprocess calls."""
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = Mock(returncode=0, stdout="", stderr="")
        yield mock_run


@pytest.fixture
def mock_subprocess_failure():
    """Mock failed subprocess calls."""
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = Mock(returncode=1, stdout="", stderr="Command failed")
        yield mock_run


@pytest.fixture
def patch_cli_tools():
    """Create a context manager for patching all CLI tools consistently.

    This fixture provides a context manager that patches all the CLI tools
    needed for testing, ensuring consistent behavior across tests.

    Usage:
        with patch_cli_tools():
            result = runner.invoke(app, ["command"])
    """

    def _patch_cli_tools():
        patches = []

        # Bootstrap state patch
        bootstrap_patch = patch("aether.cli.bootstrap_state")
        mock_bootstrap = bootstrap_patch.start()

        def create_minimal_state(overwrite=False):
            """Create a minimal state file for testing."""
            from aether.cli import get_state_file

            # Get the state file path
            state_file = get_state_file()

            # Create parent directories if they don't exist
            state_file.parent.mkdir(parents=True, exist_ok=True)

            # Don't overwrite existing state files unless explicitly requested
            if overwrite or not state_file.exists():
                # Create a sample state file with common test data
                state_data = {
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

                with open(state_file, "w") as f:
                    json.dump(state_data, f)

            return True

        mock_bootstrap.side_effect = create_minimal_state
        patches.append(bootstrap_patch)

        # Patch scroll_exists to return True by default
        scroll_exists_patch = patch("aether.cli.scroll_exists", return_value=True)
        scroll_exists_patch.start()
        patches.append(scroll_exists_patch)

        # Patch package installation functions
        install_patch = patch("aether.cli.install_package", return_value=True)
        install_patch.start()
        patches.append(install_patch)

        uninstall_patch = patch("aether.cli.uninstall_package", return_value=True)
        uninstall_patch.start()
        patches.append(uninstall_patch)

        # Return a cleanup function
        class PatchContext:
            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc_val, exc_tb):
                for p in reversed(patches):
                    p.stop()

        return PatchContext()

    return _patch_cli_tools


@pytest.fixture(autouse=True)
def mock_bootstrap_state():
    """Mock the bootstrap_state function.

    This is an autouse fixture that runs for all tests to ensure
    bootstrap_state is properly mocked everywhere it's used.
    """
    with patch("aether.cli.bootstrap_state") as mock_bootstrap:

        def create_minimal_state(overwrite=False):
            """Create a minimal state file for testing."""
            from aether.cli import get_state_file

            # Get the state file path
            state_file = get_state_file()

            # Create parent directories if they don't exist
            state_file.parent.mkdir(parents=True, exist_ok=True)

            # Don't overwrite existing state files unless explicitly requested
            if overwrite or not state_file.exists():
                # Create a sample state file with common test data
                state_data = {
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

                with open(state_file, "w") as f:
                    json.dump(state_data, f)

            return True

        # Set the side effect to create a state file
        mock_bootstrap.side_effect = create_minimal_state
        yield mock_bootstrap


@pytest.fixture
def mock_install_package():
    """Mock the install_package function."""
    with patch("aether.cli.install_package") as mock_install:
        mock_install.return_value = True
        yield mock_install


@pytest.fixture
def mock_uninstall_package():
    """Mock the uninstall_package function."""
    with patch("aether.cli.uninstall_package") as mock_uninstall:
        mock_uninstall.return_value = True
        yield mock_uninstall


@pytest.fixture
def setup_complete_test_scenario(
    mock_dev_environment, sample_state_data, sample_config_data
):
    """Setup a complete test scenario with state and config files."""
    env = mock_dev_environment

    # Create state file
    with open(env["state_file"], "w") as f:
        json.dump(sample_state_data, f)

    # Create config file
    with open(env["config_file"], "w") as f:
        yaml.dump(sample_config_data, f)

    return env


@pytest.fixture
def create_scroll_file():
    """Factory fixture to create scroll files."""

    def _create_scroll_file(scrolls_dir, name, content):
        scroll_file = scrolls_dir / f"{name}{YAML_EXTENSION}"
        with open(scroll_file, "w") as f:
            yaml.dump(content, f)
        return scroll_file

    return _create_scroll_file


# Pytest configuration
def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line("markers", "unit: mark test as a unit test")
    config.addinivalue_line("markers", "integration: mark test as an integration test")
    config.addinivalue_line("markers", "cli: mark test as a CLI test")
    config.addinivalue_line("markers", "slow: mark test as slow running")


# Custom assertions for CLI testing
def assert_command_success(result):
    """Assert that a CLI command succeeded."""
    assert result.exit_code == 0, f"Command failed with output: {result.stdout}"


def assert_command_failure(result, expected_message=None):
    """Assert that a CLI command failed."""
    assert result.exit_code != 0, (
        f"Command should have failed but succeeded: {result.stdout}"
    )
    if expected_message:
        assert expected_message in result.stdout, (
            f"Expected message '{expected_message}' not found in: {result.stdout}"
        )


@pytest.fixture
def ensure_test_environment(
    temp_dir, monkeypatch, mock_bootstrap_state, mock_subprocess_success
):
    """
    Setup a complete test environment with all necessary files for testing.

    This creates:
    - State file
    - Config file
    - Mock scroll files
    - Environment variables
    - Directory structure

    Returns a dict with paths and configuration.
    """
    # Setup development environment
    monkeypatch.setenv("DEV_DIR", "true")
    monkeypatch.setattr("pathlib.Path.cwd", lambda: temp_dir)

    # Create scrolls directory
    scrolls_dir = temp_dir / SCROLLS_DIR_NAME
    scrolls_dir.mkdir(exist_ok=True)
    monkeypatch.setattr("aether.cli.get_scrolls_directory", lambda: scrolls_dir)

    # Create test scroll files
    git_scroll = {
        "name": "git",
        "description": "Distributed version control system",
        "installs": [{"type": InstallType.BREW_FORMULA, "name": "git"}],
    }
    with open(scrolls_dir / f"git{YAML_EXTENSION}", "w") as f:
        yaml.dump(git_scroll, f)

    vscode_scroll = {
        "name": "visual-studio-code",
        "description": "Code editor",
        "installs": [{"type": InstallType.BREW_CASK, "name": "visual-studio-code"}],
    }
    with open(scrolls_dir / f"visual-studio-code{YAML_EXTENSION}", "w") as f:
        yaml.dump(vscode_scroll, f)

    # Create state file with sample data
    state_file = temp_dir / STATE_FILE_NAME
    state_data = {
        "apps": {
            "git": {
                "install_type": InstallType.BREW_FORMULA,
                "version": "2.39.0",
                "managed_by_aether": True,
            },
            "visual-studio-code": {
                "install_type": InstallType.BREW_CASK,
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
    with open(state_file, "w") as f:
        json.dump(state_data, f)

    # Create config file with sample data
    config_file = temp_dir / CONFIG_FILE_NAME
    config_data = {
        "packages": [
            {"name": "git"},
            {"name": "visual-studio-code"},
            {"name": "node", "prefer": "brew_formula"},
        ],
        "settings": {
            "macos": {
                "com.apple.dock": {"autohide": True},
                "NSGlobalDomain": {"AppleShowAllExtensions": True},
            }
        },
    }
    with open(config_file, "w") as f:
        yaml.dump(config_data, f)

    # Return environment info
    return {
        "temp_dir": temp_dir,
        "scrolls_dir": scrolls_dir,
        "state_file": state_file,
        "config_file": config_file,
        "state_data": state_data,
        "config_data": config_data,
    }


# Add custom assertions to pytest namespace
pytest.assert_command_success = assert_command_success
pytest.assert_command_failure = assert_command_failure
