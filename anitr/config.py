import json
import os
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Optional
from .helpers import get_default_download_dir

@dataclass
class Config:
    default_source: str = "AnimeciX"
    history_limit: int = 0
    disable_rpc: bool = False
    download_dir: str = ""

    def __post_init__(self):
        if not self.download_dir:
            self.download_dir = get_default_download_dir()

def get_config_dir() -> Path:
    if os.name == 'nt':
        appdata = os.getenv('APPDATA')
        if not appdata:
            appdata = str(Path.home() / "AppData" / "Roaming")
        primary = Path(appdata) / "anitr-cli"
        legacy = Path(appdata) / "AnitrCLI"
        if primary.exists():
            return primary
        if legacy.exists():
            return legacy
        return primary
    else:
        return Path.home() / ".anitr-cli"

def load_config() -> Config:
    path = get_config_dir() / "config.json"
    if not path.exists():
        return Config()
    
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return Config(**data)
    except:
        return Config()

def save_config(cfg: Config):
    path = get_config_dir() / "config.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(asdict(cfg), f, indent=2, ensure_ascii=False)
