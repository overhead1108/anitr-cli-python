import time
from datetime import datetime
from .sources.animecix import AnimeCix
from .ui import tui
from .rpc import DiscordRPC
from .history import read_anime_history
from .config import load_config
from .actions import play_anime_loop

def main_menu():
    cfg = load_config()
    rpc_client = DiscordRPC()
    if not cfg.disable_rpc:
        rpc_client.login()

    source = AnimeCix()
    timestamp = datetime.now()

    while True:
        tui.clear_screen()
        main_options = ["Anime ara", "İzleme geçmişi", "Ayarlar", "Çık"]
        choice = tui.selection_list(main_options, "anitr-cli (Python)")
        
        if not choice or choice == "Çık":
            break
            
        if choice == "Anime ara":
            query = tui.input_from_user("Anime adı")
            if not query:
                continue
                
            with tui.LoadingSpinner("Aranıyor...") as loader:
                results = source.get_search_data(query)
                
            if not results:
                tui.show_error("Anime bulunamadı.")
                time.sleep(1)
                continue
                
            result_names = [r.title for r in results]
            anime_choice = tui.selection_list(result_names, "Sonuçlar")
            if not anime_choice:
                continue
                
            selected_anime = results[result_names.index(anime_choice)]
            handle_selected_anime(source, selected_anime, rpc_client, timestamp, cfg.disable_rpc)
            
        elif choice == "İzleme geçmişi":
            history = read_anime_history()
            source_name = source.source().lower()
            source_history = history.get(source_name, {})
            
            if not source_history:
                tui.show_error("Henüz izleme geçmişi yok.")
                time.sleep(1)
                continue
                
            history_list = []
            for anime_name, entry in source_history.items():
                history_list.append(f"{anime_name} - {entry.last_episode_name}")
            
            history_choice = tui.selection_list(history_list, "İzleme Geçmişi")
            if history_choice:
                anime_name = history_choice.split(" - ")[0]
                entry = source_history[anime_name]
                
                with tui.LoadingSpinner("Yükleniyor...") as loader:
                    anime_data = source.get_anime_by_id(entry.anime_id)
                
                handle_selected_anime(source, anime_data, rpc_client, timestamp, cfg.disable_rpc)

        elif choice == "Ayarlar":
            settings_options = ["Varsayılan kaynak (Sadece AnimeciX)", "RPC Devre Dışı Bırak/Etkinleştir", "Geri"]
            setting = tui.selection_list(settings_options, "Ayarlar")
            if setting == "RPC Devre Dışı Bırak/Etkinleştir":
                cfg.disable_rpc = not cfg.disable_rpc
                # Note: config saving logic would go here
                tui.show_error(f"RPC {'Devre Dışı' if cfg.disable_rpc else 'Etkin'}")
                time.sleep(1)

def handle_selected_anime(source, anime_data, rpc_client, timestamp, disable_rpc):
    is_movie = anime_data.type == "movie" or anime_data.title_type == "movie"
    
    with tui.LoadingSpinner("Detaylar yükleniyor...") as loader:
        # Sezonları al
        seasons = source.get_seasons_data({"id": anime_data.id})
        selected_season_idx = 0
        
        if seasons and seasons[0].seasons and len(seasons[0].seasons) > 1:
            season_names = [f"Sezon {i+1}" for i in seasons[0].seasons]
            s_choice = tui.selection_list(season_names, "Sezon Seç")
            if s_choice:
                selected_season_idx = season_names.index(s_choice)
            else:
                return

        episodes = source.get_episodes_data({"season_id": anime_data.id})
        if not episodes:
            tui.show_error("Bölüm bulunamadı.")
            time.sleep(1)
            return

        # Keep episodes only for the selected season if needed
        # AnimeCix implementation already tries to handle this
        
        episode_names = [e.title for e in episodes]
        
    play_anime_loop(
        source, source.source(), episodes, episode_names,
        anime_data.id, anime_data.title, is_movie, selected_season_idx,
        disable_rpc, timestamp, anime_data.image_url, rpc_client
    )
