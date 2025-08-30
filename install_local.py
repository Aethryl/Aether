#!/usr/bin/env python3
"""
Local installation script for Aether development.

This script installs Aether in development mode for local testing and development.
"""

import subprocess
import sys
from pathlib import Path


def run_command(cmd: list[str], description: str) -> bool:
    """Run a command and return success status."""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed:")
        print(f"   Command: {' '.join(cmd)}")
        print(f"   Error: {e.stderr}")
        return False
    except FileNotFoundError:
        print(f"❌ Command not found: {cmd[0]}")
        print(f"   Please make sure {cmd[0]} is installed and in your PATH")
        return False


def check_uv_installed() -> bool:
    """Check if uv is installed."""
    try:
        subprocess.run(["uv", "--version"], check=True, capture_output=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def install_with_uv() -> bool:
    """Install using uv package manager."""
    commands = [
        (["uv", "sync"], "Syncing dependencies"),
        (["uv", "sync", "--group", "test"], "Installing test dependencies"),
    ]

    for cmd, desc in commands:
        if not run_command(cmd, desc):
            return False

    return True


def install_with_pip() -> bool:
    """Install using pip."""
    commands = [
        (["pip", "install", "-e", "."], "Installing package in development mode"),
        (["pip", "install", "-e", ".[test]"], "Installing test dependencies"),
    ]

    for cmd, desc in commands:
        if not run_command(cmd, desc):
            return False

    return True


def verify_installation() -> bool:
    """Verify that the installation was successful."""
    print("🔍 Verifying installation...")

    # Test importing the package
    try:
        import aether

        print(f"✅ Package imported successfully (version: {aether.__version__})")
    except ImportError as e:
        print(f"❌ Failed to import package: {e}")
        return False

    # Test CLI command
    try:
        result = subprocess.run(
            ["aether", "--help"], check=True, capture_output=True, text=True
        )
        print("✅ CLI command works correctly")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        print(f"❌ CLI command failed: {e}")
        return False


def run_tests() -> bool:
    """Run a quick test to ensure everything is working."""
    print("🧪 Running quick test...")

    if check_uv_installed():
        cmd = ["uv", "run", "pytest", "tests/test_cli.py::TestFileUtilities", "-v"]
    else:
        cmd = ["pytest", "tests/test_cli.py::TestFileUtilities", "-v"]

    return run_command(cmd, "Running basic tests")


def main():
    """Main installation function."""
    print("🚀 Installing Aether for local development")
    print("=" * 50)

    # Change to the script directory
    script_dir = Path(__file__).parent
    print(f"📁 Working directory: {script_dir}")

    # Check if we're in the right directory
    if not (script_dir / "pyproject.toml").exists():
        print("❌ pyproject.toml not found. Are you in the right directory?")
        sys.exit(1)

    # Choose installation method
    if check_uv_installed():
        print("🔧 Using uv package manager")
        success = install_with_uv()
    else:
        print("🔧 Using pip package manager")
        print(
            "💡 For faster builds, consider installing uv: https://docs.astral.sh/uv/"
        )
        success = install_with_pip()

    if not success:
        print("\n❌ Installation failed!")
        sys.exit(1)

    # Verify installation
    if not verify_installation():
        print("\n❌ Installation verification failed!")
        sys.exit(1)

    # Optional: run tests
    print("\n" + "=" * 50)
    print("🧪 Running tests (optional)...")
    if run_tests():
        print("✅ All tests passed!")
    else:
        print("⚠️ Some tests failed, but installation should still work")

    print("\n" + "=" * 50)
    print("🎉 Installation completed successfully!")
    print("\n📚 Next steps:")
    print("   • Run 'aether --help' to see available commands")
    print("   • Run 'aether init' to initialize your system")
    print("   • Run 'aether sync' to synchronize packages")
    print("   • Check the README.md for more information")
    print("\n🔧 Development commands:")
    if check_uv_installed():
        print("   • 'uv run pytest' - Run all tests")
        print("   • 'uv run aether <command>' - Run CLI commands")
    else:
        print("   • 'pytest' - Run all tests")
        print("   • 'aether <command>' - Run CLI commands")


if __name__ == "__main__":
    main()
