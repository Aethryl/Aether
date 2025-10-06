# Aether Testing Overview

This document provides a comprehensive overview of the Aether CLI testing strategy, test organization, and testing patterns used throughout the codebase.

```
                    🧪 AETHER TEST SUITE 🧪
    ┌─────────────────────────────────────────────────────┐
    │                                                     │
    │    ┌─────────────┐  ┌──────────────┐  ┌──────────┐  │
    │    │    Unit     │  │ Integration  │  │   CLI    │  │
    │    │   Tests     │  │    Tests     │  │  Tests   │  │
    │    │             │  │              │  │          │  │
    │    │ • Functions │  │ • Workflows  │  │ • Args   │  │
    │    │ • Classes   │  │ • File I/O   │  │ • Flags  │  │
    │    │ • Modules   │  │ • State Mgmt │  │ • Output │  │
    │    └─────────────┘  └──────────────┘  └──────────┘  │
    │                                                     │
    └─────────────────────────────────────────────────────┘
```

## Overview

The Aether test suite ensures reliable functionality across all CLI operations, package management workflows, and system integrations. Tests are organized into focused categories with comprehensive coverage of both happy paths and edge cases.

## Test Organization

### 📁 Test Files Structure

```
tests/
├── README.md                     # Basic test documentation
├── TESTING_OVERVIEW.md          # This comprehensive overview
├── __init__.py                  # Test package initialization
├── conftest.py                  # Shared fixtures and test utilities
├── test_cli.py                  # Core CLI functionality tests
├── test_cli_integration.py      # Integration and workflow tests
├── test_cli_mocks.py           # External dependency mocking tests
└── test_system_settings.py     # System settings management tests
```

## Test Categories

### 🔧 Unit Tests (`@pytest.mark.unit`)

**Purpose**: Test individual functions and classes in isolation

**What's Tested**:
- File utility functions (`get_state_file`, `get_config_file`, `scroll_exists`)
- Command execution (`run_command`)
- Package installation/uninstallation logic
- Configuration loading and validation
- State management functions
- Schema validation

**Example**:
```python
@pytest.mark.unit
def test_scroll_exists_returns_true_when_file_exists(mock_scrolls_dir):
    scroll_file = mock_scrolls_dir / "git.yaml"
    scroll_file.write_text("name: git\n")
    assert scroll_exists("git") is True
```

### 🔗 Integration Tests (`@pytest.mark.integration`)

**Purpose**: Test complete workflows and component interactions

**What's Tested**:
- Full command workflows (init → sync)
- File system interactions
- State persistence across operations
- Configuration file processing
- Package manager integrations
- Error propagation through system layers

**Example**:
```python
@pytest.mark.integration
def test_init_to_sync_workflow(runner, ensure_test_environment):
    # Initialize system
    result = runner.invoke(app, ["init"])
    assert result.exit_code == 0
    
    # Sync should work after init
    result = runner.invoke(app, ["sync", "--dry-run"])
    assert result.exit_code == 0
```

### 💻 CLI Tests (`@pytest.mark.cli`)

**Purpose**: Test command-line interface behavior and user interactions

**What's Tested**:
- Argument parsing and validation
- Flag combinations and interactions
- Help text and error messages
- User input handling
- Output formatting and colors
- Exit codes and error handling

**Example**:
```python
@pytest.mark.cli
def test_sync_dry_run_flag(runner, ensure_test_environment):
    result = runner.invoke(app, ["sync", "--dry-run"])
    assert "[DRY RUN]" in result.stdout
    assert result.exit_code == 0
```

### 🐌 Slow Tests (`@pytest.mark.slow`)

**Purpose**: Tests that involve actual system calls or heavy operations

**What's Tested**:
- Real subprocess executions
- Large file operations
- Network-dependent operations (if any)
- Performance benchmarks

## Key Testing Scenarios

### 🎯 Command Testing Matrix

| Command | Basic | Verbose | Dry Run | Error Cases | File I/O |
|---------|-------|---------|---------|-------------|----------|
| `init`  | ✅     | ✅       | N/A     | ✅           | ✅        |
| `sync`  | ✅     | ✅       | ✅       | ✅           | ✅        |
| `validate-scroll` | ✅ | ✅  | N/A     | ✅           | ✅        |
| `settings` | ✅  | ✅       | ✅       | ✅           | ✅        |
| `add`   | ✅     | ✅       | ✅       | ✅           | ✅        |

### 🏗️ Environment Testing

