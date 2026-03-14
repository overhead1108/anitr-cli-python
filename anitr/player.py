import json
import os
import platform
import subprocess
import socket
import time
from typing import Optional, List, Any, Tuple

class MPVPlayer:
    def __init__(self):
        self.socket_path = self.get_socket_path()
        self.process = None

    def get_socket_path(self) -> str:
        if platform.system() == "Windows":
            return r"\\.\pipe\anitr-cli-410"
        return os.path.join("/tmp", "anitr-cli-410.sock")

    def get_binary(self) -> str:
        if platform.system() == "Windows":
            return "mpv.exe"
        return "mpv"

    def is_installed(self) -> bool:
        try:
            subprocess.run([self.get_binary(), "--version"], capture_output=True)
            return True
        except FileNotFoundError:
            return False

    def play(self, url: str, title: str, subtitle_url: Optional[str] = None) -> Tuple[subprocess.Popen, str]:
        if not self.is_installed():
            raise Exception("mpv sisteminizde yüklü değil")

        args = [
            self.get_binary(),
            "--fullscreen",
            "--save-position-on-quit",
            f"--title={title}",
            f"--force-media-title={title}",
            "--idle=once",
            "--really-quiet",
            "--no-terminal",
            f"--input-ipc-server={self.socket_path}",
        ]

        if platform.system() == "Linux":
            args.extend([
                "--user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36",
                "--referrer=https://yeshi.eu.org/"
            ])
        elif platform.system() == "Windows":
            args.extend([
                "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                "--referrer=https://yeshi.eu.org/"
            ])

        if subtitle_url:
            args.append(f"--sub-file={subtitle_url}")

        args.append(url)

        self.process = subprocess.Popen(args)
        
        # Wait for socket
        max_retries = 25
        for _ in range(max_retries):
            time.sleep(0.3)
            if self.is_running():
                return self.process, self.socket_path
        
        raise Exception("MPV socket hazır değil, başlatılamadı")

    def _connect(self):
        if platform.system() == "Windows":
            import win32file
            try:
                handle = win32file.CreateFile(
                    self.socket_path,
                    win32file.GENERIC_READ | win32file.GENERIC_WRITE,
                    0, None, win32file.OPEN_EXISTING, 0, None
                )
                return handle
            except:
                return None
        else:
            try:
                s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                s.connect(self.socket_path)
                return s
            except:
                return None

    def _send_cmd(self, command: List[Any]) -> Any:
        conn = self._connect()
        if not conn:
            return None

        try:
            payload = json.dumps({"command": command}) + "\n"
            if platform.system() == "Windows":
                import win32file
                win32file.WriteFile(conn, payload.encode())
                # Read response
                res, data = win32file.ReadFile(conn, 4096)
                response = json.loads(data.decode().strip())
                return response.get("data")
            else:
                conn.sendall(payload.encode())
                data = conn.recv(4096)
                response = json.loads(data.decode().strip())
                return response.get("data")
        except:
            return None
        finally:
            if platform.system() == "Windows":
                import win32file
                win32file.CloseHandle(conn)
            else:
                conn.close()

    def is_running(self) -> bool:
        res = self._send_cmd(["get_property", "pid"])
        return res is not None

    def get_paused_status(self) -> bool:
        res = self._send_cmd(["get_property", "pause"])
        return res if isinstance(res, bool) else False

    def get_playback_info(self) -> Tuple[float, float]:
        duration = self._send_cmd(["get_property", "duration"])
        time_pos = self._send_cmd(["get_property", "time-pos"])
        return (time_pos or 0.0, duration or 0.0)

    def get_playlist_count(self) -> int:
        res = self._send_cmd(["get_property", "playlist-count"])
        return res or 0

    def get_current_playlist_pos(self) -> int:
        res = self._send_cmd(["get_property", "playlist-pos"])
        return res or 0
