import time
import os
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from .models import Anime, Episode, Watch, RPCParams
from .sources.animecix import AnimeCix
from .ui import tui
from .player import MPVPlayer
from .history import start_history_update, read_anime_history, write_anime_history
from .config import load_config
from .dl import Downloader
from .helpers import extract_season_episode

def play_anime_loop(
    source: AnimeCix,
    selected_source_name: str,
    episodes: List[Episode],
    episode_names: List[str],
    anime_id: int,
    anime_name: str,
    is_movie: bool,
    selected_season_idx: int,
    disable_rpc: bool,
    timestamp: datetime,
    poster_url: str,
    rpc_client: Any
):
    selected_episode_index = 0
    selected_resolution = ""
    selected_resolution_idx = 0
    
    history = read_anime_history()
    source_history = history.get(selected_source_name.lower(), {})
    anime_history = source_history.get(anime_name)
    
    if anime_history and anime_history.last_episode_idx is not None:
        last_idx = anime_history.last_episode_idx
        if 0 <= last_idx < len(episodes) - 1:
            selected_episode_index = last_idx + 1
            
    player = MPVPlayer()

    while True:
        tui.clear_screen()
        
        watch_menu = []
        if not is_movie:
            watch_menu.extend(["İzle", "Sonraki bölüm", "Önceki bölüm", "Bölüm seç", "────────────────────", "Çözünürlük seç", "Bölüm indir"])
        else:
            watch_menu.extend(["İzle", "Çözünürlük seç", "Movie indir"])
            
        watch_menu.extend(["────────────────────", "Anime ara", "Çık"])
        
        menu_title = anime_name
        if not is_movie:
            current_ep_name = episode_names[selected_episode_index]
            menu_title = f"{anime_name} ({current_ep_name})"
            
        option = tui.selection_list(watch_menu, menu_title)
        
        if not option or option == "Çık":
            return
        
        if option == "Anime ara":
            return # Back to search
            
        if option in ["İzle", "Sonraki bölüm", "Önceki bölüm"]:
            if option == "Sonraki bölüm":
                if selected_episode_index + 1 < len(episodes):
                    selected_episode_index += 1
                else:
                    tui.show_error("Zaten son bölümdesiniz.")
                    time.sleep(1)
                    continue
            elif option == "Önceki bölüm":
                if selected_episode_index > 0:
                    selected_episode_index -= 1
                else:
                    tui.show_error("Zaten ilk bölümdesiniz.")
                    time.sleep(1)
                    continue
            
            with tui.LoadingSpinner("Başlatılıyor...") as loader:
                try:
                    # Update parameters for watch API
                    req = {
                        "is_movie": is_movie,
                        "url": episodes[selected_episode_index].id,
                        "id": anime_id,
                        "extra": {
                            "seasonIndex": selected_season_idx,
                            "episodeIndex": selected_episode_index
                        }
                    }
                    watch_data_list = source.get_watch_data(req)
                    if not watch_data_list:
                        raise Exception("İzleme verisi alınamadı")
                    
                    watch_data = watch_data_list[0]
                    labels = watch_data.labels
                    urls = watch_data.urls
                    
                    if not selected_resolution and labels:
                        selected_resolution = labels[0]
                        selected_resolution_idx = 0
                    
                    if selected_resolution_idx >= len(urls):
                        selected_resolution_idx = len(urls) - 1
                        
                    mpv_title = f"{anime_name} - {episode_names[selected_episode_index]}"
                    if is_movie:
                        mpv_title = anime_name
                        
                    proc, socket_path = player.play(
                        url=urls[selected_resolution_idx],
                        title=mpv_title,
                        subtitle_url=watch_data.tr_caption
                    )
                    
                    if not disable_rpc:
                        state = f"{episode_names[selected_episode_index]} (Buffering...)"
                        rpc_params = RPCParams(
                            type=3, # Watching
                            details=anime_name,
                            state=state,
                            large_image=poster_url,
                            large_text=anime_name,
                            small_image=selected_source_name.lower(),
                            small_text=selected_source_name,
                            timestamp=timestamp
                        )
                        rpc_client.update(rpc_params)
                        
                    # Start history update thread
                    start_history_update(
                        player,
                        selected_source_name.lower(),
                        anime_name,
                        episode_names[selected_episode_index],
                        str(anime_id),
                        selected_episode_index
                    )
                    
                    # Wait for player to close
                    proc.wait()
                    
                except Exception as e:
                    tui.show_error(str(e))
                    time.sleep(2)
                    
        elif option == "Çözünürlük seç":
            with tui.LoadingSpinner("Çözünürlükler yükleniyor...") as loader:
                try:
                    req = {
                        "is_movie": is_movie,
                        "url": episodes[selected_episode_index].id,
                        "id": anime_id,
                        "extra": {
                            "seasonIndex": selected_season_idx,
                            "episodeIndex": selected_episode_index
                        }
                    }
                    watch_data_list = source.get_watch_data(req)
                    if not watch_data_list:
                        raise Exception("Veri alınamadı")
                    labels = watch_data_list[0].labels
                    
                    selected = tui.selection_list(labels, "Çözünürlük seç")
                    if selected:
                        selected_resolution = selected
                        selected_resolution_idx = labels.index(selected)
                except Exception as e:
                    tui.show_error(str(e))
                    time.sleep(1)

        elif option == "Bölüm seç":
            selected = tui.selection_list(episode_names, "Bölüm seç")
            if selected:
                selected_episode_index = episode_names.index(selected)

        elif option in ["Bölüm indir", "Movie indir"]:
            cfg = load_config()
            try:
                downloader = Downloader(cfg.download_dir)
                if option == "Bölüm indir":
                    to_download = tui.multi_select_list(episode_names, "İndirilecek bölümleri seçin")
                else:
                    to_download = [episode_names[0]]
                
                for ep_name in to_download:
                    idx = episode_names.index(ep_name)
                    req = {
                        "is_movie": is_movie,
                        "url": episodes[idx].id,
                        "id": anime_id,
                        "extra": {
                            "seasonIndex": selected_season_idx,
                            "episodeIndex": idx
                        }
                    }
                    watch_list = source.get_watch_data(req)
                    if watch_list:
                        urls = watch_list[0].urls
                        # Use first URL (usually highest quality)
                        url = urls[0]
                        ep_num = extract_season_episode(ep_name)
                        downloader.download(selected_source_name.lower(), anime_name, url, ep_num, selected_season_idx + 1)
            except Exception as e:
                tui.show_error(str(e))
                time.sleep(2)
