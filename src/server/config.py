import os
import threading

os.makedirs("logs", exist_ok=True)

BUFFERSIZE: int = 1024

PROTOCOL_VERSION = 1.1
SERVER_PORT = 40000

rooms = [] # Obje listesi, oda objelerini tutar.
active_clients = {}
lock = threading.Lock()

