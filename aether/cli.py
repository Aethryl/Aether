import json
import os
import subprocess
from pathlib import Path

import typer
import yaml
from pydantic import ValidationError

from .core.output import (
    get_operation_tracker,
    get_output_manager,
)
from .core.state_generator import bootstrap_state
from .core.system_settings import SystemSettingsManager
from .schemas.config_schema import Config
from .schemas.scroll_schema import Scroll
from .schemas.state_schema import InstallType

app = typer.Typer(help="Aether CLI - declarative macOS package manager")

# Scrolls directory
SCROLLS_DIR = Path(__file__).parent / "data" / "scrolls"


def get_state_file() -> Path:
    if os.getenv("DEV_DIR", "").lower() in ["true", "1", "yes"]:
        return Path.cwd() / "state.json"
    return Path.home() / ".config/aether/state.json"


def get_config_file() -> Path:
    if os.getenv("DEV_DIR", "").lower() in ["true", "1", "yes"]:
        return Path.cwd() / "aether.yaml"
    return Path.home() / ".config/aether/aether.yaml"


def scroll_exists(package_name: str) -> bool:
    return (SCROLLS_DIR / f"{package_name}.yaml").exists()


def run_command(cmd: list[str], description: str = "") -> bool:
    """
    Run a command and return success status.

    Args:
        cmd: Command and arguments as a list
        description: Description for error messages

    Returns:
        True if command succeeded, False otherwise
    """
    output = get_output_manager()

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return True
    except subprocess.CalledProcessError as e:
        error_msg = (
            f"Failed to {description}: {e.stderr.strip()}"
            if description
            else f"Command failed: {e.stderr.strip()}"
        )
        output.verbose(f"Command: {' '.join(cmd)}")
        output.verbose(f"Error: {error_msg}")
        get_operation_tracker().add_error(error_msg)
        return False
    except FileNotFoundError:
        error_msg = f"Command not found: {cmd[0]}"
        output.verbose(error_msg)
        get_operation_tracker().add_error(error_msg)
        return False


def install_package(pkg_name: str, install_type: str, pkg_config: dict) -> bool:
    """
    Install a package based on its install type.

    Args:
        pkg_name: Name of the package
        install_type: Installation method (brew_formula, brew_cask, macstore)
        pkg_config: Package configuration from aether.yaml

    Returns:
        True if installation succeeded, False otherwise
    """
    output = get_output_manager()
    tracker = get_operation_tracker()

    if install_type == InstallType.BREW_FORMULA:
        # Check if already installed to avoid unnecessary reinstalls
        check_result = subprocess.run(
            ["brew", "list", pkg_name], capture_output=True, text=True
        )
        if check_result.returncode == 0:
            output.skipped(f"{pkg_name} already installed")
            tracker.increment("skipped")
            return True

        success = run_command(["brew", "install", pkg_name], f"install {pkg_name}")
        if success:
            tracker.increment("installed")
        return success

    elif install_type == InstallType.BREW_CASK:
        # Check if already installed to avoid unnecessary reinstalls
        check_result = subprocess.run(
            ["brew", "list", "--cask", pkg_name], capture_output=True, text=True
        )
        if check_result.returncode == 0:
            output.skipped(f"{pkg_name} already installed")
            tracker.increment("skipped")
            return True

        success = run_command(
            ["brew", "install", "--cask", pkg_name], f"install {pkg_name}"
        )
        if success:
            tracker.increment("installed")
        return success

    elif install_type == InstallType.MACSTORE:
        # For Mac App Store apps, we need the app_id
        # This would require scroll support or manual configuration
        output.warning(f"Mac App Store installation not yet implemented for {pkg_name}")
        tracker.add_warning(f"Mac App Store installation not implemented: {pkg_name}")
        return False
    else:
        output.error(f"Unsupported install type: {install_type}")
        tracker.add_error(f"Unsupported install type: {install_type}")
        return False


