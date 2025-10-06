from pathlib import Path
from typing import List, Optional, Union

from pydantic import BaseModel, HttpUrl, field_validator

from .script_schema import InstallScript, UninstallScript
from .state_schema import InstallType

# -----------------------------
# Install Methods
# -----------------------------


class BrewFormula(BaseModel):
    type: InstallType = InstallType.BREW_FORMULA
    name: str


class BrewCask(BaseModel):
    type: InstallType = InstallType.BREW_CASK
    name: str


class MacAppStore(BaseModel):
    type: InstallType = InstallType.MACSTORE
    app_id: int


class AptPackage(BaseModel):
    type: InstallType = InstallType.APT
    name: str


class DMGInstall(BaseModel):
    type: InstallType = InstallType.DMG
    url: HttpUrl
    app: str


class ManualInstall(BaseModel):
    type: InstallType = InstallType.MANUAL
    install: InstallScript
    uninstall: Optional[UninstallScript] = None


InstallMethod = Union[
    BrewFormula, BrewCask, MacAppStore, AptPackage, DMGInstall, ManualInstall
]

# -----------------------------
# Package Definition
# -----------------------------


class Package(BaseModel):
    name: str
    prefer: Optional[InstallType] = None  # Either prefer...
    install_override: Optional[InstallMethod] = None  # ...or install_override
    override: Optional[Path] = None

    class Config:
        extra = "forbid"

    @field_validator("prefer")
    def validate_prefer(cls, v, info):
        if v is not None and info.data.get("install_override") is not None:
            raise ValueError("Cannot have both prefer and install_override")
        return v


# -----------------------------
# Settings
# -----------------------------


class Dotfile(BaseModel):
    source: str
    target: str


class StowFolder(BaseModel):
    source: str
    targets: Optional[List[str]] = None


class MacOSSettings(BaseModel):
    """Allow arbitrary macOS settings as key-value pairs."""

    class Config:
        extra = "allow"


class DotfilesSettings(BaseModel):
    stow: Optional[StowFolder] = None
    files: Optional[List[Dotfile]] = None


class PackageManagerPreferences(BaseModel):
    """Define the preference order for package managers."""

    preferences: List[InstallType]

    class Config:
        extra = "forbid"


class Settings(BaseModel):
    macos: Optional[MacOSSettings] = None
    dotfiles: Optional[DotfilesSettings] = None
    package_managers: Optional[PackageManagerPreferences] = None


# -----------------------------
# Main Config File Schema
# -----------------------------


class Config(BaseModel):
    include: Optional[List[Path]] = None
    packages: Optional[List[Package]] = None
    settings: Optional[Settings] = None

    class Config:
        extra = "forbid"