**Development Mode** (`DEV_DIR=true`):
- Uses current directory for config/state files
- Local scrolls directory
- Override default paths

**Production Mode** (default):
- Uses `~/.config/aether/` for files
- System-wide configuration
- Standard file locations

### 📦 Package Management Scenarios

**Installation Testing**:
```python
# Test all supported package types
install_types = [
    InstallType.BREW_FORMULA,
    InstallType.BREW_CASK,
    InstallType.MACSTORE,
    InstallType.DMG,
    InstallType.MANUAL,
]

for install_type in install_types:
    test_package_installation(install_type)
    test_package_already_installed(install_type)
    test_package_installation_failure(install_type)
```

**State Management Testing**:
- State file creation and updates
- State persistence across operations
- State corruption recovery
- State migration between versions

### 🔧 System Settings Testing

**macOS Preferences**:
- Dock settings (autohide, size, position)
- Finder settings (show hidden files, path bar)
- Global settings (key repeat, extensions)
- Custom domain settings

**Error Scenarios**:
- Invalid preference domains
- Permission denied errors
- Malformed setting values
- Setting rollback on failure

## Test Fixtures and Utilities

### 🛠️ Core Fixtures

**`runner`**: CliRunner instance for command testing
```python
@pytest.fixture
def runner():
    return CliRunner()
```

**`temp_dir`**: Isolated temporary directory
```python
@pytest.fixture
def temp_dir():
    with tempfile.TemporaryDirectory() as tmp_dir:
        yield Path(tmp_dir)
```

**`mock_dev_environment`**: Complete test environment setup
```python
@pytest.fixture
def mock_dev_environment(temp_dir, monkeypatch):
    # Sets up scrolls dir, state file, config file
    # Patches environment variables
    # Returns paths for test use
```

### 📋 Sample Data Fixtures

**`sample_state_data`**: Realistic state file content
- Multiple package types
- Various installation states
- Version information
- Management flags

**`sample_config_data`**: Valid configuration examples
- Package definitions
- System settings
- Preference overrides

**`valid_scroll_samples`**: Working scroll definitions
- All supported install types
- Proper schema compliance
- Real-world examples

### 🎭 Mocking Strategies

**External Commands**:
```python
@patch("subprocess.run")
def test_brew_installation(mock_run):
    mock_run.return_value = Mock(returncode=0)
    result = install_package("git", InstallType.BREW_FORMULA, {})
    assert result is True
```

**File System Operations**:
```python
@patch("pathlib.Path.exists")
def test_missing_config_file(mock_exists):
    mock_exists.return_value = False
    result = load_config()
    assert result is None
```

**Environment Variables**:
```python
def test_dev_mode(monkeypatch):
    monkeypatch.setenv("DEV_DIR", "true")
    assert get_state_file() == Path.cwd() / "state.json"
```

## Running Tests

### 🚀 Quick Start

```bash
# Install test dependencies
uv sync --group test

# Run all tests
pytest

# Run with coverage
pytest --cov=aether --cov-report=term-missing

# Run specific categories
pytest -m unit
pytest -m integration
pytest -m cli
pytest -m "not slow"
```

### 🎯 Targeted Testing

```bash
# Run specific test file
pytest tests/test_cli.py

# Run specific test class
pytest tests/test_cli.py::TestInitCommand

# Run specific test function
pytest tests/test_cli.py::TestInitCommand::test_init_success

# Run tests matching pattern
pytest -k "test_init"
```

### 📊 Advanced Options

```bash
# Parallel execution
pytest -n auto

# Verbose output
pytest -vvv

# Stop on first failure
pytest -x

# Debug mode
pytest --pdb

# Generate HTML coverage report
pytest --cov=aether --cov-report=html
open htmlcov/index.html
```

## Test Data Management

### 📂 Test File Organization

**Temporary Files**: All tests use isolated temporary directories
- No interference between tests
- Automatic cleanup after test completion
- Realistic file system interactions

**Sample Configurations**: Realistic test data
- Valid YAML/JSON structures
- Multiple package types represented
- Edge cases included

**Mock Data**: Comprehensive mocking
- External command responses
- File system states
- Network responses (if applicable)

### 🔄 Test Isolation

**Environment Isolation**:
- Each test gets clean environment variables
- No state pollution between tests
- Proper setup and teardown

**File System Isolation**:
- Temporary directories per test
- No shared file dependencies
- Clean slate for each test run

## Error Testing Strategies

### 💥 Failure Scenarios

