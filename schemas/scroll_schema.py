from typing import List, Optional, Union

from pydantic import BaseModel, HttpUrl

from .state_schema import InstallType

# -----------------------------
# Install Methods for scrolls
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
    script: str
    args: Optional[List[str]] = None


InstallMethod = Union[BrewFormula, BrewCask, MacAppStore, DMGInstall, ManualInstall]

# -----------------------------
# Scroll Schema
# -----------------------------


class Scroll(BaseModel):
    name: str
    description: Optional[str] = None
    default: InstallType
    installs: List[InstallMethod]
