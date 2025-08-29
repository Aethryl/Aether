import json
import os
import subprocess
from pathlib import Path

import typer
import yaml
from pydantic import ValidationError

from schemas.scroll_schema import Scroll
from schemas.state_schema import InstallType
from state_generator import bootstrap_state

app = typer.Typer(help="Aether CLI - declarative macOS package manager")

# Scrolls directory
SCROLLS_DIR = Path(__file__).parent / "scrolls"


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
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return True
    except subprocess.CalledProcessError as e:
        typer.echo(f"❌ Failed to {description}: {e.stderr.strip()}")
        return False
    except FileNotFoundError:
        typer.echo(f"❌ Command not found: {cmd[0]}")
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
    if install_type == InstallType.BREW_FORMULA:
        # Check if already installed to avoid unnecessary reinstalls
        check_result = subprocess.run(
            ["brew", "list", pkg_name], capture_output=True, text=True
        )
        if check_result.returncode == 0:
            typer.echo(f"     ℹ️ {pkg_name} is already installed")
            return True

        return run_command(["brew", "install", pkg_name], f"install {pkg_name}")
    elif install_type == InstallType.BREW_CASK:
        # Check if already installed to avoid unnecessary reinstalls
        check_result = subprocess.run(
            ["brew", "list", "--cask", pkg_name], capture_output=True, text=True
        )
        if check_result.returncode == 0:
            typer.echo(f"     ℹ️ {pkg_name} is already installed")
            return True

        return run_command(
            ["brew", "install", "--cask", pkg_name], f"install {pkg_name}"
        )
    elif install_type == InstallType.MACSTORE:
        # For Mac App Store apps, we need the app_id
        # This would require scroll support or manual configuration
        typer.echo(f"⚠️ Mac App Store installation not yet implemented for {pkg_name}")
        return False
    else:
        typer.echo(f"⚠️ Unsupported install type: {install_type}")
        return False


def uninstall_package(pkg_name: str, install_type: str) -> bool:
    """
    Uninstall a package based on its install type.

    Args:
        pkg_name: Name of the package
        install_type: Installation method

    Returns:
        True if uninstallation succeeded, False otherwise
    """
    if install_type == InstallType.BREW_FORMULA:
        # Check if package is actually installed
        check_result = subprocess.run(
            ["brew", "list", pkg_name], capture_output=True, text=True
        )
        if check_result.returncode != 0:
            typer.echo(f"     ℹ️ {pkg_name} is not installed")
            return True

        return run_command(["brew", "uninstall", pkg_name], f"uninstall {pkg_name}")
    elif install_type == InstallType.BREW_CASK:
        # Check if cask is actually installed
        check_result = subprocess.run(
            ["brew", "list", "--cask", pkg_name], capture_output=True, text=True
        )
        if check_result.returncode != 0:
            typer.echo(f"     ℹ️ {pkg_name} is not installed")
            return True

        return run_command(
            ["brew", "uninstall", "--cask", pkg_name], f"uninstall {pkg_name}"
        )
    elif install_type == InstallType.MACSTORE:
        typer.echo(f"⚠️ Mac App Store uninstallation not yet implemented for {pkg_name}")
        return False
    else:
        typer.echo(f"⚠️ Unsupported install type: {install_type}")
        return False


