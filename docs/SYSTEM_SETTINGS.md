# System Settings Management

Aether provides comprehensive system settings management for macOS, allowing you to declaratively configure your system preferences alongside your package management.

## Quick Start

Add a `settings` section to your `aether.yaml`:

```yaml
packages:
  - name: git
    prefer: brew_formula

settings:
  macos:
    # Dock settings
    com.apple.dock:
      autohide: true
      tilesize: 48
      orientation: "bottom"
    
    # Finder settings
    com.apple.finder:
      AppleShowAllFiles: true
      ShowPathbar: true
    
    # Global settings
    NSGlobalDomain:
      AppleShowAllExtensions: true
      KeyRepeat: 2
```

Then run:

```bash
aether sync
```

## Configuration Formats

Aether supports two configuration formats for system settings:

### Nested Format (Recommended)

Group settings by domain for better organization:

```yaml
settings:
  macos:
    com.apple.dock:
      autohide: true
      tilesize: 64
      show-recents: false
    
    com.apple.finder:
      AppleShowAllFiles: true
      ShowPathbar: true
```

### Flat Format

Use dot notation for individual settings:

```yaml
settings:
  macos:
    com.apple.dock.autohide: true
    com.apple.dock.tilesize: 64
    com.apple.finder.AppleShowAllFiles: true
```

## Data Types

Aether automatically converts values to the correct macOS preference types:

- **Boolean**: `true`/`false` → `-bool true`/`-bool false`
- **Integer**: `64` → `-int 64`
- **Float**: `3.14` → `-float 3.14`
- **String**: `"bottom"` → `-string bottom`
- **Array**: `[1, 2, 3]` → `-array 1 2 3`

## Common Settings

### Dock Configuration

```yaml
com.apple.dock:
  tilesize: 48                    # Icon size (16-128)
  autohide: true                  # Auto-hide dock
  orientation: "left"             # left, bottom, right
  minimize-to-application: true   # Minimize to app icon
  show-recents: false            # Hide recent apps
```

### Finder Settings

```yaml
com.apple.finder:
  AppleShowAllFiles: true              # Show hidden files
  ShowPathbar: true                    # Show path bar
  ShowStatusBar: true                  # Show status bar
  _FXShowPosixPathInTitle: true       # Full path in title
  FXPreferredViewStyle: "Nlsv"        # Default to list view
```

### Global System Settings

```yaml
NSGlobalDomain:
  AppleShowAllExtensions: true         # Show file extensions
  com.apple.swipescrolldirection: false # Disable natural scrolling
  InitialKeyRepeat: 12                 # Key repeat delay
  KeyRepeat: 1                         # Key repeat rate
  AppleInterfaceStyle: "Dark"          # Dark mode
```

### Screenshot Configuration

```yaml
com.apple.screencapture:
  location: "~/Desktop/Screenshots"    # Save location
  type: "png"                          # File format
  show-thumbnail: true                 # Show preview
  disable-shadow: false                # Include shadows
```

## CLI Commands

### Apply Settings

Apply settings from your `aether.yaml`:

```bash
aether sync                    # Apply packages and settings
aether sync --skip-settings    # Skip settings, packages only
aether sync --dry-run          # Preview changes
```

### Settings-Only Commands

```bash
aether settings                # Apply settings only
aether settings --dry-run      # Preview settings changes
aether settings --list-common  # Show common settings reference
```

### Get Current Values

Check current system settings:

```bash
aether settings --get com.apple.dock.autohide
aether settings --get NSGlobalDomain.KeyRepeat
```

## Advanced Examples

### Complete Dock Configuration

```yaml
com.apple.dock:
  # Appearance
  tilesize: 48
  magnification: true
  largesize: 64
  
  # Behavior
  autohide: true
  autohide-delay: 0
  autohide-time-modifier: 0.5
  
  # Position
  orientation: "left"
  pinning: "middle"
  
  # Features
  minimize-to-application: true
  show-recents: false
  show-process-indicators: true
```

