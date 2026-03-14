import os
import platform
import re
import requests
from pathlib import Path

def is_valid_image(url: str) -> bool:
    try:
        resp = requests.head(url, timeout=5)
        content_type = resp.headers.get("Content-Type", "")
        return resp.status_code == 200 and content_type.startswith("image/")
    except:
        return False

def slugify(s: str) -> str:
    replacements = {
        "Ü": "U", "İ": "I", "Ğ": "G", "Ş": "S",
        "ü": "u", "ı": "i", "ğ": "g", "ş": "s",
        "ö": "o", "Ö": "O", "ç": "c", "Ç": "C"
    }
    for k, v in replacements.items():
        s = s.replace(k, v)
    
    s = s.replace(" ", "-")
    # Remove characters other than a-z, A-Z, 0-9, -, ", '
    s = re.sub(r'[^a-zA-Z0-9\-"\']', '', s)
    return s

def get_default_download_dir() -> str:
    if platform.system() == "Windows":
        return str(Path.home() / "Downloads" / "anitr-cli")
    else:
        return str(Path.home() / "Downloads" / "anitr-cli")

def extract_season_episode(title: str) -> float:
    match = re.search(r'(\d+(?:\.\d+)?)\s*\.?\s*Bölüm', title, re.IGNORECASE)
    if match:
        return float(match.group(1))
    raise ValueError(f"Bölüm numarası bulunamadı: {title}")
