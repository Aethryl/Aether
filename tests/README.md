# Aether CLI Test Suite

This directory contains comprehensive tests for the Aether CLI package manager. The test suite focuses on CLI commands, arguments, flags, and their interactions.

## Test Structure

### Test Files

- **`test_cli.py`** - Core CLI functionality tests
  - File utility functions (`get_state_file`, `get_config_file`, `scroll_exists`)
  - Command execution (`run_command`)
  - Package installation and uninstallation
  - Main CLI commands (`init`, `sync`, `validate-scroll`)
  - CLI flags and options testing

- **`test_cli_integration.py`** - Integration and argument parsing tests
  - CLI argument parsing and validation
  - Environment variable handling
  - Complete workflow testing (init → sync)
  - Error handling and edge cases
  - Flag combinations and interactions

- **`test_cli_mocks.py`** - External dependency mocking tests
  - Brew command mocking
  - Scroll validation scenarios
  - State bootstrap functionality
  - Package management with comprehensive mocking
  - Error scenario testing

- **`conftest.py`** - Shared fixtures and utilities
  - Common test fixtures
  - Mock environments
  - Sample data
  - Custom assertions

## Running Tests

### Prerequisites

Install test dependencies:

```bash
# Using uv (recommended)
uv add --group test pytest pytest-cov pytest-mock pytest-typer

# Or using pip
pip install pytest pytest-cov pytest-mock pytest-typer
```

### Basic Test Execution

```bash
# Run all tests
pytest

# Run tests with verbose output
pytest -v

# Run specific test file
pytest tests/test_cli.py

# Run specific test class
pytest tests/test_cli.py::TestInitCommand

# Run specific test function
pytest tests/test_cli.py::TestInitCommand::test_init_success
```

### Test Coverage

```bash
# Run tests with coverage report
pytest --cov=cli --cov-report=term-missing

# Generate HTML coverage report
pytest --cov=cli --cov-report=html

# View coverage report
open htmlcov/index.html
```

### Running Tests by Markers

```bash
# Run only unit tests
pytest -m unit

# Run only integration tests
pytest -m integration

# Run only CLI-specific tests
pytest -m cli

# Skip slow tests
pytest -m "not slow"
```

### Parallel Test Execution

```bash
# Install pytest-xdist for parallel execution
uv add --group test pytest-xdist

# Run tests in parallel
pytest -n auto
```

## Test Categories

### Unit Tests (`@pytest.mark.unit`)
- Individual function testing
- Isolated component behavior
- Mock-heavy tests for external dependencies

### Integration Tests (`@pytest.mark.integration`)
- End-to-end command testing
- File system interactions
- Complete workflow validation

### CLI Tests (`@pytest.mark.cli`)
- Command-line interface specific tests
- Argument parsing
- Flag combinations
- Help text validation

### Slow Tests (`@pytest.mark.slow`)
- Tests that involve actual subprocess calls
- Network-dependent tests (if any)
- Large data processing tests

## Key Test Scenarios

### CLI Commands Tested

1. **`aether init`**
   - Environment detection (dev vs production)
   - State file generation
   - Configuration file creation
   - Verbose output handling
   - Existing config overwrite prompts

2. **`aether sync`**
   - Configuration validation
   - Package installation workflows
   - Package uninstallation workflows
   - Dry-run functionality
   - Verbose output with missing scrolls
   - System synchronization status

3. **`aether validate-scroll`**
   - Scroll file existence checking
   - Schema validation for all install types
   - Error reporting for invalid scrolls

### Flags and Arguments Tested

- **Verbose flags**: `-v`, `--verbose`
- **Dry-run flag**: `--dry-run`
- **Help flags**: `--help`, `-h`
- **Argument validation**: Required vs optional arguments
- **Flag combinations**: Multiple flags together
- **Flag order independence**: Order doesn't matter

### Environment Scenarios

- **Development mode**: `DEV_DIR=true/1/yes`
- **Production mode**: `DEV_DIR=false` or unset
- **File permissions**: Read/write permission errors
- **Missing files**: Config/state file missing scenarios
- **Corrupted files**: Invalid JSON/YAML content

### Package Management Scenarios

- **Installation**:
  - Brew formula installation
  - Brew cask installation  
  - Mac App Store (not implemented warnings)
  - Already installed packages
  - Installation failures

- **Uninstallation**:
  - Brew formula uninstallation
  - Brew cask uninstallation
  - Not installed packages
  - Uninstallation failures

### Error Handling

- **File system errors**: Permission denied, file not found
- **Parsing errors**: Invalid JSON/YAML syntax
- **Command errors**: Subprocess failures
- **Validation errors**: Invalid scroll schemas
- **Network errors**: Command not found (brew missing)

## Writing New Tests

### Test Naming Convention

- Test files: `test_*.py`
- Test classes: `Test*` (e.g., `TestInitCommand`)
- Test functions: `test_*` (e.g., `test_init_success`)

### Using Fixtures

```python
def test_example(runner, mock_dev_environment, sample_state_data):
    """Test example using shared fixtures."""
    env = mock_dev_environment
    
    # Create test files using fixtures
    with open(env["state_file"], "w") as f:
        json.dump(sample_state_data, f)
    
    # Run CLI command
    result = runner.invoke(app, ["init"])
    
    # Assert results
    assert result.exit_code == 0
    assert "✅" in result.stdout
```

### Mocking External Dependencies

```python
@patch("subprocess.run")
def test_brew_command(mock_run):
    """Test with mocked brew command."""
    mock_run.return_value = Mock(returncode=0)
    
    # Test code here
    result = install_package("git", "brew_formula", {})
    assert result is True
```

### Custom Assertions

```python
def test_command_success(runner):
    result = runner.invoke(app, ["init"])
    pytest.assert_command_success(result)

def test_command_failure(runner):
    result = runner.invoke(app, ["sync"])  # No config file
    pytest.assert_command_failure(result, "not found")
```

## Test Data

### Sample Data Fixtures

- `sample_state_data`: Complete app state with various install types
- `sample_config_data`: Configuration with different package preferences
- `valid_scroll_samples`: Valid scroll files for each install type
- `invalid_scroll_samples`: Invalid scroll files for error testing

### Temporary Directory Usage

All tests use temporary directories to avoid affecting the real file system:

```python
def test_file_creation(temp_dir):
    """Test creates files in isolated temp directory."""
    test_file = temp_dir / "test.txt"
    test_file.write_text("content")
    assert test_file.exists()
    # temp_dir automatically cleaned up after test
```

## Continuous Integration

The test suite is designed to run in CI environments:

- No external dependencies (all mocked)
- Deterministic results
- Fast execution (< 30 seconds for full suite)
- Comprehensive coverage (>90% target)

## Troubleshooting

### Common Issues

1. **Import errors**: Make sure you're running tests from the project root
2. **Permission errors**: Tests should use temp directories, not real paths
3. **Mock conflicts**: Ensure mocks are properly scoped and don't interfere

### Debug Mode

Run tests with more verbose output for debugging:

```bash
pytest -vvv --tb=long --capture=no
```

### Test Isolation

Each test is isolated:
- Temporary directories are unique per test
- Mocks are scoped to individual tests
- Environment variables are restored after each test