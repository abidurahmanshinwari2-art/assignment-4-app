#!/usr/bin/env bash
# Fresh Ubuntu 24.04 EC2 instances only. Run as root.
set -euo pipefail
role=${1:?master or worker}
[[ $role == master || $role == worker ]] || exit 2
if [[ -e /etc/rancher/k3s || -e /var/lib/rancher/k3s ]]; then
  echo 'K3s already present. Inspect the current cluster before making changes.'
  exit 1
fi
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y curl ca-certificates prometheus-node-exporter
systemctl enable --now prometheus-node-exporter
curl -fsSL https://get.k3s.io -o /tmp/a4-install-k3s.sh
if [[ $role == worker ]]; then
  export K3S_URL="https://${2:?master private IP}:6443"
  read -rs K3S_TOKEN
  export K3S_TOKEN
  sh /tmp/a4-install-k3s.sh agent --node-name worker
  exit
fi
apt-get install -y docker.io git fontconfig openjdk-21-jre python3
systemctl enable --now docker
sh /tmp/a4-install-k3s.sh server --node-name master --disable traefik --disable servicelb
install -d -m 0755 /etc/apt/keyrings
curl -fsSL https://pkg.jenkins.io/debian-stable/jenkins.io-2026.key \
  -o /etc/apt/keyrings/jenkins-keyring.asc
echo 'deb [signed-by=/etc/apt/keyrings/jenkins-keyring.asc] https://pkg.jenkins.io/debian-stable binary/' \
  > /etc/apt/sources.list.d/jenkins.list
apt-get update
apt-get install -y jenkins
usermod -aG docker jenkins
systemctl enable jenkins
systemctl restart jenkins
kubectl get nodes -o wide
