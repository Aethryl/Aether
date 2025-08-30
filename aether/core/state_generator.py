"""
Bootstrap a state.json file by scanning macOS for installed apps/packages.
If state.json already exists, do nothing.

DEV_DIR=True → use ./state.json in the current working directory.
"""

import json
import os
import plistlib
import subprocess
from pathlib import Path

from ..schemas.state_schema import InstallType

# Check environment variable
if os.getenv("DEV_DIR", "").lower() in ["true", "1", "yes"]:
    print("Using ./state.json")
    STATE_FILE = Path.cwd() / "state.json"
else:
    STATE_FILE = Path.home() / ".config" / "aether" / "state.json"


def run_cmd(cmd: list[str]) -> str:
    try:
        return subprocess.check_output(cmd, text=True).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return ""


def has_cmd(cmd: str) -> bool:
    return (
        subprocess.call(
            ["which", cmd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        == 0
    )


def discover_brew() -> dict:
    """Detect Homebrew formulae and casks explicitly installed by the user."""
    apps = {}

    # --- FORMULAE ---
    all_formulae = run_cmd(["brew", "list", "--formula", "--versions"]).splitlines()
    deps_formulae = run_cmd(
        ["brew", "list", "--formula", "--installed-as-dependency"]
    ).splitlines()
    deps_formulae_set = set(line.split()[0] for line in deps_formulae)

    for line in all_formulae:
        if line.strip():
            name, *version = line.split()
            if name in deps_formulae_set:
                continue  # skip dependencies
            apps[name] = {
                "install_type": InstallType.BREW_FORMULA,
                "version": version[0] if version else None,
                "managed_by_aether": False,
            }

    # --- CASKS ---
    all_casks = run_cmd(["brew", "list", "--cask", "--versions"]).splitlines()
    for line in all_casks:
        if line.strip():
            name, *version = line.split()
            apps[name] = {
                "install_type": InstallType.BREW_CASK,
                "version": version[0] if version else None,
                "managed_by_aether": False,
            }

    return apps


def discover_mas() -> dict:
    """Detect Mac App Store apps via 'mas list'."""
    apps = {}
    if not has_cmd("mas"):
        return apps

    mas_output = run_cmd(["mas", "list"])
    for line in mas_output.splitlines():
        if line.strip():
            parts = line.split()
            app_id = parts[0]
            version = parts[-1]
            name = " ".join(parts[1:-1])
            apps[name] = {
                "install_type": InstallType.MACSTORE,
                "version": version,
                "id": app_id,
                "managed_by_aether": False,
            }
    return apps


def is_probably_dmg(app_path: Path) -> bool:
    """Heuristically determine if an app came from a DMG."""
    try:
        xattrs = subprocess.check_output(
            ["xattr", str(app_path)], text=True
        ).splitlines()
        if "com.apple.quarantine" in xattrs:
            return True
    except subprocess.CalledProcessError:
        pass
    return False


def discover_app_bundles(known: set) -> dict:
    """Detect .app bundles not tracked by brew/mas."""
    apps = {}
    app_paths = list(Path("/Applications").glob("*.app")) + list(
        Path.home().joinpath("Applications").glob("*.app")
    )

    for app_path in app_paths:
        name = app_path.stem
        if name in known:
            continue

        plist_path = app_path / "Contents/Info.plist"
        version = "unknown"
        if plist_path.exists():
            with open(plist_path, "rb") as f:
                plist = plistlib.load(f)
            version = plist.get("CFBundleShortVersionString", "unknown")

        if is_probably_dmg(app_path):
            install_type = InstallType.DMG
        else:
            install_type = InstallType.MANUAL

        apps[name] = {
            "install_type": install_type,
            "version": version,
            "path": str(app_path),
            "dmg_source": None,
            "managed_by_aether": False,
        }

    return apps


def discover_all() -> dict:
    apps = {}
    brew_apps = discover_brew()
    mas_apps = discover_mas()

    known = set(brew_apps.keys()) | set(mas_apps.keys())

    dmg_manual_apps = discover_app_bundles(known)

    apps.update(brew_apps)
    apps.update(mas_apps)
    apps.update(dmg_manual_apps)

    return apps


def bootstrap_state():
    if STATE_FILE.exists():
        print(f"State file already exists at {STATE_FILE}")
        return

    print(f"Bootstrapping state.json from current system at {STATE_FILE}...")
    apps = discover_all()

    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(STATE_FILE, "w") as f:
        json.dump({"apps": apps}, f, indent=2)

    print(f"State file created at {STATE_FILE} with {len(apps)} apps.")


if __name__ == "__main__":
    bootstrap_state()
