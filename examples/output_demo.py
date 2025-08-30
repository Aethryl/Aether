#!/usr/bin/env python3
"""
Demo script showcasing Aether's new Rich-based output improvements.

This script demonstrates the professional, compact output style using Rich components
with minimal emoji usage and clean progress tracking.
"""

import time

from aether.core.output import (
    OperationTracker,
    OutputManager,
)


def demo_basic_messages():
    """Demonstrate basic message types with clean styling."""
    print("\n" + "=" * 60)
    print("BASIC MESSAGE TYPES")
    print("=" * 60)

    output = OutputManager(verbose=False)

    output.success("Package installed successfully")
    output.error("Failed to connect to package repository")
    output.warning("Package version mismatch detected")
    output.info("Scanning system for installed packages")
    output.skipped("Package already up to date")


def demo_verbose_mode():
    """Show difference between normal and verbose output."""
    print("\n" + "=" * 60)
    print("VERBOSE MODE COMPARISON")
    print("=" * 60)

    print("\n--- Normal Mode ---")
    output = OutputManager(verbose=False)
    output.info("Processing packages")
    output.verbose("This message won't show in normal mode")
    output.success("Operation completed")

    print("\n--- Verbose Mode ---")
    output = OutputManager(verbose=True)
    output.info("Processing packages")
    output.verbose("Detailed: Checking package dependencies")
    output.verbose("Detailed: Validating package signatures")
    output.success("Operation completed")


def demo_progress_tracking():
    """Demonstrate Rich progress bars for different operations."""
    print("\n" + "=" * 60)
    print("PROGRESS TRACKING")
    print("=" * 60)

    output = OutputManager(verbose=False)

    # Determinate progress (known total)
    print("\n--- Installing Multiple Packages ---")
    packages = ["git", "node", "python", "docker"]

    with output.progress_context(
        "Installing packages", total=len(packages)
    ) as progress:
        task = progress.add_task("Installing", total=len(packages))

        for i, package in enumerate(packages):
            progress.update(task, description=f"Installing {package}")
            time.sleep(0.5)  # Simulate work
            progress.advance(task)

    # Indeterminate progress (unknown total)
    print("\n--- System Scan ---")
    with output.progress_context("Scanning system", total=None) as progress:
        task = progress.add_task("Discovering packages")

        operations = [
            "Checking Homebrew",
            "Scanning Applications folder",
            "Querying Mac App Store",
            "Analyzing system state",
        ]

        for operation in operations:
            progress.update(task, description=operation)
            time.sleep(0.8)  # Simulate work

        progress.update(task, description="Scan complete")


def demo_command_workflow():
    """Show complete command workflow with panels and summaries."""
    print("\n" + "=" * 60)
    print("COMPLETE COMMAND WORKFLOW")
    print("=" * 60)

    output = OutputManager(verbose=True)
    tracker = OperationTracker()

    # Command start with professional panel
    output.command_start("sync", "Synchronize system to desired state")

    # Dry run warning
    output.dry_run_warning()

    # Multi-step operation with progress
    with output.progress_context("Analyzing system", total=3) as progress:
        task = progress.add_task("Preparing", total=3)

        progress.update(task, description="Loading configuration")
        time.sleep(0.5)
        progress.advance(task)

        progress.update(task, description="Scanning installed packages")
        time.sleep(0.5)
        tracker.increment("packages_found", 15)
        progress.advance(task)

        progress.update(task, description="Comparing states")
        time.sleep(0.5)
        progress.advance(task)

    # Package operations
    packages_to_install = ["neovim", "ripgrep", "fd"]
    packages_to_remove = ["old-package"]

    # Installation simulation
    output.info(f"Would install {len(packages_to_install)} packages:")
    for pkg in packages_to_install:
        output.verbose(f"  {pkg} (via brew_formula)")
        tracker.increment("packages_to_install")

    # Removal simulation
    output.info(f"Would uninstall {len(packages_to_remove)} packages:")
    for pkg in packages_to_remove:
        output.verbose(f"  {pkg} (brew_formula)")
        tracker.increment("packages_to_uninstall")

    # Settings simulation
    output.info("Would apply 5 system settings")
    output.verbose("  com.apple.dock.autohide = true")
    output.verbose("  com.apple.finder.AppleShowAllFiles = true")
    output.verbose("  NSGlobalDomain.KeyRepeat = 2")
    tracker.increment("settings_applied", 5)

    # Add some warnings for realism
    tracker.add_warning("No scroll file found for custom-package")
    tracker.add_warning("Setting requires restart to take effect")

    # Command completion with summary
    summary = tracker.get_summary()
    summary.update(
        {
            "packages_found": 15,
            "packages_to_install": len(packages_to_install),
            "packages_to_uninstall": len(packages_to_remove),
        }
    )
    output.command_complete(summary)


