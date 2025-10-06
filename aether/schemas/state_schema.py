from typing import Dict, Optional

from pydantic import BaseModel

from ..constants import InstallType


class AppState(BaseModel):
    install_type: InstallType
    version: Optional[str] = None
    path: Optional[str] = None  # Path for DMG/manual apps
    dmg_source: Optional[str] = None  # Only for apps installed via DMG by Aether
    id: Optional[str] = None  # For Mac Store apps
    managed_by_aether: bool = False


class AetherState(BaseModel):
    apps: Dict[str, AppState] = {}
