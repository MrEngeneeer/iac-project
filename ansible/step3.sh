#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
case "${1:-}" in
  prepare|cluster|users) steps=("$1");;
  all|syntax) steps=(prepare cluster users);;
  *) echo "bash ansible/step3.sh syntax|prepare|cluster|users|all" >&2; exit 2;;
esac
tmp=$(mktemp -d)
trap 'rm -f "$tmp/hosts.json"; rmdir "$tmp"' EXIT
terraform -chdir=../terraform output -json nodes | python3 -c '
import json, sys, ipaddress, os
nodes = json.load(sys.stdin)
hosts = {}
for name in ("k8s-master", "k8s-worker"):
    node = nodes[name]
    hosts[name] = dict(ansible_host=str(ipaddress.IPv4Address(node["public_ip"])),
                       node_ip=str(ipaddress.IPv4Address(node["private_ip"])))
for key in ("ansible_host","node_ip"):
    if len({h[key] for h in hosts.values()}) != 2:
        sys.exit("Duplicate address: " + key)
settings = dict(ansible_user="ubuntu", ansible_python_interpreter="/usr/bin/python3",
                ansible_ssh_private_key_file=os.path.expanduser("~/.ssh/iac_key"),
                ansible_ssh_common_args="-o StrictHostKeyChecking=yes -o IdentitiesOnly=yes")
print(json.dumps({"iac_nodes":{"hosts":hosts,"vars":settings}}))
' > "$tmp/hosts.json"
for phase in "${steps[@]}"; do
  ansible-playbook -i "$tmp/hosts.json" "step3_$phase.yml" --syntax-check
done
if [[ "$1" != syntax ]]; then
  for phase in "${steps[@]}"; do
    ansible-playbook -i "$tmp/hosts.json" "step3_$phase.yml"
  done
fi
