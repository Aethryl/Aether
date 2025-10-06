# Aether

```
    ╔═══════════════════════════════════════════════════════════════╗
    ║                                                               ║
    ║      █████╗ ███████╗████████╗██╗  ██╗███████╗██████╗          ║
    ║     ██╔══██╗██╔════╝╚══██╔══╝██║  ██║██╔════╝██╔══██╗         ║
    ║     ███████║█████╗     ██║   ███████║█████╗  ██████╔╝         ║
    ║     ██╔══██║██╔══╝     ██║   ██╔══██║██╔══╝  ██╔══██╗         ║
    ║     ██║  ██║███████╗   ██║   ██║  ██║███████╗██║  ██║         ║
    ║     ╚═╝  ╚═╝╚══════╝   ╚═╝   ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝         ║
    ║                                                               ║
    ║           🌟 Declarative System Management CLI 🌟             ║
    ║                                                               ║
    ╚═══════════════════════════════════════════════════════════════╝
```

**Aether** is a modern, declarative CLI tool for managing applications, packages, and system settings across platforms. Built with Python and designed for simplicity, it brings order to your development environment.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)

---

## ✨ Features

- **🎯 Declarative Configuration**: Define your entire system in a single `aether.yaml` file
- **📦 Multi-Source Package Management**: Homebrew, Mac App Store, DMGs, and manual installations
- **⚙️ System Settings Management**: Configure macOS preferences alongside your packages
- **📋 Scrolls System**: Reusable, shareable package manifests for common applications
- **🔄 State Tracking**: Intelligent detection of installed packages and system state
- **✅ Validation**: Schema validation for configurations and scrolls before execution
- **🎨 Beautiful Output**: Clean, user-friendly CLI with progress indicators and emoji
- **🔧 Flexible Overrides**: Custom installation preferences and behavior controls

---

## 🚀 Quick Start

### Installation

```bash
pip install aether-cli
```

### Initialize Your System

```bash
aether init
```

This scans your current system and creates an `aether.yaml` configuration file with your existing packages.

### Synchronize Your System

```bash
aether sync
```

This installs missing packages and applies system settings defined in your configuration.

---

## 📖 Usage

### Example Configuration

Create an `aether.yaml` file:

```yaml
packages:
  # Simple package (uses available scroll)
  - name: git
  
  # Package with installation preference
  - name: visual-studio-code
    prefer: brew_cask
  
  # Package without scroll
  - name: htop
    prefer: brew_formula

settings:
  macos:
    # Dock configuration
    com.apple.dock:
      autohide: true
      tilesize: 48
      show-recents: false
    
    # Finder settings
    com.apple.finder:
      AppleShowAllFiles: true
      ShowPathbar: true
    
    # Global preferences
    NSGlobalDomain:
      AppleShowAllExtensions: true
      KeyRepeat: 2
```

### Core Commands

| Command | Description | Example |
|---------|-------------|---------|
| `aether init` | Bootstrap configuration from current system | `aether init --verbose` |
| `aether sync` | Synchronize system to match desired state | `aether sync --dry-run` |
| `aether settings` | Apply system settings only | `aether settings --list-common` |
| `aether validate-scroll` | Validate scroll file schema | `aether validate-scroll git` |
| `aether add` | Add package to configuration | `aether add htop --prefer brew_formula` |

### Command Options

- **`--dry-run`**: Preview changes without executing them
- **`--verbose`**: Show detailed output and missing scroll warnings
- **`--skip-settings`**: Sync packages only, skip system settings

---

## 🏗️ Project Structure

```
Aether/
├── 📁 aether/                    # Main package
│   ├── 📄 __init__.py           # Package initialization
│   ├── 🖥️  cli.py               # Command-line interface
│   ├── 🔧 constants.py          # Centralized constants and paths
│   │
│   ├── 📁 core/                 # Core functionality
│   │   ├── 📊 output.py         # Rich terminal output management
│   │   ├── 🏗️  state_generator.py # System state detection and management
│   │   ├── ⚙️  system_settings.py # macOS preferences management
│   │   └── ✅ validate_yaml.py   # Configuration validation
│   │
│   ├── 📁 schemas/              # Pydantic data models
│   │   ├── ⚙️  config_schema.py  # Configuration file schema
│   │   ├── 📜 script_schema.py   # Installation script schema
│   │   ├── 📋 scroll_schema.py   # Package scroll schema
│   │   └── 💾 state_schema.py    # System state schema
│   │
│   └── 📁 data/
│       └── 📁 scrolls/          # Pre-built package definitions
│           ├── 📄 git.yaml
│           ├── 📄 node.yaml
│           └── 📄 ...
│
├── 📁 tests/                    # Comprehensive test suite
│   ├── 📋 TESTING_OVERVIEW.md   # Detailed testing documentation
│   ├── 🔧 conftest.py          # Test fixtures and utilities
│   ├── 🧪 test_cli.py          # CLI command tests
│   ├── 🔗 test_cli_integration.py # Integration workflow tests
│   ├── 🎭 test_cli_mocks.py     # External dependency mocking
│   └── ⚙️  test_system_settings.py # System settings tests
│
├── 📁 examples/                 # Usage examples and demos
├── 📁 docs/                     # Extended documentation
├── ⚙️  pyproject.toml            # Package configuration
└── 📖 README.md                 # This file
```

