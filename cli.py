import json
import os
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


@app.command()
def sync(
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Show detailed output including missing scroll warnings",
    ),
):
    """
    Synchronize Aether with desired state:
    - Refresh state.json from current system
    - Compare aether.yaml (desired) with current state
    - Install missing packages (dry-run)
    - Report on missing scroll files (with --verbose)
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

    # 5️⃣ Load desired state from aether.yaml
    desired_packages = {}
    packages_to_install = []

    if not config_file.exists():
        # First run - create aether.yaml from current system
        packages = []
        missing_scrolls = []
        for name, info in apps.items():
            if info.get("managed_by_aether", False):
                if scroll_exists(name):
                    packages.append({"name": name})
                else:
                    packages.append({"name": name, "prefer": info["install_type"]})
                    missing_scrolls.append(name)

        config_file.parent.mkdir(parents=True, exist_ok=True)
        with open(config_file, "w") as f:
            yaml.dump({"packages": packages}, f, sort_keys=False)

        typer.echo(
            f"✅ Created {config_file} with {len(packages)} packages from current system"
        )

        # Report on missing scrolls for first run (only in verbose mode)
        if missing_scrolls and verbose:
            typer.echo(f"⚠️ Missing scroll files for: {', '.join(missing_scrolls)}")
    else:
        # Load existing desired state
        with open(config_file, "r") as f:
            config_data = yaml.safe_load(f)
            for pkg in config_data.get("packages", []):
                desired_packages[pkg["name"]] = pkg

        # 6️⃣ Compare desired vs current state
        missing_scrolls = []
        for pkg_name, pkg_config in desired_packages.items():
            if pkg_name not in apps:
                # Package is desired but not installed
                packages_to_install.append(pkg_name)

            # Check for missing scroll
            if not scroll_exists(pkg_name):
                missing_scrolls.append(pkg_name)

        # 7️⃣ Install missing packages (dry-run)
        if packages_to_install:
            typer.echo(f"📦 Found {len(packages_to_install)} packages to install:")
            for pkg_name in packages_to_install:
                pkg_config = desired_packages[pkg_name]
                prefer = pkg_config.get("prefer", "brew_formula")
                typer.echo(f"   • {pkg_name} (via {prefer}) [DRY RUN]")
            typer.echo("\n💡 Run with --install flag to actually install packages")
        else:
            typer.echo("✅ All desired packages are already installed")

        # 8️⃣ Report on missing scrolls (only in verbose mode)
        if missing_scrolls and verbose:
            typer.echo(f"⚠️ Missing scroll files for: {', '.join(missing_scrolls)}")

    typer.echo("✅ State synchronization complete")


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
    Initialize Aether (alias for sync command).
    Kept for backward compatibility.
    """
    sync(verbose=verbose)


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
