import json
import subprocess
from pathlib import Path

import typer
import yaml
from pydantic import ValidationError

from .constants import (
    YAML_EXTENSION,
    InstallType,
    get_config_file_path,
    get_scrolls_directory,
    get_state_file_path,
)
from .core.output import (
    get_operation_tracker,
    get_output_manager,
)
from .core.state_generator import bootstrap_state
from .core.system_settings import SystemSettingsManager
from .schemas.config_schema import Config
from .schemas.scroll_schema import Scroll

app = typer.Typer(help="Aether CLI - declarative macOS package manager")


def get_state_file() -> Path:
    """Get the path to the state file."""
    return get_state_file_path()


def get_config_file() -> Path:
    """Get the path to the config file."""
    return get_config_file_path()


def scroll_exists(package_name: str) -> bool:
    """Check if a scroll file exists for the given package name."""
    scrolls_dir = get_scrolls_directory()
    return (scrolls_dir / f"{package_name}{YAML_EXTENSION}").exists()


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

    with output.progress_context("Initializing system state") as steps:
        # Step 1: Refresh state from current system
        with steps.step("Scanning system for installed packages"):
            if state_file.exists():
                output.verbose("Removing existing state file")
                state_file.unlink()
            bootstrap_state()

        # Step 2: Load and process current state
        with steps.step("Processing discovered packages"):
            with open(state_file, "r") as f:
                state_data = json.load(f)
            apps = state_data.get("apps", {})

            manageable_count = 0
            for name, info in apps.items():
                if info["install_type"] in [
                    InstallType.BREW_FORMULA,
                    InstallType.BREW_CASK,
                    InstallType.MACSTORE,
                ]:
                    info["managed_by_aether"] = True
                    manageable_count += 1

        # Step 3: Update state file
        with steps.step("Updating state tracking"):
            with open(state_file, "w") as f:
                json.dump({"apps": apps}, f, indent=2)

        # Step 4: Generate configuration
        with steps.step("Generating aether.yaml configuration"):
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

                # Show inline warnings for missing scrolls
                if missing_scrolls:
                    for name in missing_scrolls:
                        tracker.add_warning(f"No scroll file found for {name}")
                        output.warning_inline(f"missing scroll for {name}")
            else:
                output.error("Initialization cancelled")
                raise typer.Exit(code=1)

    # Show completion summary
    summary = tracker.get_summary()
    summary["installed"] = len(packages)  # packages configured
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

    with output.progress_context("Analyzing system state") as steps:
        # Step 1: Refresh state from current system
        with steps.step("Scanning system for current packages"):
            if state_file.exists():
                output.verbose("Removing existing state file")
                state_file.unlink()
            bootstrap_state()

        # Step 2: Load and process current state
        with steps.step("Loading system state"):
            with open(state_file, "r") as f:
                state_data = json.load(f)
            apps = state_data.get("apps", {})

            for name, info in apps.items():
                if info["install_type"] in [
                    InstallType.BREW_FORMULA,
                    InstallType.BREW_CASK,
                    InstallType.MACSTORE,
                ]:
                    info["managed_by_aether"] = True

        # Step 3: Load desired configuration
        with steps.step("Loading desired configuration"):
            config_data = load_config(config_file)
            desired_packages = {}
            for pkg in config_data.get("packages", []):
                desired_packages[pkg["name"]] = pkg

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
            with output.progress_context("Installing packages") as steps:
                with steps.step(f"Installing {len(packages_to_install)} packages"):
                    for pkg_name in packages_to_install:
                        pkg_config = desired_packages[pkg_name]
                        prefer = pkg_config.get("prefer", "brew_formula")

                        if install_package(pkg_name, prefer, pkg_config):
                            output.verbose(f"Installed {pkg_name}")
                        else:
                            output.verbose(f"Failed to install {pkg_name}")

    # Handle package uninstallations
    if packages_to_uninstall:
        if dry_run:
            output.info(f"Would uninstall {len(packages_to_uninstall)} packages:")
            for pkg_name in packages_to_uninstall:
                app_info = apps[pkg_name]
                output.verbose(f"  {pkg_name} ({app_info['install_type']})")
        else:
            with output.progress_context("Uninstalling packages") as steps:
                with steps.step(f"Uninstalling {len(packages_to_uninstall)} packages"):
                    for pkg_name in packages_to_uninstall:
                        app_info = apps[pkg_name]
                        install_type = app_info["install_type"]

                        if uninstall_package(pkg_name, install_type):
                            output.verbose(f"Uninstalled {pkg_name}")
                        else:
                            output.verbose(f"Failed to uninstall {pkg_name}")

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
        output.warning_inline(
            f"{len(missing_scrolls)} packages missing scroll files, check verbose output for details"
        )
        # for name in missing_scrolls:
        #     tracker.add_warning(f"No scroll file found for {name}")
        #     output.warning_inline(f"missing scroll for {name}")

    # Check if no changes were needed
    if (
        not packages_to_install
        and not packages_to_uninstall
        and not config_data.get("settings")
    ):
        output.info("System is already synchronized")

    # Show completion summary
    summary = tracker.get_summary()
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

    scrolls_dir = get_scrolls_directory()
    scroll_file = scrolls_dir / f"{scroll_name}{YAML_EXTENSION}"

    if not scroll_file.exists():
        output.error(f"Scroll file does not exist: {scroll_file}")
        raise typer.Exit(code=1)

    with output.progress_context("Validating scroll") as steps:
        with steps.step(f"Validating scroll '{scroll_name}'"):
            # Load scroll YAML
            with open(scroll_file, "r") as f:
                data = yaml.safe_load(f)

            try:
                Scroll.model_validate(data)
                tracker.stats["validation_success"] = True
            except ValidationError as e:
                output.verbose(str(e))
                tracker.add_error(f"Validation failed: {e}")
                raise typer.Exit(code=1)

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
            with output.progress_context("Applying system settings") as steps:
                with steps.step(f"Applying {setting_count} system settings"):
                    success = settings_manager.apply_settings(dict(macos_settings))
                    tracker.increment("settings_applied", setting_count)

                    if success:
                        output.verbose("System settings applied successfully")
                    else:
                        output.warning("Some system settings failed to apply")
                        tracker.add_warning("Some system settings failed to apply")

        summary = tracker.get_summary()
        output.command_complete(summary)

    except Exception as e:
        output.error(f"Failed to apply system settings: {e}")
        tracker.add_error(f"Failed to apply system settings: {e}")
        raise typer.Exit(code=1)