@app.command()
def init(
    verbose: bool = typer.Option(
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
    state_file = get_state_file()
    config_file = get_config_file()

    # 1️⃣ Always refresh state.json from current system
    if state_file.exists():
        typer.echo("🔄 Refreshing state from current system...")
        state_file.unlink()  # Remove existing state to force refresh

    bootstrap_state()

    # 2️⃣ Load current state
    with open(state_file, "r") as f:
        state_data = json.load(f)

    apps = state_data.get("apps", {})

    # 3️⃣ Mark manageable packages as managed by Aether
    for name, info in apps.items():
        if info["install_type"] in [
            InstallType.BREW_FORMULA,
            InstallType.BREW_CASK,
            InstallType.MACSTORE,
        ]:
            info["managed_by_aether"] = True

    # 4️⃣ Update state.json with managed_by_aether flags
    with open(state_file, "w") as f:
        json.dump({"apps": apps}, f, indent=2)

    # 5️⃣ Create aether.yaml from current system
    packages = []
    missing_scrolls = []
    for name, info in apps.items():
        if info.get("managed_by_aether", False):
            if scroll_exists(name):
                packages.append({"name": name})
            else:
                packages.append({"name": name, "prefer": info["install_type"]})
                missing_scrolls.append(name)

    if not config_file.exists() or typer.confirm(f"{config_file} exists. Overwrite?"):
        config_file.parent.mkdir(parents=True, exist_ok=True)
        with open(config_file, "w") as f:
            yaml.dump({"packages": packages}, f, sort_keys=False)

        typer.echo(
            f"✅ Created {config_file} with {len(packages)} packages from current system"
        )
    else:
        typer.echo("⚠️ Skipped creating aether.yaml")

    # Report on missing scrolls (only in verbose mode)
    if missing_scrolls and verbose:
        typer.echo(f"⚠️ Missing scroll files for: {', '.join(missing_scrolls)}")

    typer.echo("✅ Initialization complete")


@app.command()
def sync(
    verbose: bool = typer.Option(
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
):
    """
    Synchronize system to match desired state in aether.yaml:
    - Refresh state.json from current system
    - Install packages missing from system
    - Uninstall packages not in desired state
    - Use --dry-run to preview changes without executing
    """
    state_file = get_state_file()
    config_file = get_config_file()

    if not config_file.exists():
        typer.echo(f"❌ {config_file} not found. Run 'aether init' first.")
        raise typer.Exit(code=1)

    # 1️⃣ Always refresh state.json from current system
    if state_file.exists():
        typer.echo("🔄 Refreshing state from current system...")
        state_file.unlink()  # Remove existing state to force refresh

    bootstrap_state()

    # 2️⃣ Load current state
    with open(state_file, "r") as f:
        state_data = json.load(f)

    apps = state_data.get("apps", {})

    # 3️⃣ Mark manageable packages as managed by Aether
    for name, info in apps.items():
        if info["install_type"] in [
            InstallType.BREW_FORMULA,
            InstallType.BREW_CASK,
            InstallType.MACSTORE,
        ]:
            info["managed_by_aether"] = True

    # 4️⃣ Load desired state from aether.yaml
    with open(config_file, "r") as f:
        config_data = yaml.safe_load(f)
        desired_packages = {}
        for pkg in config_data.get("packages", []):
            desired_packages[pkg["name"]] = pkg

    # 5️⃣ Compare desired vs current state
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

    # 6️⃣ Report and perform actions
    if packages_to_install:
        if dry_run:
            typer.echo(f"📦 Would install {len(packages_to_install)} packages:")
            for pkg_name in packages_to_install:
                pkg_config = desired_packages[pkg_name]
                prefer = pkg_config.get("prefer", "brew_formula")
                typer.echo(f"   • {pkg_name} (via {prefer}) [DRY RUN]")
        else:
            typer.echo(f"📦 Installing {len(packages_to_install)} packages:")
            install_success = 0
            for i, pkg_name in enumerate(packages_to_install, 1):
                pkg_config = desired_packages[pkg_name]
                prefer = pkg_config.get("prefer", "brew_formula")
                typer.echo(
                    f"   [{i}/{len(packages_to_install)}] Installing {pkg_name} (via {prefer})..."
                )

                if install_package(pkg_name, prefer, pkg_config):
                    typer.echo(f"     ✅ Successfully installed {pkg_name}")
                    install_success += 1
                else:
                    typer.echo(f"     ❌ Failed to install {pkg_name}")

            if install_success == len(packages_to_install):
                typer.echo(
                    f"📦 Installation complete: All {install_success} packages installed successfully"
                )
            else:
                typer.echo(
                    f"📦 Installation complete: {install_success}/{len(packages_to_install)} successful"
                )

    if packages_to_uninstall:
        if dry_run:
            typer.echo(f"🗑️ Would uninstall {len(packages_to_uninstall)} packages:")
            for pkg_name in packages_to_uninstall:
                app_info = apps[pkg_name]
                typer.echo(f"   • {pkg_name} ({app_info['install_type']}) [DRY RUN]")
        else:
            typer.echo(f"🗑️ Uninstalling {len(packages_to_uninstall)} packages:")
            uninstall_success = 0
            for i, pkg_name in enumerate(packages_to_uninstall, 1):
                app_info = apps[pkg_name]
                install_type = app_info["install_type"]
                typer.echo(
                    f"   [{i}/{len(packages_to_uninstall)}] Uninstalling {pkg_name} ({install_type})..."
                )

                if uninstall_package(pkg_name, install_type):
                    typer.echo(f"     ✅ Successfully uninstalled {pkg_name}")
                    uninstall_success += 1
                else:
                    typer.echo(f"     ❌ Failed to uninstall {pkg_name}")

            if uninstall_success == len(packages_to_uninstall):
                typer.echo(
                    f"🗑️ Uninstallation complete: All {uninstall_success} packages uninstalled successfully"
                )
            else:
                typer.echo(
                    f"🗑️ Uninstallation complete: {uninstall_success}/{len(packages_to_uninstall)} successful"
                )

    if packages_to_install or packages_to_uninstall:
        if dry_run:
            typer.echo(
                "\n💡 Remove --dry-run flag to actually install/uninstall packages"
            )
    else:
        typer.echo("✅ System is already synchronized with desired state")

    # 7️⃣ Update state.json with managed_by_aether flags
    with open(state_file, "w") as f:
        json.dump({"apps": apps}, f, indent=2)

    # 8️⃣ Report on missing scrolls (only in verbose mode)
    if missing_scrolls and verbose:
        typer.echo(f"⚠️ Missing scroll files for: {', '.join(missing_scrolls)}")

    typer.echo("✅ Synchronization complete")


@app.command("validate-scroll")
def validate_scroll(scroll_name: str):
    """
    Validate that a scroll exists and conforms to the Scroll schema
    """
    scroll_file = SCROLLS_DIR / f"{scroll_name}.yaml"

    if not scroll_file.exists():
        typer.echo(f"❌ Scroll file does not exist: {scroll_file}")
        raise typer.Exit(code=1)

    # Load scroll YAML
    with open(scroll_file, "r") as f:
        data = yaml.safe_load(f)

    try:
        Scroll.model_validate(data)
        typer.echo(f"✅ Scroll '{scroll_name}' is valid")
    except ValidationError as e:
        typer.echo(f"❌ Scroll '{scroll_name}' validation failed:\n{e}")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
