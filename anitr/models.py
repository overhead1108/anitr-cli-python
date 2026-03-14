from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any, Union
from datetime import datetime
import requests

@dataclass
class Anime:
    title: str
    id: Optional[int] = None
    slug: Optional[str] = None
    type: Optional[str] = None
    title_type: Optional[str] = None
    image_url: str = ""
    source: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)

@dataclass
class Season:
    seasons: Optional[List[int]] = None
    count: Optional[int] = None
    type: Optional[str] = None
    is_movie: Optional[bool] = None

@dataclass
class Episode:
    id: str
    title: str
    number: int
    extra: Dict[str, Any] = field(default_factory=dict)

@dataclass
class Fansub:
    id: Optional[str] = None
    name: Optional[str] = None
    secure_name: Optional[str] = None

@dataclass
class Watch:
    labels: List[str]
    urls: List[str]
    tr_caption: Optional[str] = None

@dataclass
class AnimeHistoryEntry:
    last_episode_idx: Optional[int] = None
    last_episode_name: str = ""
    anime_id: Optional[str] = None
    last_watched: Optional[datetime] = None

    def to_dict(self):
        return {
            "lastEpisodeIdx": self.last_episode_idx,
            "lastEpisodeName": self.last_episode_name,
            "animeId": self.anime_id,
            "lastWatched": self.last_watched.isoformat() if self.last_watched else None
        }

    @classmethod
    def from_dict(cls, data):
        last_watched = None
        if data.get("lastWatched"):
            try:
                last_watched = datetime.fromisoformat(data["lastWatched"].replace('Z', '+00:00'))
            except ValueError:
                pass
        return cls(
            last_episode_idx=data.get("lastEpisodeIdx"),
            last_episode_name=data.get("lastEpisodeName", ""),
            anime_id=data.get("animeId"),
            last_watched=last_watched
        )

@dataclass
class UiParams:
    mode: str
    list: Optional[List[str]] = None
    label: str = ""
    rofi_flags: Optional[str] = None
    skip_season_separators: bool = False
    skip_all_separators: bool = False

@dataclass
class RPCParams:
    type: int
    details: str
    state: str
    large_image: str
    large_text: str
    small_image: str
    small_text: str
    timestamp: datetime

def get_json(url: str, headers: Dict[str, str]) -> Any:
    resp = requests.get(url, headers=headers)
    resp.raise_for_status()
    return resp.json()

AnimeHistory = Dict[str, Dict[str, AnimeHistoryEntry]]