def uninstall_package(pkg_name: str, install_type: str) -> bool:
    """
    Uninstall a package based on its install type.

    Args:
        pkg_name: Name of the package
        install_type: Installation method used

    Returns:
        True if uninstallation succeeded, False otherwise
    """
    output = get_output_manager()
    tracker = get_operation_tracker()

    if install_type == InstallType.BREW_FORMULA:
        # Check if actually installed first
        check_result = subprocess.run(
            ["brew", "list", pkg_name], capture_output=True, text=True
        )
        if check_result.returncode != 0:
            output.skipped(f"{pkg_name} not installed")
            tracker.increment("skipped")
            return True

        success = run_command(["brew", "uninstall", pkg_name], f"uninstall {pkg_name}")
        if success:
            tracker.increment("uninstalled")
        return success

    elif install_type == InstallType.BREW_CASK:
        # Check if actually installed first
        check_result = subprocess.run(
            ["brew", "list", "--cask", pkg_name], capture_output=True, text=True
        )
        if check_result.returncode != 0:
            output.skipped(f"{pkg_name} not installed")
            tracker.increment("skipped")
            return True

        success = run_command(
            ["brew", "uninstall", "--cask", pkg_name], f"uninstall {pkg_name}"
        )
        if success:
            tracker.increment("uninstalled")
        return success

    elif install_type == InstallType.MACSTORE:
        output.warning(
            f"Mac App Store uninstallation not yet implemented for {pkg_name}"
        )
        tracker.add_warning(f"Mac App Store uninstallation not implemented: {pkg_name}")
        return False
    else:
        output.error(f"Unsupported install type for uninstall: {install_type}")
        tracker.add_error(f"Unsupported install type for uninstall: {install_type}")
        return False


def load_config(config_file: Path) -> dict:
    """Load and validate configuration from aether.yaml."""
    if not config_file.exists():
        return {}

    with open(config_file, "r") as f:
        config_data = yaml.safe_load(f) or {}

    # Validate against schema
    try:
        Config.model_validate(config_data)
    except ValidationError as e:
        typer.echo(f"❌ Configuration validation failed: {e}")
        raise typer.Exit(code=1)

    return config_data


@app.command()
def init(
    is_verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Show detailed output including missing scroll warnings",
    ),
):
    """
    Initialize Aether by bootstrapping configuration from current system:
    - Refresh state.json from current system
    - Generate aether.yaml with currently installed packages
    - Mark packages as managed by Aether based on install type
    """
    from .core.output import set_operation_tracker, set_output_manager

    # Initialize output management
    set_output_manager(verbose=is_verbose)
    set_operation_tracker()

    output = get_output_manager()
    tracker = get_operation_tracker()

    output.command_start("init", "Initialize configuration from current system")

    state_file = get_state_file()
    config_file = get_config_file()

    with output.progress_context("Initializing system state", total=5) as progress:
        task = progress.add_task("Scanning system", total=5)

        # Step 1: Refresh state from current system
        if state_file.exists():
            output.verbose("Removing existing state file")
            state_file.unlink()

        progress.update(task, description="Bootstrapping state")
        bootstrap_state()
        progress.advance(task)

        # Step 2: Load current state
        progress.update(task, description="Loading system state")
        with open(state_file, "r") as f:
            state_data = json.load(f)
        apps = state_data.get("apps", {})
        progress.advance(task)

        # Step 3: Mark manageable packages as managed by Aether
        progress.update(task, description="Processing packages")
        manageable_count = 0
        for name, info in apps.items():
            if info["install_type"] in [
                InstallType.BREW_FORMULA,
                InstallType.BREW_CASK,
                InstallType.MACSTORE,
            ]:
                info["managed_by_aether"] = True
                manageable_count += 1
        progress.advance(task)

        # Step 4: Update state.json with managed_by_aether flags
        progress.update(task, description="Updating state file")
        with open(state_file, "w") as f:
            json.dump({"apps": apps}, f, indent=2)
        progress.advance(task)

        # Step 5: Create aether.yaml from current system
        progress.update(task, description="Generating configuration")
        packages = []
        missing_scrolls = []
        for name, info in apps.items():
            if info.get("managed_by_aether", False):
                if scroll_exists(name):
                    packages.append({"name": name})
                else:
                    packages.append({"name": name, "prefer": info["install_type"]})
                    missing_scrolls.append(name)

        if not config_file.exists() or typer.confirm(
            f"{config_file} exists. Overwrite?"
        ):
            config_file.parent.mkdir(parents=True, exist_ok=True)
            with open(config_file, "w") as f:
                yaml.dump({"packages": packages}, f, sort_keys=False)

            tracker.stats["packages_found"] = len(packages)
            tracker.stats["manageable_packages"] = manageable_count

            if missing_scrolls:
                for name in missing_scrolls:
                    tracker.add_warning(f"No scroll file found for {name}")

                output.warning(f"{len(missing_scrolls)} packages missing scroll files")
                for name in missing_scrolls:
                    output.verbose(f"Missing scroll: {name}")
        else:
            output.error("Initialization cancelled")
            raise typer.Exit(code=1)

        progress.advance(task)

    # Show completion summary
    summary = tracker.get_summary()
    summary["packages_configured"] = len(packages)
    output.command_complete(summary)