### Developer-Friendly Settings

```yaml
settings:
  macos:
    # Show all files and extensions
    com.apple.finder:
      AppleShowAllFiles: true
      _FXShowPosixPathInTitle: true
    
    NSGlobalDomain:
      AppleShowAllExtensions: true
      NSDocumentSaveNewDocumentsToCloud: false
    
    # Fast keyboard repeat
    NSGlobalDomain:
      InitialKeyRepeat: 12
      KeyRepeat: 1
      ApplePressAndHoldEnabled: false
    
    # Safari developer tools
    com.apple.Safari:
      WebKitDeveloperExtrasEnabledPreferenceKey: true
      IncludeInternalDebugMenu: true
    
    # Screenshots to dedicated folder
    com.apple.screencapture:
      location: "~/Desktop/Screenshots"
      type: "png"
      show-thumbnail: false
```

## Special Domains

### Global Domain

Use `NSGlobalDomain` or `-g` for system-wide settings:

```yaml
NSGlobalDomain:
  AppleShowAllExtensions: true
  KeyRepeat: 2
```

### Application-Specific

Target specific applications:

```yaml
com.apple.Safari:
  ShowFullURLInSmartSearchField: true

com.apple.TextEdit:
  RichText: 0  # Plain text mode

com.apple.ActivityMonitor:
  IconType: 5  # Show CPU usage in dock
```

## Best Practices

### 1. Use Descriptive Comments

```yaml
settings:
  macos:
    com.apple.dock:
      tilesize: 48              # Smaller icons for more space
      autohide: true           # Auto-hide for screen space
      show-recents: false      # Keep dock clean
```

### 2. Group Related Settings

```yaml
# Productivity settings
NSGlobalDomain:
  InitialKeyRepeat: 12        # Faster typing
  KeyRepeat: 1
  ApplePressAndHoldEnabled: false

# Privacy settings  
com.apple.Safari:
  UniversalSearchEnabled: false
  SuppressSearchSuggestions: true
```

### 3. Test with Dry-Run

Always preview changes first:

```bash
aether settings --dry-run
aether sync --dry-run
```

### 4. Backup Important Settings

Before making changes, check current values:

```bash
aether settings --get com.apple.dock.tilesize
aether settings --get NSGlobalDomain.KeyRepeat
```

## Troubleshooting

### Settings Not Applied

1. **Check syntax**: Ensure valid YAML format
2. **Verify domain**: Use correct application identifiers
3. **Check permissions**: Some settings require admin privileges
4. **Restart applications**: Log out/in for some changes

### Finding Setting Names

1. **Use built-in reference**:
   ```bash
   aether settings --list-common
   ```

2. **Check current values**:
   ```bash
   defaults read com.apple.dock
   defaults read NSGlobalDomain KeyRepeat
   ```

3. **Monitor changes**: Use `defaults read` before/after manual changes

### Common Issues

- **Case sensitivity**: Setting names are case-sensitive
- **Type conversion**: Ensure correct data types (string vs int vs bool)
- **Domain format**: Use full bundle identifiers (com.apple.dock, not dock)
- **Permissions**: Some system settings require admin access

## Platform Expansion

The system settings architecture is designed for cross-platform expansion:

```python
# Future Linux support example
settings:
  linux:
    gnome:
      org.gnome.desktop.interface:
        gtk-theme: "Adwaita-dark"
    
  windows:
    registry:
      HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Themes:
        AppsUseLightTheme: 0
```

## Integration with Packages

System settings work seamlessly with package management:

```yaml
packages:
  - name: git
  - name: node
  - name: Visual Studio Code
    prefer: brew_cask

settings:
  macos:
    # Configure VS Code via system preferences
    com.microsoft.VSCode:
      ApplePressAndHoldEnabled: false
    
    # Developer-friendly system settings
    NSGlobalDomain:
      KeyRepeat: 1
      AppleShowAllExtensions: true
```

This ensures both your applications and system configuration are managed declaratively in a single file.