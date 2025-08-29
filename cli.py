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
def init():
    """
    Initialize Aether:
    - Bootstrap state.json
    - Generate aether.yaml with package names
    - Validate that a scroll exists for each package
    """
    state_file = get_state_file()
    config_file = get_config_file()

    # 1️⃣ Bootstrap state.json
    bootstrap_state()

    # 2️⃣ Load state
    with open(state_file, "r") as f:
        state_data = json.load(f)

    apps = state_data.get("apps", {})

    # 3️⃣ Collect packages and mark managed_by_aether
    packages = []
    missing_scrolls = []

    for name, info in apps.items():
        if info["install_type"] in [
            InstallType.BREW_FORMULA,
            InstallType.BREW_CASK,
            InstallType.MACSTORE,
        ]:
            info["managed_by_aether"] = True
            if scroll_exists(name):
                packages.append({"name": name})
            else:
                packages.append({"name": name, "prefer": info["install_type"]})
                missing_scrolls.append(name)

    # 4️⃣ Write aether.yaml
    if not config_file.exists():
        config_file.parent.mkdir(parents=True, exist_ok=True)
        yaml.dump({"packages": packages}, config_file.open("w"), sort_keys=False)
        typer.echo(f"✅ Created {config_file} with {len(packages)} packages")
    else:
        typer.echo(f"⚠️ {config_file} already exists. Skipping YAML creation.")

    # 5️⃣ Update state.json
    with open(state_file, "w") as f:
        json.dump({"apps": apps}, f, indent=2)
    typer.echo("✅ Updated state.json with managed_by_aether flags")

    # 6️⃣ Report missing scrolls
    if missing_scrolls:
        typer.echo(f"⚠️ Missing scroll files for: {', '.join(missing_scrolls)}")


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
        scroll = Scroll.model_validate(data)
        typer.echo(f"✅ Scroll '{scroll_name}' is valid")
    except ValidationError as e:
        typer.echo(f"❌ Scroll '{scroll_name}' validation failed:\n{e}")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
