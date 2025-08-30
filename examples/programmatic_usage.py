#!/usr/bin/env python3
"""
Example script demonstrating programmatic usage of Aether.

This shows how to use Aether's functionality from Python code rather than the CLI.
"""

import json
import tempfile
from pathlib import Path

# Import Aether components
from aether.core.system_settings import SystemSettingsManager
from aether.schemas.config_schema import Config
from aether.schemas.scroll_schema import Scroll


def example_state_management():
    """Example of programmatic state management."""
    print("🔄 State Management Example")
    print("-" * 40)

    # Create a temporary directory for this example
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        state_file = temp_path / "state.json"

        print(f"📁 Using temporary directory: {temp_path}")

        # Bootstrap state (this would normally scan your system)
        print("🔍 Bootstrapping system state...")
        try:
            # Note: In a real scenario, this would scan your actual system
            # For this example, we'll create a mock state
            mock_state = {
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
                }
            }

            with open(state_file, "w") as f:
                json.dump(mock_state, f, indent=2)

            print(f"✅ State file created: {state_file}")
            print(f"📦 Found {len(mock_state['apps'])} packages")

            # Read and display the state
            with open(state_file, "r") as f:
                state_data = json.load(f)

            for app_name, app_info in state_data["apps"].items():
                print(
                    f"   • {app_name}: {app_info['install_type']} (v{app_info.get('version', 'unknown')})"
                )

        except Exception as e:
            print(f"❌ Error managing state: {e}")


def example_config_validation():
    """Example of validating configuration files."""
    print("\n🔍 Configuration Validation Example")
    print("-" * 40)

    # Example configuration data
    config_data = {
        "packages": [
            {"name": "git"},
            {"name": "visual-studio-code"},
            {"name": "python", "prefer": "brew_formula"},
        ],
        "settings": {
            "macos": {
                "com.apple.dock": {"autohide": True, "tilesize": 48},
                "NSGlobalDomain": {"AppleShowAllExtensions": True},
            }
        },
    }

    try:
        # Validate the configuration using Pydantic schema
        config = Config.model_validate(config_data)
        print("✅ Configuration is valid!")
        print(f"📦 Found {len(config.packages)} packages:")

        for package in config.packages:
            prefer_info = f" (prefer: {package.prefer})" if package.prefer else ""
            print(f"   • {package.name}{prefer_info}")

        if config.settings and config.settings.macos:
            macos_domains = (
                config.settings.macos.__dict__
                if hasattr(config.settings.macos, "__dict__")
                else {}
            )
            print("⚙️ Found macOS settings configuration")

    except Exception as e:
        print(f"❌ Configuration validation failed: {e}")


def example_scroll_validation():
    """Example of validating scroll files."""
    print("\n📜 Scroll Validation Example")
    print("-" * 40)

    # Example scroll data
    scroll_data = {
        "name": "python",
        "description": "Python programming language",
        "default": "brew_formula",
        "installs": [
            {"type": "brew_formula", "name": "python"},
            {"type": "brew_cask", "name": "python"},
        ],
    }

    try:
        # Validate the scroll using Pydantic schema
        scroll = Scroll.model_validate(scroll_data)
        print("✅ Scroll is valid!")
        print(f"📜 Scroll: {scroll.name}")
        print(f"📝 Description: {scroll.description}")
        print(f"🎯 Default install method: {scroll.default}")
        print(f"📋 Available install methods: {len(scroll.installs)}")

        for install in scroll.installs:
            if install.type == "brew_formula":
                print(f"   • Homebrew Formula: {install.name}")
            elif install.type == "brew_cask":
                print(f"   • Homebrew Cask: {install.name}")
            elif install.type == "macstore":
                print(f"   • Mac App Store: {install.app_id}")

    except Exception as e:
        print(f"❌ Scroll validation failed: {e}")


def example_system_settings():
    """Example of system settings management."""
    print("\n⚙️ System Settings Management Example")
    print("-" * 40)

    try:
        # Create system settings manager
        settings_manager = SystemSettingsManager()
        print("✅ System settings manager initialized")

        # Example settings to apply (in dry-run mode)
        example_settings = {
            "com.apple.dock": {"autohide": True, "tilesize": 48},
            "NSGlobalDomain": {"AppleShowAllExtensions": True, "KeyRepeat": 2},
        }

        print("🔄 Demonstrating settings functionality...")
        print("💡 Note: We won't actually apply settings in this example")

        # Show what settings would be applied
        for domain, settings in example_settings.items():
            print(f"   📄 {domain}:")
            for key, value in settings.items():
                print(f"      • {key} = {value}")

        print("✅ Settings demonstration completed")

        # Example of getting current setting value
        print("\n🔍 Getting current setting value...")
        current_value = settings_manager.get_current_setting(
            "com.apple.dock", "autohide"
        )
        if current_value is not None:
            print(f"📄 com.apple.dock.autohide = {current_value}")
        else:
            print("📄 Setting not found or error occurred")

    except Exception as e:
        print(f"❌ System settings error: {e}")


def example_package_integration():
    """Example showing how to integrate Aether into your own applications."""
    print("\n🔗 Package Integration Example")
    print("-" * 40)

    print(
        "This example shows how you could integrate Aether into your own applications:"
    )
    print()

    # Example: Custom package manager that uses Aether
    class CustomPackageManager:
        def __init__(self):
            self.settings_manager = SystemSettingsManager()
            print("✅ Custom package manager initialized with Aether")

        def install_development_environment(self):
            """Install a complete development environment."""
            packages = [
                {"name": "git", "type": "brew_formula"},
                {"name": "visual-studio-code", "type": "brew_cask"},
                {"name": "python", "type": "brew_formula"},
                {"name": "node", "type": "brew_formula"},
            ]

            print("🚀 Installing development environment...")
            for package in packages:
                print(f"   📦 Would install: {package['name']} via {package['type']}")

            # Apply development-friendly settings
            dev_settings = {
                "com.apple.finder": {"AppleShowAllFiles": True, "ShowPathbar": True},
                "NSGlobalDomain": {"AppleShowAllExtensions": True},
            }

            print("⚙️ Development settings that would be applied:")
            for domain, settings in dev_settings.items():
                print(f"   📄 {domain}:")
                for key, value in settings.items():
                    print(f"      • {key} = {value}")
            print("✅ Development environment configuration demonstrated")

            return True

    # Use the custom package manager
    try:
        manager = CustomPackageManager()
        manager.install_development_environment()
        print("✅ Custom integration example completed")
    except Exception as e:
        print(f"❌ Integration example failed: {e}")


def main():
    """Run all examples."""
    print("🚀 Aether Programmatic Usage Examples")
    print("=" * 50)
    print()
    print("This script demonstrates how to use Aether's functionality")
    print("programmatically from Python code rather than the CLI.")
    print()

    # Run all examples
    example_state_management()
    example_config_validation()
    example_scroll_validation()
    example_system_settings()
    example_package_integration()

    print("\n" + "=" * 50)
    print("🎉 All examples completed!")
    print()
    print("💡 Key takeaways:")
    print("   • Use aether.schemas for data validation")
    print("   • Use aether.core.state_generator for system state management")
    print("   • Use aether.core.system_settings for macOS configuration")
    print("   • All components can be imported and used independently")
    print()
    print("📚 For more information:")
    print("   • Check the aether package documentation")
    print("   • Look at the CLI implementation in aether.cli")
    print("   • Explore the schemas in aether.schemas")


if __name__ == "__main__":
    main()
