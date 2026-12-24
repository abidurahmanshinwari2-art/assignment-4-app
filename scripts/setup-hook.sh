#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
install -m 644 scripts/assignment4.nginx /etc/nginx/conf.d/assignment4.conf
nginx -t
systemctl reload nginx
install -d -m 0700 /etc/a4
umask 077
if [[ ! -s /etc/a4/webhook ]]; then openssl rand -hex 32 > /etc/a4/webhook; fi
install -m 0644 scripts/hook.py /usr/local/lib/a4-hook.py
install -m 0644 scripts/a4-hook.service /etc/systemd/system/a4-hook.service
systemctl daemon-reload
systemctl enable --now a4-hook
systemctl is-active a4-hook