@app.command()
def sync(
    is_verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Show detailed output including missing scroll warnings",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Preview changes without actually installing/uninstalling packages",
    ),
    skip_settings: bool = typer.Option(
        False,
        "--skip-settings",
        help="Skip applying system settings",
    ),
):
    """
    Synchronize system to match desired state in aether.yaml:
    - Refresh state.json from current system
    - Install packages missing from system
    - Uninstall packages not in desired state
    - Use --dry-run to preview changes without executing
    """
    from .core.output import set_operation_tracker, set_output_manager

    # Initialize output management
    set_output_manager(verbose=is_verbose)
    set_operation_tracker()

    output = get_output_manager()
    tracker = get_operation_tracker()

    output.command_start("sync", "Synchronize system to match desired state")

    if dry_run:
        output.dry_run_warning()

    state_file = get_state_file()
    config_file = get_config_file()

    if not config_file.exists():
        output.error(f"{config_file} not found. Run 'aether init' first.")
        raise typer.Exit(code=1)

    with output.progress_context("Analyzing system state", total=4) as progress:
        task = progress.add_task("Preparing", total=4)

        # Step 1: Refresh state from current system
        if state_file.exists():
            output.verbose("Removing existing state file")
            state_file.unlink()

        progress.update(task, description="Scanning system")
        bootstrap_state()
        progress.advance(task)

        # Step 2: Load current state
        progress.update(task, description="Loading state")
        with open(state_file, "r") as f:
            state_data = json.load(f)
        apps = state_data.get("apps", {})
        progress.advance(task)

        # Step 3: Mark manageable packages as managed by Aether
        progress.update(task, description="Processing packages")
        for name, info in apps.items():
            if info["install_type"] in [
                InstallType.BREW_FORMULA,
                InstallType.BREW_CASK,
                InstallType.MACSTORE,
            ]:
                info["managed_by_aether"] = True
        progress.advance(task)

        # Step 4: Load desired state from aether.yaml
        progress.update(task, description="Loading configuration")
        config_data = load_config(config_file)
        desired_packages = {}
        for pkg in config_data.get("packages", []):
            desired_packages[pkg["name"]] = pkg
        progress.advance(task)

    # Compare desired vs current state
    packages_to_install = []
    packages_to_uninstall = []
    missing_scrolls = []

    # Find packages to install (desired but not installed)
    for pkg_name, pkg_config in desired_packages.items():
        if pkg_name not in apps:
            packages_to_install.append(pkg_name)

        # Check for missing scroll
        if not scroll_exists(pkg_name):
            missing_scrolls.append(pkg_name)

    # Find packages to uninstall (installed and managed by Aether but not desired)
    for app_name, app_info in apps.items():
        if (
            app_info.get("managed_by_aether", False)
            and app_name not in desired_packages
        ):
            packages_to_uninstall.append(app_name)

    # Handle package installations
    if packages_to_install:
        if dry_run:
            output.info(f"Would install {len(packages_to_install)} packages:")
            for pkg_name in packages_to_install:
                pkg_config = desired_packages[pkg_name]
                prefer = pkg_config.get("prefer", "brew_formula")
                output.verbose(f"  {pkg_name} (via {prefer})")
        else:
            with output.progress_context(
                "Installing packages", total=len(packages_to_install)
            ) as progress:
                task = progress.add_task("Installing", total=len(packages_to_install))

                for pkg_name in packages_to_install:
                    pkg_config = desired_packages[pkg_name]
                    prefer = pkg_config.get("prefer", "brew_formula")

                    progress.update(task, description=f"Installing {pkg_name}")

                    if install_package(pkg_name, prefer, pkg_config):
                        output.verbose(f"Installed {pkg_name}")
                    else:
                        output.verbose(f"Failed to install {pkg_name}")

                    progress.advance(task)

    # Handle package uninstallations
    if packages_to_uninstall:
        if dry_run:
            output.info(f"Would uninstall {len(packages_to_uninstall)} packages:")
            for pkg_name in packages_to_uninstall:
                app_info = apps[pkg_name]
                output.verbose(f"  {pkg_name} ({app_info['install_type']})")
        else:
            with output.progress_context(
                "Uninstalling packages", total=len(packages_to_uninstall)
            ) as progress:
                task = progress.add_task(
                    "Uninstalling", total=len(packages_to_uninstall)
                )

                for pkg_name in packages_to_uninstall:
                    app_info = apps[pkg_name]
                    install_type = app_info["install_type"]

                    progress.update(task, description=f"Uninstalling {pkg_name}")

                    if uninstall_package(pkg_name, install_type):
                        output.verbose(f"Uninstalled {pkg_name}")
                    else:
                        output.verbose(f"Failed to uninstall {pkg_name}")

                    progress.advance(task)

    # Handle system settings
    if not skip_settings and config_data.get("settings"):
        try:
            settings_manager = SystemSettingsManager()
            macos_settings = config_data["settings"].get("macos", {})

            if macos_settings:
                setting_count = sum(
                    len(settings) for settings in macos_settings.values()
                )

                if dry_run:
                    output.info(f"Would apply {setting_count} system settings")
                    for domain, settings in macos_settings.items():
                        for key, value in settings.items():
                            output.verbose(f"  {domain}.{key} = {value}")
                else:
                    with output.progress_context(
                        "Applying system settings", total=None
                    ) as progress:
                        task = progress.add_task("Applying settings")

                        success = settings_manager.apply_settings(macos_settings)
                        tracker.increment("settings_applied", setting_count)

                        if success:
                            output.verbose("System settings applied successfully")
                        else:
                            output.warning("Some system settings failed to apply")
                            tracker.add_warning("Some system settings failed to apply")

                        progress.update(task, description="Settings complete")
        except Exception as e:
            error_msg = f"System settings error: {e}"
            output.error(error_msg)
            tracker.add_error(error_msg)
            import traceback

            output.verbose(traceback.format_exc())

    # Handle missing scrolls
    if missing_scrolls:
        for name in missing_scrolls:
            tracker.add_warning(f"No scroll file found for {name}")

        output.warning(f"{len(missing_scrolls)} packages missing scroll files")
        for name in missing_scrolls:
            output.verbose(f"Missing scroll: {name}")

    # Check if no changes were needed
    if (
        not packages_to_install
        and not packages_to_uninstall
        and not config_data.get("settings")
    ):
        output.info("System is already synchronized")

    # Show completion summary
    summary = tracker.get_summary()
    summary["packages_to_install"] = len(packages_to_install)
    summary["packages_to_uninstall"] = len(packages_to_uninstall)
    output.command_complete(summary)