### Architecture Overview

```
    ┌─────────────────────────────────────────────────────────────┐
    │                     🖥️  CLI Layer                          │
    │                   (cli.py + Typer)                         │
    └─────────────────────┬───────────────────────────────────────┘
                          │
    ┌─────────────────────▼───────────────────────────────────────┐
    │                  🧠 Core Logic                              │
    │  ┌─────────────┐ ┌──────────────┐ ┌─────────────────────┐  │
    │  │   Output    │ │    State     │ │   System Settings   │  │
    │  │ Management  │ │  Generator   │ │    Management       │  │
    │  └─────────────┘ └──────────────┘ └─────────────────────┘  │
    └─────────────────────┬───────────────────────────────────────┘
                          │
    ┌─────────────────────▼───────────────────────────────────────┐
    │                 📊 Data Layer                               │
    │  ┌─────────────┐ ┌──────────────┐ ┌─────────────────────┐  │
    │  │   Config    │ │    Scrolls   │ │       State         │  │
    │  │   Schema    │ │    Schema    │ │       Schema        │  │
    │  └─────────────┘ └──────────────┘ └─────────────────────┘  │
    └─────────────────────────────────────────────────────────────┘
```

### Key Components

**🔧 Constants (`constants.py`)**
- Centralized configuration values
- File paths and directory structures
- Environment variable definitions
- Package manager type definitions
- System setting domain mappings

**🏗️ State Generator (`core/state_generator.py`)**
- System scanning and discovery
- Package manager integration (Brew, MAS)
- Application bundle detection
- State file management

**⚙️ System Settings (`core/system_settings.py`)**
- macOS defaults command interface
- Preference domain management
- Setting validation and application
- Backup and restoration capabilities

**📊 Output Management (`core/output.py`)**
- Rich terminal formatting
- Progress tracking and indicators
- Error message formatting
- User-friendly success/failure reporting

---

## 🧪 Testing

Aether includes a comprehensive test suite with multiple testing strategies:

### Running Tests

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
pytest -m cli           # CLI-specific tests only
pytest -m "not slow"    # Skip slow-running tests
```

### Test Categories

- **🔧 Unit Tests**: Individual function and class testing
- **🔗 Integration Tests**: End-to-end workflow validation
- **💻 CLI Tests**: Command-line interface behavior
- **🐌 Slow Tests**: System integration and subprocess tests

For detailed testing information, see [`tests/TESTING_OVERVIEW.md`](tests/TESTING_OVERVIEW.md).

---

## 💾 Configuration

### File Locations

| Environment | State File | Config File | Scrolls Directory |
|-------------|------------|-------------|-------------------|
| **Development** (`DEV_DIR=true`) | `./state.json` | `./aether.yaml` | `./aether/data/scrolls/` |
| **Production** | `~/.config/aether/state.json` | `~/.config/aether/aether.yaml` | Package scrolls directory |

### Supported Package Managers

| Type | Description | Example |
|------|-------------|---------|
| `brew_formula` | Homebrew command-line tools | `git`, `node`, `python` |
| `brew_cask` | Homebrew desktop applications | `visual-studio-code`, `firefox` |
| `macstore` | Mac App Store applications | `xcode`, `keynote` |
| `dmg` | DMG installer packages | Custom enterprise software |
| `manual` | Manual installation tracking | Proprietary applications |

### System Settings Domains

| Domain | Purpose | Example Settings |
|--------|---------|------------------|
| `com.apple.dock` | Dock preferences | `autohide`, `tilesize`, `orientation` |
| `com.apple.finder` | Finder preferences | `AppleShowAllFiles`, `ShowPathbar` |
| `NSGlobalDomain` | Global system settings | `KeyRepeat`, `AppleShowAllExtensions` |
| `com.apple.Safari` | Safari browser settings | Developer tools, privacy settings |

---

## 🛠️ Development

### Local Development Setup

```bash
# Clone the repository
git clone <repository-url>
cd Aether

# Install development dependencies
uv sync --group test

# Install in development mode
python install_local.py

# Run tests
pytest

# Use the CLI
aether --help
```

### Building and Distribution

```bash
# Install build tools
pip install build

# Build package
python -m build

# The package uses modern Python packaging with pyproject.toml
```

### Entry Points

The CLI is available as the `aether` command after installation:

```toml
[project.scripts]
aether = "aether.cli:main"
```

---

## 🤝 Contributing

Contributions are welcome! Whether you're fixing bugs, adding features, or creating new scrolls for popular applications, your help makes Aether better.

### Areas for Contribution

- **🐛 Bug Fixes**: Report and fix issues
- **✨ New Features**: Enhance functionality
- **📋 Package Scrolls**: Add support for new applications
- **📚 Documentation**: Improve guides and examples
- **🧪 Tests**: Expand test coverage

### Development Workflow

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass
6. Submit a pull request

---

## 📜 License

MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- Built with [Typer](https://typer.tiangolo.com/) for the CLI interface
- Uses [Pydantic](https://pydantic-docs.helpmanual.io/) for data validation
- Inspired by infrastructure-as-code tools like Terraform and Ansible
- macOS integration patterns from [Homebrew](https://brew.sh/) and [mas](https://github.com/mas-cli/mas)

---

*Bring order to your development environment with Aether* ✨