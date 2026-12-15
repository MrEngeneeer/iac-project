#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/terraform"
test -s "$HOME/.ssh/iac_key" && test -s "$HOME/.ssh/iac_key.pub" || {
  echo "Missing ~/.ssh/iac_key or ~/.ssh/iac_key.pub" >&2
  exit 1
}
YC_CLOUD_ID=$(yc config get cloud-id)
YC_FOLDER_ID=$(yc config get folder-id)
: "${YC_CLOUD_ID:?Run yc init}" "${YC_FOLDER_ID:?Run yc init}"
echo "Cloud: $YC_CLOUD_ID   Folder: $YC_FOLDER_ID"
YC_TOKEN=$(yc iam create-token)
: "${YC_TOKEN:?Check yc init}"
export YC_CLOUD_ID YC_FOLDER_ID YC_TOKEN
TF_VAR_ssh_ipv4=${TF_VAR_ssh_ipv4:-$(curl -4fsS --max-time 10 https://api.ipify.org)}
export TF_VAR_ssh_ipv4
terraform init -input=false
terraform validate
terraform plan -input=false -out=cluster.tfplan