@app.command("validate-scroll")
def validate_scroll(scroll_name: str):
    """
    Validate that a scroll exists and conforms to the Scroll schema
    """
    from .core.output import set_operation_tracker, set_output_manager

    # Initialize output management
    set_output_manager()
    set_operation_tracker()

    output = get_output_manager()
    tracker = get_operation_tracker()

    output.command_start("validate-scroll", f"Validating scroll '{scroll_name}'")

    scroll_file = SCROLLS_DIR / f"{scroll_name}.yaml"

    if not scroll_file.exists():
        output.error(f"Scroll file does not exist: {scroll_file}")
        raise typer.Exit(code=1)

    with output.progress_context("Validating scroll", total=None) as progress:
        task = progress.add_task("Loading and validating")

        # Load scroll YAML
        with open(scroll_file, "r") as f:
            data = yaml.safe_load(f)

        try:
            Scroll.model_validate(data)
            output.success(f"Scroll '{scroll_name}' is valid")
            tracker.stats["validation_success"] = True
        except ValidationError as e:
            output.error(f"Scroll '{scroll_name}' validation failed")
            output.verbose(str(e))
            tracker.add_error(f"Validation failed: {e}")
            raise typer.Exit(code=1)

        progress.update(task, description="Validation complete")

    summary = tracker.get_summary()
    output.command_complete(summary)


