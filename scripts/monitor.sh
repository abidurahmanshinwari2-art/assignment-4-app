#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# Arguments: master private IPv4, worker private IPv4, sender, offline|test|submit
[[ $# == 4 && ($4 == offline || $4 == test || $4 == submit) ]] || exit 2
[[ $3 =~ ^[a-zA-Z0-9._+-]+@gmail\.com$ ]] || exit 2
python3 - "$1" "$2" <<'PY'
from ipaddress import IPv4Address
import sys
a, b = map(IPv4Address, sys.argv[1:])
assert a.is_private and b.is_private and a != b
PY
dest="$PWD/rendered"
mkdir -p "$dest" .local
chmod 700 .local
if [[ $4 == offline ]]; then
  install -m 0400 -o 65534 /dev/null .local/am-password
else
  test -s .local/gmail
# Only the Alertmanager process reads this file.
  install -m 0400 -o 65534 .local/gmail .local/am-password
fi
sed -e "s/10\.0\.1\.10:/$1:/g" -e "s/10\.0\.1\.11:/$2:/g" \
  monitoring/prometheus.yml > "$dest/prometheus.yml"
recipient=$3
if [[ $4 == submit ]]; then recipient=qasimalik@gmail.com; fi
sed -e "s/sender@example.com/$3/g" -e "s/qasimalik@gmail.com/$recipient/g" \
  monitoring/alertmanager.yml > "$dest/alertmanager.yml"
if [[ $4 == offline ]]; then
  printf 'route: {receiver: disabled}\nreceivers: [{name: disabled}]\n' > "$dest/alertmanager.yml"
fi
cp monitoring/alerts.yml "$dest/"
chmod 644 "$dest"/*.yml
docker network inspect a4-monitor >/dev/null 2>&1 || docker network create a4-monitor
docker volume create a4-prom-data
docker volume create a4-grafana-data
docker run --rm -v "$dest:/etc/prometheus:ro" --entrypoint promtool \
  prom/prometheus:v3.17.0 check config /etc/prometheus/prometheus.yml
docker run --rm -v "$dest:/config:ro" -v "$PWD/.local/am-password:/run/secrets/gmail:ro" \
  --entrypoint amtool prom/alertmanager:v0.35.1 check-config /config/alertmanager.yml
for c in a4-prometheus a4-blackbox a4-alertmanager a4-grafana; do
  if docker inspect "$c" >/dev/null 2>&1; then docker rm -f "$c"; fi
done
docker run -d --name a4-blackbox --network a4-monitor --network-alias blackbox \
  --restart unless-stopped prom/blackbox-exporter:v0.27.0
docker run -d --name a4-alertmanager --network a4-monitor --network-alias alertmanager \
  --restart unless-stopped -v "$dest/alertmanager.yml:/etc/alertmanager/alertmanager.yml:ro" \
  -v "$PWD/.local/am-password:/run/secrets/gmail:ro" prom/alertmanager:v0.35.1
docker run -d --name a4-prometheus --network a4-monitor --network-alias prometheus \
  --restart unless-stopped -p 127.0.0.1:19090:9090 -v a4-prom-data:/prometheus \
  -v "$dest/prometheus.yml:/etc/prometheus/prometheus.yml:ro" \
  -v "$dest/alerts.yml:/etc/prometheus/alerts.yml:ro" prom/prometheus:v3.17.0
umask 077
for user in admin viewer; do
  if [[ ! -s .local/$user ]]; then openssl rand -hex 16 > ".local/$user"; fi
done
export GF_SECURITY_ADMIN_PASSWORD="$(cat .local/admin)"
docker run -d --name a4-grafana --network a4-monitor --restart unless-stopped \
  -p 3000:3000 -v a4-grafana-data:/var/lib/grafana -e GF_SECURITY_ADMIN_PASSWORD \
  -e GF_USERS_ALLOW_SIGN_UP=false \
  -v "$PWD/monitoring/datasources.yml:/etc/grafana/provisioning/datasources/a4.yml:ro" \
  -v "$PWD/monitoring/dashboards.yml:/etc/grafana/provisioning/dashboards/a4.yml:ro" \
  -v "$PWD/monitoring/dashboard.json:/etc/grafana/cluster/dashboard.json:ro" grafana/grafana:13.4.1
python3 scripts/viewer.py
