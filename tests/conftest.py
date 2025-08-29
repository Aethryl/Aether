import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
import yaml
from typer.testing import CliRunner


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
    scrolls_dir = temp_dir / "scrolls"
    scrolls_dir.mkdir()
    monkeypatch.setattr("cli.SCROLLS_DIR", scrolls_dir)

    return {
        "temp_dir": temp_dir,
        "scrolls_dir": scrolls_dir,
        "state_file": temp_dir / "state.json",
        "config_file": temp_dir / "aether.yaml",
    }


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
def mock_bootstrap_state():
    """Mock the bootstrap_state function."""
    with patch("cli.bootstrap_state") as mock_bootstrap:
        yield mock_bootstrap


@pytest.fixture
def mock_install_package():
    """Mock the install_package function."""
    with patch("cli.install_package") as mock_install:
        mock_install.return_value = True
        yield mock_install


@pytest.fixture
def mock_uninstall_package():
    """Mock the uninstall_package function."""
    with patch("cli.uninstall_package") as mock_uninstall:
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
        scroll_file = scrolls_dir / f"{name}.yaml"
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


# Add custom assertions to pytest namespace
pytest.assert_command_success = assert_command_success
pytest.assert_command_failure = assert_command_failure