@app.command("settings")
def settings_command(
    list_common: bool = typer.Option(
        False,
        "--list-common",
        help="List common macOS settings for reference",
    ),
    get: str = typer.Option(
        None,
        "--get",
        help="Get current value of a setting (format: domain.key)",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Preview settings that would be applied",
    ),
    is_verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Show detailed output",
    ),
):
    """
    Manage system settings.
    """
    from .core.output import set_operation_tracker, set_output_manager
    from .core.system_settings import print_common_settings

    # Initialize output management
    set_output_manager(verbose=is_verbose)
    set_operation_tracker()

    output = get_output_manager()
    tracker = get_operation_tracker()

    if list_common:
        output.command_start("settings", "Listing common macOS settings")
        print_common_settings()
        return

    if get:
        output.command_start("settings", f"Getting setting value for '{get}'")

        if "." not in get:
            output.error("Setting format should be 'domain.key'")
            raise typer.Exit(code=1)

        domain, key = get.rsplit(".", 1)
        settings_manager = SystemSettingsManager()

        try:
            value = settings_manager.get_current_setting(domain, key)
            if value is not None:
                output.info(f"{get} = {value}")
                tracker.stats["setting_retrieved"] = True
            else:
                output.warning(f"{get} = (not set or not found)")
                tracker.add_warning(f"Setting not found: {get}")
        except Exception as e:
            output.error(f"Failed to get setting: {e}")
            tracker.add_error(f"Failed to get setting: {e}")
            raise typer.Exit(code=1)

        summary = tracker.get_summary()
        output.command_complete(summary)
        return

    # Apply settings from aether.yaml
    output.command_start("settings", "Applying system settings from configuration")

    if dry_run:
        output.dry_run_warning()

    config_file = get_config_file()
    config_data = load_config(config_file)

    settings_data = config_data.get("settings", {})
    macos_settings = settings_data.get("macos", {})

    if not macos_settings:
        output.info("No macOS settings found in aether.yaml")
        output.info(
            "Add a 'settings' section with 'macos' settings to configure your system"
        )
        output.info("Use --list-common to see available settings")
        return

    settings_manager = SystemSettingsManager()

    try:
        setting_count = sum(len(settings) for settings in macos_settings.values())

        if dry_run:
            output.info(f"Would apply {setting_count} system settings")
            for domain, settings in macos_settings.items():
                for key, value in settings.items():
                    output.verbose(f"  {domain}.{key} = {value}")
        else:
            with output.progress_context(
                "Applying system settings", total=None
            ) as progress:
                task = progress.add_task("Applying settings")

                success = settings_manager.apply_settings(dict(macos_settings))
                tracker.increment("settings_applied", setting_count)

                if success:
                    output.verbose("System settings applied successfully")
                else:
                    output.warning("Some system settings failed to apply")
                    tracker.add_warning("Some system settings failed to apply")

                progress.update(task, description="Settings complete")

        summary = tracker.get_summary()
        output.command_complete(summary)

    except Exception as e:
        output.error(f"Failed to apply system settings: {e}")
        tracker.add_error(f"Failed to apply system settings: {e}")
        raise typer.Exit(code=1)


def main():
    """Entry point for the CLI when installed as a package."""
    app()


if __name__ == "__main__":
    main()
