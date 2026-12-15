"""Read through each Pod and the Service from inside the cluster network."""
import json
import sys
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

http = build_opener(ProxyHandler({}))


def get(url):
    with http.open(url, timeout=3) as response:
        data = json.load(response)
        print("GET", url, response.status, data, flush=True)
        if response.status != 200:
            raise ValueError("Unexpected HTTP status")
        return data


def check(url, names):
    if get(url + "/health") != {"status": "ok"}:
        raise ValueError("Health check failed")
    if get(url + "/").get("hostname") not in names:
        raise ValueError("Unexpected Pod hostname")


if __name__ == "__main__":
    service, raw = sys.argv[1:]
    pods = json.loads(raw)
    for name, ip in pods.items():
        check(f"http://{ip}:8000", {name})
    for attempt in range(10):
        try:
            check(f"http://{service}", pods)
            break
        except (URLError, TimeoutError):
            if attempt == 9:
                raise
            time.sleep(2)
    print("OK: all three Pods and the ClusterIP Service responded")
