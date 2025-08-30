# Aether

**Aether** is a modern, declarative CLI tool for managing apps, packages, and system setup across platforms. macOS support is the current MVP, but the design is cross-platform ready.

---

## Features

- **Declarative configuration**: Define apps, packages, and system settings in a single `aether.yaml`.
- **System settings management**: Configure macOS preferences alongside your packages for complete system setup.
- **Scrolls**: Reusable manifests for apps and packages, making configuration modular and shareable.
- **Supports multiple package sources**: Brew, Casks, Mac App Store, DMGs, manual downloads, and more.
- **State tracking**: Automatically detects installed apps and maintains a consistent state.
- **Validation**: Ensures scrolls and configuration files conform to the schema before applying changes.
- **Flexible overrides**: Customize installation behavior with `prefer` or `install_override`.

---

## Quickstart

### Installation

#### For Users

Get the package through Pip:

```bash
pip install aether-cli
```

#### For Local Development

Clone the repository and install in development mode:

```bash
git clone <repository-url>
cd Aether
python install_local.py
```

Or manually with uv:

```bash
uv sync
uv sync --group test
```

Or with pip:

```bash
pip install -e .
pip install -e .[test]
```

### Initialize Aether

Run the init command to bootstrap Aether with your current system:

```bash
aether init
```

This will:
- Scan your system for installed packages
- Create an `aether.yaml` file with your current setup
- Set up state tracking in `state.json`

### Synchronize Your System

After initialization, use sync to maintain your desired state:

```bash
aether sync
```

This will:
- Install packages missing from your system
- Uninstall packages not in your `aether.yaml`
- Keep your system synchronized with your configuration
- Actually execute the changes (use `--dry-run` to preview first)

### Example Configuration

Example `aether.yaml`:

```yaml
packages:
  - name: btop
  - name: bottom
    prefer: brew_formula
  - name: macmon
    prefer: brew_formula

settings:
  macos:
    # Dock settings
    com.apple.dock:
      autohide: true
      tilesize: 48
      show-recents: false
    
    # Finder settings
    com.apple.finder:
      AppleShowAllFiles: true
      ShowPathbar: true
    
    # Global settings
    NSGlobalDomain:
      AppleShowAllExtensions: true
      KeyRepeat: 2
```

- **Packages with a scroll** only need the `name`
- **Packages without a scroll** use `prefer` to specify install method
- **System settings** are organized by domain (e.g., `com.apple.dock`, `NSGlobalDomain`)
- **Supported install methods**: `brew_formula`, `brew_cask`, `macstore`, `dmg`, `manual`

### Commands

- **`aether init`** - Bootstrap configuration from your current system
- **`aether sync`** - Synchronize system to match desired state (packages and settings)
- **`aether sync --dry-run`** - Preview changes without executing them
- **`aether sync --skip-settings`** - Sync packages only, skip system settings
- **`aether settings`** - Apply system settings from aether.yaml
- **`aether settings --list-common`** - Show common macOS settings reference
- **`aether settings --get <domain.key>`** - Get current value of a system setting
- **`aether init --verbose`** / **`aether sync --verbose`** - Show detailed output including missing scroll warnings
- **`aether validate-scroll <name>`** - Validate a specific scroll file

### Supported Package Managers

- **Homebrew Formulas** (`brew_formula`) - Command-line tools and libraries
- **Homebrew Casks** (`brew_cask`) - Desktop applications
- **Mac App Store** (`macstore`) - Mac App Store applications (detection only, installation coming soon)

### System Settings Management

Aether can manage macOS system preferences using the `defaults` command:

- **Dock settings** - Size, position, auto-hide, recent apps
- **Finder settings** - Show hidden files, path bar, status bar
- **Global settings** - Key repeat, scrolling, file extensions
- **Screenshots** - Location, format, thumbnails
- **Safari** - Developer tools, privacy settings
- **And many more** - Any preference accessible via `defaults`

### Preview and Verbose Modes

**Dry-run mode** - Preview changes without executing them:
```bash
aether sync --dry-run
# Shows what would be installed/uninstalled without doing it
```

**Verbose mode** - Show detailed technical information:
```bash
aether init --verbose
# Shows missing scroll files during initialization

aether sync --verbose
# Shows missing scroll files and other technical details during sync
```

### User Experience

Aether prioritizes clean, friendly output for easy adoption:

**Initialization:**
```bash
$ aether init
✅ Created aether.yaml with 12 packages from current system
✅ Initialization complete
```

