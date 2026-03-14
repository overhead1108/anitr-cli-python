import time
from datetime import datetime
from pypresence import Presence
from .models import RPCParams

class DiscordRPC:
    def __init__(self, client_id: str = "1383421771159572600"):
        self.client_id = client_id
        self.rpc = None
        self.connected = False

    def login(self):
        if self.connected:
            return True
        try:
            self.rpc = Presence(self.client_id)
            self.rpc.connect()
            self.connected = True
            return True
        except:
            self.rpc = None
            self.connected = False
            return False

    def update(self, params: RPCParams):
        if not self.login():
            return

        try:
            # Timestamps
            start_time = int(params.timestamp.timestamp())
            
            self.rpc.update(
                state=params.state,
                details=params.details,
                large_image=params.large_image or "anitrcli",
                large_text=params.large_text,
                small_image=params.small_image,
                small_text=params.small_text,
                start=start_time,
                buttons=[{"label": "GitHub", "url": "https://github.com/axrona/anitr-cli"}]
            )
        except:
            self.connected = False
            self.rpc = None

    def logout(self):
        if self.rpc:
            try:
                self.rpc.close()
            except:
                pass
            self.rpc = None
            self.connected = False
