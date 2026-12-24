#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
export KUBECONFIG=${KUBECONFIG:-/etc/rancher/k3s/k3s.yaml}
kubectl get nodes -o wide
kubectl create configmap notes-init --from-file=init.sql=k8s/init.sql \
  --dry-run=client -o yaml | kubectl apply -f -
if ! kubectl get secret notes-db >/dev/null 2>&1; then
  { echo "password=$(openssl rand -hex 24)"
    echo "root-password=$(openssl rand -hex 24)"
  } | kubectl create secret generic notes-db --from-env-file=/dev/stdin
fi
kubectl apply -f k8s/db-pvc.yaml -f k8s/db-service.yaml -f k8s/db-deployment.yaml
kubectl rollout status deployment/db --timeout=5m
kubectl apply -f k8s/web-service.yaml -f k8s/web-deployment.yaml -f k8s/web-hpa.yaml
kubectl rollout status deployment/web --timeout=4m
kubectl get svc,pvc,hpa,pods -o wide
