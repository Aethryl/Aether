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

Get the package through Pip:

```
pip install aether-cli
```

WIP
⸻

Example aether.yaml

packages:
  - name: btop
  - name: bottom
    prefer: brew_formula
  - name: macmon
    prefer: brew_formula

	•	Packages with a scroll only need the name.
	•	Use prefer or install_override for packages without a scroll.

⸻

Contributing

Contributions are welcome! Please open issues or pull requests for bug fixes, features, or scrolls.

⸻

License

MIT License

If you want, I can also design a **small, clean SVG logo** for Aether that could be included in the GitHub README header. It would replace the ASCII logo with a professional-looking one.

Do you want me to do that next?
