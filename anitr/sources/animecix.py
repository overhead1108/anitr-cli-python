import requests
from typing import List, Dict, Any, Optional
from ..models import Anime, Season, Episode, Watch, get_json
from ..helpers import slugify

class AnimeCix:
    def __init__(self):
        self.base_url = "https://animecix.tv/"
        self.alternative_url = "https://mangacix.net/"
        self.video_players = ["tau-video.xyz", "sibnet"]
        self.headers = {
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0",
            "x-e-h": "=.a"
        }

    def source(self) -> str:
        return "AnimeciX"

    def get_search_data(self, query: str) -> List[Anime]:
        normalized_query = slugify(query)
        url = f"{self.base_url}secure/search/{normalized_query}?type=&limit=20"
        data = get_json(url, self.headers)
        
        results = data.get("results", [])
        return_data = []
        for item in results:
            return_data.append(Anime(
                id=int(item["id"]),
                title=item["name"],
                type=item.get("type"),
                title_type=item.get("title_type"),
                image_url=item.get("poster", ""),
                source=self.source()
            ))
        return return_data

    def get_anime_by_id(self, id_str: str) -> Anime:
        url = f"{self.base_url}secure/titles/{id_str}?titleId={id_str}"
        data = get_json(url, self.headers)
        title_map = data["title"]
        return Anime(
            id=int(id_str),
            title=title_map["name"],
            type=title_map.get("type"),
            title_type=title_map.get("title_type"),
            image_url=title_map.get("poster", ""),
            source=self.source()
        )

    def get_seasons_data(self, params: Dict[str, Any]) -> List[Season]:
        title_id = params.get("id")
        url = f"{self.alternative_url}secure/related-videos?episode=1&season=1&titleId={title_id}&videoId=637113"
        data = get_json(url, self.headers)
        videos = data.get("videos", [])
        if not videos:
            return []
        seasons = videos[0]["title"]["seasons"]
        indices = list(range(len(seasons)))
        return [Season(seasons=indices)]

    def get_episodes_data(self, params: Dict[str, Any]) -> List[Episode]:
        title_id = params.get("season_id")
        seasons_data = self.get_seasons_data({"id": title_id})
        if not seasons_data:
            return []
        
        indices = seasons_data[0].seasons
        episodes = []
        seen_episodes = set()
        
        for season_idx in indices:
            url = f"{self.alternative_url}secure/related-videos?episode=1&season={season_idx+1}&titleId={title_id}&videoId=637113"
            data = get_json(url, self.headers)
            videos = data.get("videos", [])
            for video in videos:
                name = video["name"]
                if name not in seen_episodes:
                    episodes.append(Episode(
                        id=video["url"],
                        title=name,
                        number=len(episodes) + 1,
                        extra={"season_num": video["season_num"]}
                    ))
                    seen_episodes.add(name)
        return episodes

    def get_watch_data(self, req: Dict[str, Any]) -> List[Watch]:
        is_movie = req.get("is_movie")
        url_path = req.get("url")
        title_id = req.get("id")
        extra = req.get("extra", {})
        season_index = extra.get("seasonIndex", 0)
        episode_index = extra.get("episodeIndex", 0)

        if is_movie:
            data = self.get_movie_watch_api_url(title_id)
            streams = data.get("video_streams", [])
            labels = [s["label"] for s in streams]
            urls = [s["url"] for s in streams]
            return [Watch(labels=labels, urls=urls, tr_caption=data.get("caption_url"))]

        video_streams = self.get_anime_watch_api_url(url_path)
        caption_url = self.fetch_tr_caption(season_index, episode_index, title_id)
        
        labels = [s["label"] for s in video_streams]
        urls = [s["url"] for s in video_streams]
        return [Watch(labels=labels, urls=urls, tr_caption=caption_url)]

    def get_anime_watch_api_url(self, url_path: str) -> List[Dict[str, str]]:
        watch_url = f"{self.base_url}{url_path}"
        resp = requests.get(watch_url)
        if resp.status_code == 422:
            raise Exception("Bölüm verisi beklenen formatta değil")
        
        # Follow redirect and parse final URL
        final_url = resp.url
        from urllib.parse import urlparse, parse_qs
        parsed = urlparse(final_url)
        path_parts = parsed.path.split("/")
        if len(path_parts) < 3:
            raise Exception("Path verisi beklenen formatta değil")
        
        embed_id = path_parts[2]
        vid = parse_qs(parsed.query).get("vid", [""])[0]
        
        api_url = f"https://{self.video_players[0]}/api/video/{embed_id}?vid={vid}"
        data = get_json(api_url, self.headers)
        return data.get("urls", [])

    def get_movie_watch_api_url(self, title_id: int) -> Dict[str, Any]:
        url = f"{self.base_url}secure/titles/{title_id}?titleId={title_id}"
        data = get_json(url, self.headers)
        title_map = data["title"]
        videos = title_map.get("videos", [])
        
        for video in videos:
            video_url = video["url"]
            resp = requests.get(video_url, headers=self.headers)
            final_url = resp.url
            
            from urllib.parse import urlparse, parse_qs
            parsed = urlparse(final_url)
            path_parts = parsed.path.split("/")
            if len(path_parts) < 3:
                continue
                
            embed_id = path_parts[2]
            vid = parse_qs(parsed.query).get("vid", [""])[0]
            api_url = f"https://{self.video_players[0]}/api/video/{embed_id}?vid={vid}"
            video_data = get_json(api_url, self.headers)
            
            result = {"video_streams": video_data.get("urls", [])}
            captions = video.get("captions", [])
            tr_caption = next((c["url"] for c in captions if c.get("language") == "tr"), None)
            if not tr_caption and captions:
                tr_caption = captions[0]["url"]
            result["caption_url"] = tr_caption
            return result
        raise Exception("Video verileri alınamadı")

    def fetch_tr_caption(self, season_index: int, episode_index: int, title_id: int) -> Optional[str]:
        url = f"{self.alternative_url}secure/related-videos?episode=1&season={season_index+1}&titleId={title_id}&videoId=637113"
        data = get_json(url, self.headers)
        videos = data.get("videos", [])
        if episode_index >= len(videos):
            return None
        
        video = videos[episode_index]
        captions = video.get("captions", [])
        tr_caption = next((c["url"] for c in captions if c.get("language") == "tr"), None)
        if not tr_caption and captions:
            tr_caption = captions[0]["url"]
        return tr_caption
