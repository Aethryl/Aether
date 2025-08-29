# Aether

**Aether** is a modern, declarative CLI tool for managing apps, packages, and system setup across platforms. macOS support is the current MVP, but the design is cross-platform ready.

---

## Features

- **Declarative configuration**: Define apps and packages in a single `aether.yaml`.
- **Scrolls**: Reusable manifests for apps and packages, making configuration modular and shareable.
- **Supports multiple package sources**: Brew, Casks, Mac App Store, DMGs, manual downloads, and more.
- **State tracking**: Automatically detects installed apps and maintains a consistent state.
- **Validation**: Ensures scrolls and configuration files conform to the schema before applying changes.
- **Flexible overrides**: Customize installation behavior with `prefer` or `install_override`.

---

## Quickstart

### Installation

Get the package through Pip:

```bash
pip install aether-cli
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
```

- **Packages with a scroll** only need the `name`
- **Packages without a scroll** use `prefer` to specify install method
- **Supported install methods**: `brew_formula`, `brew_cask`, `macstore`, `dmg`, `manual`

### Commands

- **`aether init`** - Bootstrap configuration from your current system
- **`aether sync`** - Synchronize system to match desired state (install/uninstall packages)
- **`aether sync --dry-run`** - Preview changes without actually installing/uninstalling
- **`aether init --verbose`** / **`aether sync --verbose`** - Show detailed output including missing scroll warnings
- **`aether validate-scroll <name>`** - Validate a specific scroll file

### Supported Package Managers

- **Homebrew Formulas** (`brew_formula`) - Command-line tools and libraries
- **Homebrew Casks** (`brew_cask`) - Desktop applications
- **Mac App Store** (`macstore`) - Mac App Store applications (detection only, installation coming soon)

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
✅ Synchronization complete
```

### Installation Features

- **Progress tracking** - Shows `[1/3]` style progress for multiple packages
- **Duplicate detection** - Skips packages that are already installed
- **Error handling** - Continues with other packages if one fails
- **Success reporting** - Clear summary of what was accomplished
- **Safe operations** - Checks package existence before attempting operations

This approach makes Aether approachable for new users while providing detailed information when needed.

---

Contributing

Contributions are welcome! Please open issues or pull requests for bug fixes, features, or scrolls.

⸻

License

MIT License

If you want, I can also design a **small, clean SVG logo** for Aether that could be included in the GitHub README header. It would replace the ASCII logo with a professional-looking one.

Do you want me to do that next?
