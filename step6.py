"""Deploy the worker-local image, verify it, or open an SSH tunnel from WSL."""
import argparse
import ipaddress
import json
from pathlib import Path
import shlex
import subprocess
import sys

from step5 import ROOT, IMAGE


def worker_ssh():
    nodes = subprocess.check_output(
        ["terraform", "-chdir=terraform", "output", "-json", "nodes"], cwd=ROOT
    )
    address = ipaddress.IPv4Address(json.loads(nodes)["k8s-worker"]["public_ip"])
    return ["ssh", "-T", "-o", "IdentitiesOnly=yes", "-o", "ConnectTimeout=15",
            "-i", str(Path.home() / ".ssh/iac_key"), f"ubuntu@{address}"]


def manifests():
    return b"\n---\n".join((ROOT / "k8s" / f).read_bytes()
                          for f in ("deployment.yaml", "service.yaml"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", nargs="?", default="deploy",
                        choices=["deploy", "check", "status", "tunnel"])
    args = parser.parse_args()
    ssh = worker_ssh()
    if subprocess.check_output(ssh + ["hostname"]).strip() != b"k8s-worker":
        raise SystemExit("Unexpected SSH host. Check terraform output nodes.")

    # Run kubectl with the admin user's own kubeconfig, never admin.conf.
    def kubectl(*args, data=None, capture=False):
        cmd = ["sudo", "-n", "-H", "-u", "admin", "kubectl", "-n", "default", *args]
        remote = " ".join(shlex.quote(arg) for arg in cmd)
        result = subprocess.run(ssh + [remote], input=data, check=True,
                                stdout=subprocess.PIPE if capture else None)
        if capture:
            return json.loads(result.stdout)

    if args.mode in ("deploy", "check"):
        print("Checking worker image:", IMAGE, flush=True)
        subprocess.run(ssh + ["sudo -n docker image inspect --format '{{.Id}}' " +
                              shlex.quote(IMAGE)], check=True)
        data = manifests()
        kubectl("apply", "--dry-run=server", "-f", "-", data=data)
        if args.mode == "check":
            return
        kubectl("apply", "-f", "-", data=data)
        try:
            kubectl("rollout", "status", "deployment/iac-demo", "--timeout=180s")
        except subprocess.CalledProcessError:
            kubectl("get", "pods", "-l", "app=iac-demo", "-o", "wide")
            kubectl("describe", "pods", "-l", "app=iac-demo")
            raise

    service = kubectl("get", "service/iac-demo", "-o", "json", capture=True)
    ip = str(ipaddress.IPv4Address(service["spec"]["clusterIP"]))
    if args.mode == "tunnel":
        print("http://127.0.0.1:18080/docs  (Ctrl+C to close)", flush=True)
        subprocess.run(ssh[:-1] + ["-N", "-o", "ExitOnForwardFailure=yes",
                                  "-L", f"127.0.0.1:18080:{ip}:80", ssh[-1]], check=True)
        return

    kubectl("get", "deployment/iac-demo", "service/iac-demo", "-o", "wide")
    kubectl("get", "pods", "-l", "app=iac-demo", "-o", "wide")
    pods = kubectl("get", "pods", "-l", "app=iac-demo", "-o", "json", capture=True)
    ready = {}
    for pod in pods["items"]:
        if pod["metadata"].get("deletionTimestamp"):
            continue
        if any(c["type"] == "Ready" and c["status"] == "True"
               for c in pod["status"].get("conditions", [])):
            ready[pod["metadata"]["name"]] = str(ipaddress.IPv4Address(pod["status"]["podIP"]))
    if len(ready) != 3:
        raise SystemExit(f"Expected 3 ready Pods, found {len(ready)}")
    # The ClusterIP and Pod IPs are reachable from the worker, not from WSL.
    probe = (ROOT / "k8s" / "check_service.py").read_bytes()
    cmd = "python3 - " + shlex.quote(ip) + " " + shlex.quote(json.dumps(ready))
    subprocess.run(ssh + [cmd], input=probe, check=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
