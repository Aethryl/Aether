# Aether Test Suite

Welcome to the Aether CLI test suite! This directory contains comprehensive tests for all Aether functionality.

## 🚀 Quick Start

```bash
# Install test dependencies
uv sync --group test

# Run all tests
pytest

# Run with coverage
pytest --cov=aether --cov-report=term-missing

# Run specific test categories
pytest -m unit          # Unit tests only
pytest -m integration   # Integration tests only
pytest -m cli           # CLI tests only
pytest -m "not slow"    # Skip slow tests
```

## 📋 Test Files

- **`test_cli.py`** - Core CLI functionality and commands
- **`test_cli_integration.py`** - End-to-end workflow testing
- **`test_cli_mocks.py`** - External dependency mocking
- **`test_system_settings.py`** - System settings management
- **`conftest.py`** - Shared fixtures and test utilities

## 📚 Comprehensive Documentation

For detailed testing information, architecture, patterns, and contribution guidelines, see:

**[📖 TESTING_OVERVIEW.md](TESTING_OVERVIEW.md)**

This comprehensive guide covers:
- Test organization and architecture
- Testing strategies and patterns
- Running tests in different modes
- Writing new tests
- Debugging and troubleshooting
- Performance considerations
- CI/CD integration

## 🎯 Test Categories

- **🔧 Unit Tests** (`@pytest.mark.unit`) - Individual function testing
- **🔗 Integration Tests** (`@pytest.mark.integration`) - Workflow validation  
- **💻 CLI Tests** (`@pytest.mark.cli`) - Command-line interface behavior
- **🐌 Slow Tests** (`@pytest.mark.slow`) - System integration tests

## ✅ Quality Standards

- **Coverage Target**: >90% overall, >95% for core functions
- **Test Speed**: Full suite <30 seconds
- **Isolation**: Each test uses temporary directories
- **Reliability**: <1% flaky test rate

---

*Use `pytest --help` for more testing options and flags.*