def demo_tables_and_panels():
    """Demonstrate Rich table and panel capabilities."""
    print("\n" + "=" * 60)
    print("TABLES AND PANELS")
    print("=" * 60)

    output = OutputManager(verbose=False)

    # Table demo
    headers = ["Package", "Version", "Source"]
    rows = [
        ["git", "2.39.0", "brew_formula"],
        ["node", "18.16.0", "brew_formula"],
        ["docker", "4.19.0", "brew_cask"],
        ["xcode", "14.3", "macstore"],
    ]

    output.table("Installed Packages", headers, rows)

    # Panel demo
    output.panel(
        "Configuration file validated successfully\nAll package definitions are valid\nSystem settings schema verified",
        title="Validation Results",
        style="green",
    )


def demo_error_handling():
    """Show professional error reporting."""
    print("\n" + "=" * 60)
    print("ERROR HANDLING")
    print("=" * 60)

    output = OutputManager(verbose=True)
    tracker = OperationTracker()

    output.command_start("install", "Installing development environment")

    # Simulate some errors
    tracker.add_error("Package 'nonexistent-package' not found in repositories")
    tracker.add_error("Insufficient permissions to install system package")
    tracker.add_warning("Package 'legacy-tool' is deprecated")

    # Show error details in verbose mode
    output.error("Installation failed for some packages")
    output.verbose("Details: Repository timeout after 30 seconds")
    output.verbose("Suggestion: Check network connectivity and try again")

    # Final summary with errors
    summary = tracker.get_summary()
    output.command_complete(summary)


def demo_quiet_mode():
    """Demonstrate minimal output in quiet mode."""
    print("\n" + "=" * 60)
    print("QUIET MODE")
    print("=" * 60)

    print("--- Normal Mode ---")
    output_normal = OutputManager(verbose=False, quiet=False)
    output_normal.info("Processing 5 packages")
    output_normal.success("All packages processed")

    print("\n--- Quiet Mode ---")
    output_quiet = OutputManager(verbose=False, quiet=True)
    output_quiet.info("Processing 5 packages")  # Won't show
    output_quiet.success("All packages processed")  # Won't show
    print("(No output in quiet mode - only errors would show)")


def main():
    """Run all demonstrations."""
    print("🎨 Aether Rich Output Demonstrations")
    print("=" * 60)
    print("Showcasing professional, compact CLI output with minimal emojis")

    demo_basic_messages()
    demo_verbose_mode()
    demo_progress_tracking()
    demo_command_workflow()
    demo_tables_and_panels()
    demo_error_handling()
    demo_quiet_mode()

    print("\n" + "=" * 60)
    print("KEY IMPROVEMENTS")
    print("=" * 60)
    print("✓ Professional panels for command headers")
    print("✓ Rich progress bars with contextual descriptions")
    print("✓ Structured summary tables for operation results")
    print("✓ Minimal emoji usage (only ✓, ✗, !, i, -)")
    print("✓ Clean verbose mode with detailed information")
    print("✓ Consistent color coding and typography")
    print("✓ Compact output focused on current operations")
    print("✓ Dry-run mode clearly distinguished")
    print()
    print("🔧 Usage in Aether CLI:")
    print("  aether init --verbose     # Detailed initialization")
    print("  aether sync --dry-run     # Preview changes")
    print("  aether settings --get <key>  # Professional setting display")
    print("  aether validate-scroll <name>  # Clean validation output")


if __name__ == "__main__":
    main()
