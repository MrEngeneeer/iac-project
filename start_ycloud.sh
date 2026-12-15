#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

YC_CLOUD_ID=$(yc config get cloud-id)
YC_FOLDER_ID=$(yc config get folder-id)
YC_TOKEN=$(yc iam create-token)
: "${YC_CLOUD_ID:?Run yc init}" "${YC_FOLDER_ID:?Run yc init}" "${YC_TOKEN:?Run yc init}"
export YC_TOKEN YC_CLOUD_ID YC_FOLDER_ID


TF_VAR_ssh_ipv4=${TF_VAR_ssh_ipv4:-$(curl -4fsS --max-time 10 https://api.ipify.org)}
python3 -c 'import ipaddress, sys; ipaddress.IPv4Address(sys.argv[1])' "$TF_VAR_ssh_ipv4"
export TF_VAR_ssh_ipv4

for vm in k8s-master k8s-worker; do
  status=$(yc compute instance get "$vm" --format json |
    python3 -c 'import json, sys; print(json.load(sys.stdin)["status"])')
  case "$status" in
    RUNNING) echo "$vm is already running" ;;
    STOPPED) yc compute instance start "$vm" >/dev/null ;;
    *) echo "$vm: $status. Wait for a stable state and retry." >&2; exit 1 ;;
  esac
done

yc compute instance list

terraform -chdir=terraform apply -refresh-only
terraform -chdir=terraform output nodes
