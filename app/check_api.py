"""HTTP checks executed inside the disposable test container."""
import json
import socket
import time
from urllib.error import URLError
from urllib.request import urlopen


def check(path, expected):
    with urlopen("http://127.0.0.1:8000" + path, timeout=2) as response:
        body = json.load(response)
        print("GET", path, response.status, body)
        if response.status != 200 or body != expected:
            raise ValueError("Unexpected response for " + path)


for attempt in range(30):
    try:
        check("/health", {"status": "ok"})
        break
    except (URLError, TimeoutError):
        if attempt == 29:
            raise
        time.sleep(1)
check("/", {"service": "IaC Demo", "version": "1.0.0", "hostname": socket.gethostname()})
