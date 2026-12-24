#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export KUBECONFIG=${KUBECONFIG:-/etc/rancher/k3s/k3s.yaml}
observe() {
  date -u
  kubectl get hpa
  kubectl get pods -o wide
}
stop_load() { kubectl delete job web-load --ignore-not-found --wait=false; }
observe
kubectl create -f tests/load.yaml
trap stop_load EXIT
for i in {1..16}; do sleep 15; observe; done
stop_load
trap - EXIT
for i in {1..20}; do
  sleep 15
  observe
  if [[ $i -ge 8 && $(kubectl get deployment web -o jsonpath='{.status.replicas}') == 1 ]]; then break; fi
done
