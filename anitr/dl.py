import os
import subprocess
import shutil
from pathlib import Path
from typing import Optional

class Downloader:
    def __init__(self, download_dir: str):
        self.download_dir = Path(download_dir)
        self.bin_path = self._find_binary()
        if not self.bin_path:
            raise Exception("yt-dlp veya youtube-dl bulunamadı")
        
        self.download_dir.mkdir(parents=True, exist_ok=True)

    def _find_binary(self) -> Optional[str]:
        return shutil.which("yt-dlp") or shutil.which("youtube-dl")

    def download(self, source: str, anime_name: str, url: str, episode_number: float, season_number: int):
        out_dir = self.download_dir / source / anime_name
        out_dir.mkdir(parents=True, exist_ok=True)

        if episode_number == int(episode_number):
            ep_str = f"E{int(episode_number):02d}"
        else:
            ep_str = f"E{episode_number:02.1f}"

        out_file = out_dir / f"S{season_number:02d}{ep_str}.%(ext)s"

        cmd = [self.bin_path, "-o", str(out_file), url]
        subprocess.run(cmd)
