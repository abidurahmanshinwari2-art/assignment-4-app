#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export KUBECONFIG=/etc/rancher/k3s/k3s.yaml
kubectl apply -f k8s/jenkins-rbac.yaml
umask 077
install -d -o jenkins -g jenkins -m 700 /var/lib/jenkins/.kube
for i in {1..30}; do
  token=$(kubectl get secret jenkins-a4-token -o jsonpath='{.data.token}' | base64 -d)
  [[ -n "$token" ]] && break
  sleep 1
done
test -n "$token"
ca=$(kubectl config view --raw -o jsonpath='{.clusters[0].cluster.certificate-authority-data}')
test -n "$ca"
dest=/var/lib/jenkins/.kube/a4
cat > "$dest" <<EOF
apiVersion: v1
kind: Config
clusters:
  - name: k3s
    cluster:
      server: https://127.0.0.1:6443
      certificate-authority-data: $ca
users:
  - name: jenkins
    user:
      token: $token
contexts:
  - name: deploy
    context:
      cluster: k3s
      user: jenkins
      namespace: default
current-context: deploy
EOF
chown jenkins:jenkins "$dest"
chmod 600 "$dest"
sudo -u jenkins /usr/local/bin/kubectl --kubeconfig="$dest" get deployment web