@app.command()
def add(
    package_name: str = typer.Argument(..., help="Name of the package to add"),
    package_manager: InstallType = typer.Option(
        None,
        "--pm",
        "--package-manager",
        help="Override package manager preference (brew_formula, brew_cask, macstore, dmg, manual)",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Show what would be done without making changes",
    ),
    is_verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Show detailed output",
    ),
):
    """
    Add a new package to the configuration file with automatic package manager selection.

    Uses preference tier list from aether.yaml settings to determine which package manager to use.
    If no preferences are configured, requires explicit --package-manager flag.
    """
    from .core.output import set_operation_tracker, set_output_manager

    # Initialize output management
    set_output_manager(verbose=is_verbose)
    set_operation_tracker()

    output = get_output_manager()
    tracker = get_operation_tracker()

    try:
        config_file = get_config_file()

        if not config_file.exists():
            output.error(
                "No aether.yaml configuration file found. Run 'aether init' first."
            )
            raise typer.Exit(code=1)

        # Load existing configuration
        with open(config_file, "r") as f:
            config_data = yaml.safe_load(f) or {}

        # Parse with Pydantic for validation
        try:
            config = Config(**config_data)
        except ValidationError as e:
            output.error(f"Invalid configuration file: {e}")
            raise typer.Exit(code=1)

        # Check if package already exists
        existing_packages = config.packages or []
        for pkg in existing_packages:
            if pkg.name.lower() == package_name.lower():
                output.error(
                    f"Package '{package_name}' already exists in configuration"
                )
                raise typer.Exit(code=1)

        # Determine package manager to use
        selected_pm = None

        if package_manager:
            # User explicitly specified package manager
            selected_pm = package_manager
            output.info(f"Using explicitly specified package manager: {selected_pm}")
        else:
            # Use preference system
            preferences = None
            if config.settings and config.settings.package_managers:
                preferences = config.settings.package_managers.preferences

            if not preferences:
                output.error(
                    "No package manager preferences configured and no --package-manager flag provided."
                )
                output.info("Either:")
                output.info(
                    "1. Add package manager preferences to your aether.yaml settings:"
                )
                output.info("   settings:")
                output.info("     package_managers:")
                output.info("       preferences:")
                output.info("         - brew_formula")
                output.info("         - brew_cask")
                output.info("         - macstore")
                output.info("2. Use --package-manager flag to specify explicitly")
                raise typer.Exit(code=1)

            # Try each preference in order
            for pm_preference in preferences:
                if _check_package_availability(package_name, pm_preference, output):
                    selected_pm = pm_preference
                    output.info(f"Found '{package_name}' available via {selected_pm}")
                    break

            if not selected_pm:
                output.error(
                    f"Package '{package_name}' not found in any configured package manager"
                )
                output.info("Available package managers tried (in order):")
                for pm in preferences:
                    output.info(f"  - {pm}")
                output.info(
                    "You can try specifying a different package manager with --package-manager"
                )
                raise typer.Exit(code=1)

        if dry_run:
            output.info(
                f"[DRY RUN] Would add package '{package_name}' with package manager '{selected_pm}'"
            )
            return

        # Add the new package to configuration
        new_package_data = {"name": package_name, "prefer": selected_pm}

        # Update the config data
        if "packages" not in config_data:
            config_data["packages"] = []

        config_data["packages"].append(new_package_data)

        # Write back to file
        with open(config_file, "w") as f:
            yaml.dump(config_data, f, default_flow_style=False, sort_keys=False)

        output.success(
            f"Added package '{package_name}' with preference '{selected_pm}' to configuration"
        )
        output.info("Run 'aether sync' to install the package")

        tracker.add_success(f"Added package '{package_name}'")
        summary = tracker.get_summary()
        output.command_complete(summary)

    except Exception as e:
        output.error(f"Failed to add package: {e}")
        tracker.add_error(f"Failed to add package: {e}")
        raise typer.Exit(code=1)