**File System Errors**:
- Permission denied
- File not found
- Disk space issues
- Corrupted files

**Command Failures**:
- Brew not installed
- Package not found
- Installation failures
- Network timeouts

**Validation Errors**:
- Invalid YAML syntax
- Schema validation failures
- Missing required fields
- Type mismatches

### 🛡️ Error Recovery Testing

**Graceful Degradation**:
- Continue on non-critical failures
- Provide helpful error messages
- Maintain system consistency

**Rollback Testing**:
- Undo partial installations
- Restore previous state
- Clean up temporary files

## Performance Testing

### ⚡ Performance Considerations

**Test Speed**:
- Unit tests: < 100ms each
- Integration tests: < 1s each
- Full suite: < 30s total

**Resource Usage**:
- Minimal memory footprint
- No persistent processes
- Clean resource cleanup

### 📈 Benchmarking

```python
@pytest.mark.slow
def test_large_package_list_performance():
    # Test with 100+ packages
    # Measure execution time
    # Assert reasonable performance
```

## Continuous Integration

### 🔄 CI Configuration

**Test Matrix**:
- Multiple Python versions
- Different operating systems
- Various dependency versions

**Quality Gates**:
- Minimum 90% test coverage
- All tests must pass
- No linting errors
- Documentation builds successfully

### 📋 Pre-commit Hooks

```bash
# Run before each commit
pytest tests/
black --check .
isort --check-only .
flake8 .
mypy aether/
```

## Writing New Tests

### ✍️ Test Writing Guidelines

**Naming Conventions**:
- `test_<function_name>_<scenario>`
- `test_<command>_<flag>_<expected_behavior>`
- Clear, descriptive names

**Test Structure**:
```python
def test_feature_scenario(fixture1, fixture2):
    """Test description explaining what is being tested."""
    # Arrange
    setup_test_data()
    
    # Act
    result = perform_action()
    
    # Assert
    assert expected_outcome
    assert_no_side_effects()
```

**Best Practices**:
- One assertion per test when possible
- Clear test documentation
- Minimal setup requirements
- Proper cleanup
- Good error messages

### 🎨 Test Patterns

**Command Testing Pattern**:
```python
def test_command_success(runner, test_environment):
    result = runner.invoke(app, ["command", "--flag"])
    assert result.exit_code == 0
    assert "Success" in result.stdout
```

**File Operations Pattern**:
```python
def test_file_creation(temp_dir):
    file_path = temp_dir / "test.yaml"
    create_file(file_path, test_data)
    assert file_path.exists()
    assert file_path.read_text() == expected_content
```

**Mock Interaction Pattern**:
```python
@patch("external.command")
def test_external_integration(mock_command):
    mock_command.return_value = expected_response
    result = function_under_test()
    mock_command.assert_called_once_with(expected_args)
    assert result == expected_result
```

## Troubleshooting Tests

### 🐛 Common Issues

**Import Errors**:
- Check PYTHONPATH
- Verify package installation
- Run from project root

**Fixture Issues**:
- Check fixture scope
- Verify fixture dependencies
- Look for naming conflicts

**Mock Problems**:
- Verify patch target paths
- Check mock return values
- Ensure proper cleanup

### 🔍 Debugging Techniques

**Verbose Output**:
```bash
pytest -vvv --tb=long --capture=no
```

**Interactive Debugging**:
```bash
pytest --pdb  # Drop into debugger on failure
pytest --pdb-trace  # Start debugger immediately
```

**Selective Running**:
```bash
pytest tests/test_cli.py::test_specific_function -v
```

## Test Metrics and Goals

### 📊 Coverage Targets

- **Overall Coverage**: > 90%
- **Core Functions**: > 95%
- **CLI Commands**: 100%
- **Error Paths**: > 80%

### 🎯 Quality Metrics

- **Test Speed**: Full suite < 30 seconds
- **Reliability**: < 1% flaky test rate
- **Maintainability**: Clear, readable tests
- **Documentation**: All public APIs tested

## Contributing to Tests

### 🤝 Test Contribution Guidelines

**Before Adding Tests**:
- Check existing test coverage
- Identify gaps in current tests
- Plan test organization

**When Writing Tests**:
- Follow existing patterns
- Add appropriate markers
- Include edge cases
- Document complex scenarios

**Test Review Checklist**:
- [ ] Tests are properly isolated
- [ ] Fixtures are reused where appropriate
- [ ] Error cases are covered
- [ ] Performance impact is minimal
- [ ] Documentation is clear