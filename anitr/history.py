import json
import time
import threading
from pathlib import Path
from datetime import datetime
from typing import Dict, Optional
from .models import AnimeHistoryEntry, AnimeHistory
from .config import get_config_dir
from .player import MPVPlayer

def get_history_path() -> Path:
    config_dir = get_config_dir()
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir / "history.json"

def read_anime_history() -> AnimeHistory:
    path = get_history_path()
    if not path.exists():
        return {}
    
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        history = {}
        for source, animes in data.items():
            history[source] = {}
            for anime_name, entry_data in animes.items():
                history[source][anime_name] = AnimeHistoryEntry.from_dict(entry_data)
        return history
    except:
        return {}

def write_anime_history(history: AnimeHistory):
    path = get_history_path()
    
    output = {}
    for source, animes in history.items():
        output[source] = {}
        for anime_name, entry in animes.items():
            output[source][anime_name] = entry.to_dict()
            
    with open(path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

def update_history_thread(player: MPVPlayer, source: str, anime_name: str, episode_name: str, anime_id: str, episode_index: int):
    updated = False
    while True:
        time.sleep(10)
        if not player.is_running():
            break
            
        pos, duration = player.get_playback_info()
        if pos == 0 or duration == 0:
            continue
            
        if updated:
            continue
            
        if pos >= duration - 300: # Son 5 dakika
            history = read_anime_history()
            
            if source not in history:
                history[source] = {}
            
            history[source][anime_name] = AnimeHistoryEntry(
                last_episode_idx=episode_index,
                last_episode_name=episode_name,
                anime_id=anime_id,
                last_watched=datetime.now()
            )
            
            write_anime_history(history)
            updated = True

def start_history_update(player: MPVPlayer, source: str, anime_name: str, episode_name: str, anime_id: str, episode_index: int):
    t = threading.Thread(target=update_history_thread, args=(player, source, anime_name, episode_name, anime_id, episode_index), daemon=True)
    t.start()