def _check_package_availability(
    package_name: str, package_manager: InstallType, output
) -> bool:
    """
    Check if a package is available in the specified package manager.
    Returns True if available, False otherwise.
    """
    try:
        if package_manager == InstallType.BREW_FORMULA:
            # Check if package exists as brew formula
            result = subprocess.run(
                ["brew", "search", "--formula", f"^{package_name}$"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            return result.returncode == 0 and package_name in result.stdout

        elif package_manager == InstallType.BREW_CASK:
            # Check if package exists as brew cask
            result = subprocess.run(
                ["brew", "search", "--cask", f"^{package_name}$"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            return result.returncode == 0 and package_name in result.stdout

        elif package_manager == InstallType.MACSTORE:
            # For Mac App Store, we can try to search via mas
            result = subprocess.run(
                ["mas", "search", package_name],
                capture_output=True,
                text=True,
                timeout=10,
            )
            # If mas command exists and finds results
            if result.returncode == 0 and result.stdout.strip():
                return True
            return False

        elif package_manager == InstallType.APT:
            # Check if package exists via apt-cache
            result = subprocess.run(
                ["apt-cache", "search", f"^{package_name}$"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            return result.returncode == 0 and package_name in result.stdout

        else:
            # For DMG and MANUAL, we can't easily check availability
            # so we'll assume it's available (user responsibility)
            output.verbose(
                f"Cannot check availability for {package_manager}, assuming available"
            )
            return True

    except subprocess.TimeoutExpired:
        output.verbose(
            f"Timeout checking {package_manager} for package '{package_name}'"
        )
        return False
    except FileNotFoundError:
        output.verbose(f"Command not found for {package_manager}")
        return False
    except Exception as e:
        output.verbose(f"Error checking {package_manager}: {e}")
        return False


def main():
    """Entry point for the CLI when installed as a package."""
    app()


if __name__ == "__main__":
    main()