**Clean sync output:**
```bash
$ aether sync
🔄 Refreshing state from current system...
✅ System is already synchronized with desired state
✅ Synchronization complete
```

**Sync with changes needed (dry-run):**
```bash
$ aether sync --dry-run
🔄 Refreshing state from current system...
📦 Would install 1 packages:
   • htop (via brew_formula) [DRY RUN]
🗑️ Would uninstall 1 packages:
   • old-app (brew_formula) [DRY RUN]
💡 Remove --dry-run flag to actually install/uninstall packages
✅ Synchronization complete
```

**Sync with actual execution:**
```bash
$ aether sync
🔄 Refreshing state from current system...
📦 Installing 2 packages:
   [1/2] Installing htop (via brew_formula)...
     ✅ Successfully installed htop
   [2/2] Installing visual-studio-code (via brew_cask)...
     ✅ Successfully installed visual-studio-code
📦 Installation complete: All 2 packages installed successfully

🗑️ Uninstalling 1 packages:
   [1/1] Uninstalling old-app (brew_formula)...
     ✅ Successfully uninstalled old-app
🗑️ Uninstallation complete: All 1 packages uninstalled successfully

🔧 Applying macOS system settings...
   Setting com.apple.dock autohide = true
   Setting com.apple.dock tilesize = 48
   Setting NSGlobalDomain KeyRepeat = 2
✅ Successfully applied 3 system settings
💡 Some settings may require logging out and back in to take effect
✅ Synchronization complete
```

### Installation Features

- **Progress tracking** - Shows `[1/3]` style progress for multiple packages
- **Duplicate detection** - Skips packages that are already installed
- **Error handling** - Continues with other packages if one fails
- **Success reporting** - Clear summary of what was accomplished
- **Safe operations** - Checks package existence before attempting operations

### System Settings Examples

**Get current system settings:**
```bash
$ aether settings --get com.apple.dock.autohide
com.apple.dock.autohide = true

$ aether settings --get NSGlobalDomain.KeyRepeat
NSGlobalDomain.KeyRepeat = 2
```

**Preview system settings changes:**
```bash
$ aether settings --dry-run
🔧 Applying macOS system settings...
   [DRY RUN] Would run: defaults write com.apple.dock autohide -bool true
   [DRY RUN] Would run: defaults write com.apple.dock tilesize -int 48
   [DRY RUN] Would run: defaults write -g KeyRepeat -int 2
✅ Successfully applied 3 system settings
💡 Some settings may require logging out and back in to take effect
```

**Common settings reference:**
```bash
$ aether settings --list-common
📝 Common macOS Settings Reference:
==================================================

Dock:
----
  com.apple.dock.tilesize
    Dock icon size (default: 64)
  com.apple.dock.autohide
    Auto-hide dock (true/false)
  ...
```

This approach makes Aether approachable for new users while providing detailed information when needed, and gives you complete control over both your applications and system configuration.

---

## Development

### Package Structure

Aether follows Python packaging best practices:

```
Aether/
├── aether/                 # Main package
│   ├── __init__.py        # Package initialization
│   ├── cli.py             # CLI entry point
│   ├── core/              # Core functionality
│   │   ├── state_generator.py
│   │   ├── system_settings.py
│   │   └── validate_yaml.py
│   ├── schemas/           # Pydantic schemas
│   │   ├── config_schema.py
│   │   ├── scroll_schema.py
│   │   └── state_schema.py
│   └── data/
│       └── scrolls/       # Package scroll definitions
├── tests/                 # Test suite
├── pyproject.toml         # Package configuration
└── README.md
```

### Local Development

1. **Install in development mode:**
   ```bash
   python install_local.py
   ```

2. **Run tests:**
   ```bash
   uv run pytest  # or just 'pytest' if using pip
   ```

3. **Use the CLI:**
   ```bash
   uv run aether --help  # or just 'aether' if using pip
   ```

### Building and Distribution

The package uses modern Python packaging with `pyproject.toml` and can be built with:

```bash
pip install build
python -m build
```

### Entry Points

The CLI is available as `aether` command after installation, defined in `pyproject.toml`:

```toml
[project.scripts]
aether = "aether.cli:main"
```

Contributing

Contributions are welcome! Please open issues or pull requests for bug fixes, features, or scrolls.

⸻

License

MIT License

If you want, I can also design a **small, clean SVG logo** for Aether that could be included in the GitHub README header. It would replace the ASCII logo with a professional-looking one.

Do you want me to do that next?
