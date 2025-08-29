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

Run the sync command to initialize Aether with your current system:

```bash
aether sync
```

This will:
- Scan your system for installed packages
- Create an `aether.yaml` file with your current setup
- Set up state tracking in `state.json`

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

- **`aether sync`** - Synchronize your system with the desired state in `aether.yaml`
- **`aether sync --verbose`** - Show detailed output including missing scroll warnings
- **`aether validate-scroll <name>`** - Validate a specific scroll file

### Verbose Mode

By default, Aether hides technical warnings to keep output clean. Use `--verbose` or `-v` to see detailed information:

```bash
aether sync --verbose
# Shows missing scroll files and other technical details
```

### User Experience

Aether prioritizes clean, friendly output for easy adoption:

**Default output (clean):**
```bash
$ aether sync
🔄 Refreshing state from current system...
✅ All desired packages are already installed
✅ State synchronization complete
```

**Verbose output (detailed):**
```bash
$ aether sync --verbose
🔄 Refreshing state from current system...
✅ All desired packages are already installed
⚠️ Missing scroll files for: htop, tree, mas, nmap, ...
✅ State synchronization complete
```

This approach makes Aether approachable for new users while providing detailed information when needed.

---

Contributing

Contributions are welcome! Please open issues or pull requests for bug fixes, features, or scrolls.

⸻

License

MIT License

If you want, I can also design a **small, clean SVG logo** for Aether that could be included in the GitHub README header. It would replace the ASCII logo with a professional-looking one.

Do you want me to do that next?
