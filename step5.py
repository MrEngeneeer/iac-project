"""Run from WSL with python3 step5.py (worker) or python3 step5.py --local."""
import argparse
import io
import ipaddress
import json
from pathlib import Path
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parent
IMAGE = "iac-demo:1.0.0"


def context():
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:gz", format=tarfile.USTAR_FORMAT) as archive:
        for name in ("Dockerfile", ".dockerignore", "requirements.txt", "main.py"):
            archive.add(ROOT / "app" / name, arcname=name, recursive=False)
    return data.getvalue()


def worker():
    output = subprocess.check_output(
        ["terraform", "-chdir=terraform", "output", "-json", "nodes"], cwd=ROOT
    )
    node = json.loads(output)["k8s-worker"]
    address = ipaddress.IPv4Address(node["public_ip"])
    ssh = ["ssh", "-T", "-o", "IdentitiesOnly=yes", "-o", "ConnectTimeout=15",
           "-i", str(Path.home() / ".ssh/iac_key"), f"ubuntu@{address}"]
    hostname = subprocess.check_output(ssh + ["hostname"]).decode().strip()
    if hostname != "k8s-worker":
        raise SystemExit(f"Unexpected host: {hostname}")
    print("Build host:", hostname, address, flush=True)
    return ssh + ["sudo", "-n", "docker"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true")
    args = parser.parse_args()
    docker = ["docker"] if args.local else worker()
    subprocess.run(docker + ["build", "-t", IMAGE, "-"], input=context(), check=True)
    subprocess.run(docker + ["image", "ls", IMAGE], check=True)
    cid = subprocess.check_output(docker + ["run", "-d", "--rm", IMAGE]).decode().strip()
    try:
        test = (ROOT / "app" / "check_api.py").read_bytes()
        subprocess.run(docker + ["exec", "-i", cid, "python", "-"], input=test, check=True)
    finally:
        subprocess.run(docker + ["stop", cid], check=True, stdout=subprocess.DEVNULL)
    print("OK: temporary container stopped, image retained:", IMAGE)


if __name__ == "__main__":
    main()
