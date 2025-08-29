from pathlib import Path
from typing import List, Optional, Union

from pydantic import BaseModel, HttpUrl, field_validator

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


class DMGInstall(BaseModel):
    type: InstallType = InstallType.DMG
    url: HttpUrl
    app: str


class ManualInstall(BaseModel):
    type: InstallType = InstallType.MANUAL
    script: str  # path to shell script or command
    args: Optional[List[str]] = None


InstallMethod = Union[BrewFormula, BrewCask, MacAppStore, DMGInstall, ManualInstall]

# -----------------------------
# Package Definition
# -----------------------------


class Package(BaseModel):
    name: str
    prefer: Optional[InstallType] = None
    override: Optional[Path] = None
    install: Optional[InstallMethod] = None

    class Config:
        extra = "forbid"

    @field_validator("prefer")
    def validate_prefer(cls, v):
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


class Settings(BaseModel):
    macos: Optional[MacOSSettings]
    dotfiles: Optional[DotfilesSettings]


# -----------------------------
# Main Config File Schema
# -----------------------------


class Config(BaseModel):
    include: Optional[List[Path]] = None
    packages: Optional[List[Package]] = None
    settings: Optional[Settings] = None

    class Config:
        extra = "forbid"
