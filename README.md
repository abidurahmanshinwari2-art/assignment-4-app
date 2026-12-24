# CSC418 Assignment 4 · Campus Notes

Abidurahman Shinwari · SP22-BCS-108 · COMSATS University Islamabad

A Flask and MySQL application for two Ubuntu EC2 machines. The root RESPONSE_DELAY is baked into Gunicorn's image. Only GET / waits. The readiness path reads the student table, and liveness checks the process separately.

## 1. Provision and deploy

Use an m7i-flex.large master (2 vCPUs, 8 GiB) or a t3.large or larger master with an Elastic IP and a t3.small worker in the same VPC. Use the same security group for both. Allow all traffic sourced from that group, including K3s and private Node Exporter traffic. Permit outbound HTTPS, DNS and TCP 587. Allow public TCP 30080, 9090 and 3000 as required for evaluation. Public rules on a shared group also affect a worker with a public IP. Give only the master a public interface if the worker has NAT. Restrict SSH to your own IP. Keep 30306, 9100, 9093, 9115 and 6443 private. Keep Jenkins 8080 private and administer via SSH tunnel. Nginx routes signed pushes through port 9090 and forwards all other paths to loopback Prometheus. Check port conflicts and backups before using a machine that has existing workloads.

The commands below assume a fresh Ubuntu 24.04 deployment. Clone the public repository on both machines, then work from its root.

    git clone https://github.com/abidurahmanshinwari2-art/assignment-4-app.git
    cd assignment-4-app

Run sudo bash scripts/node.sh master on the server. From a trusted Bash workstation with SSH aliases master and worker, feed the join token over SSH without printing or committing it.

    ssh master 'sudo cat /var/lib/rancher/k3s/server/node-token' | \
      ssh worker 'cd assignment-4-app && sudo bash scripts/node.sh worker MASTER_PRIVATE_IP'
    ssh master 'sudo kubectl get nodes -o wide'

Replace MASTER_PRIVATE_IP. Confirm exactly two Ready nodes, matching K3s versions and two Node Exporters on port 9100. Keep the master schedulable. The web image must exist publicly under your Docker Hub namespace. If using a different account, update the namespace in k8s/web-deployment.yaml and Jenkinsfile together.

    docker login
    docker build -t abidkhan2/assignment-4-app:v1 .
    docker push abidkhan2/assignment-4-app:v1
    sudo bash scripts/deploy.sh
    sudo kubectl top nodes

The deployment script creates a ConfigMap from k8s/init.sql and a Secret once, then applies the PVC, database, web Service and HPA in order. MySQL runs its seed SQL only on an empty volume. The local-path PVC survives pod replacement on the same node. It cannot recover from loss of that node's disk. Preserve the Secret and PVC together. Add a sample note through /notes, replace just the db pod, wait for readiness and search for the same note. Avoid rerunning the initial deployment after Jenkins has published a newer image.

## 2. Monitoring and scaling

On Windows, scripts/Save-Secrets.ps1 reads two hidden prompts. Store the Gmail app password and a dedicated Docker Hub write token only in the restricted .local folder. Copy only .local/gmail by SCP into the master's protected .local folder inside the clone. Never put either value in Git, screenshots, the report or the Google form. Store the Docker token in Jenkins Credentials.

    mkdir -p .local && chmod 700 .local
    # After secure transfer
    chmod 600 .local/gmail
    sudo apt-get install -y nginx
    sudo bash scripts/setup-hook.sh
    sudo bash scripts/monitor.sh MASTER_PRIVATE_IP WORKER_PRIVATE_IP SENDER@gmail.com test
    sudo docker ps
    sudo kubectl get --raw /apis/metrics.k8s.io/v1beta1/nodes
    sudo bash scripts/load-test.sh | tee load.log

For monitoring without email while setting up, select offline. This drops all notifications until you switch to test. Set up the Nginx proxy before visiting port 9090. The script replaces both sample private addresses, configures the sender, directs test mail to that sender, validates the rendered files, and starts four containers. It provisions the data source and dashboard and verifies a separate viewer login. Use sudo cat .local/viewer privately on the master for the evaluation password. Use SSH tunneling for admin access. Do not expose an administrator password through public HTTP. The default browser dashboard URL is http://ELASTIC_IP:3000/d/csc418-cluster/cluster-monitoring.

Open Prometheus /targets and /rules. Verify four healthy targets, both probe_success values equal 1 and one active Alertmanager at /api/v1/alertmanagers. Watch CPU, response time, kubectl get hpa and kubectl get pods -o wide. The bounded load Job runs eight loops. The script normally stops it after four minutes and tracks recovery. Capture both directions and the same time window on Grafana. If HPA shows unknown CPU, verify kubectl top pods and wait for metrics before starting.

## 3. Jenkins and evaluation

1. On the master, run sudo bash scripts/jenkins-access.sh. Confirm Jenkins can run Docker and read deployment/web. Membership of the Docker group is privileged. Keep the job restricted to this trusted source and main branch.
2. Use ssh -L 8080:localhost:8080 master, unlock Jenkins at http://localhost:8080 using the master's initialAdminPassword, install Pipeline, Git, GitHub and Credentials Binding plugins, and create an admin login. Add a username/password credential named dockerhub-a4 with the Docker Hub username and write token.
3. Create a Pipeline job assignment-4-app, select Pipeline script and paste the reviewed Jenkinsfile. This keeps the execution script under Jenkins administrator control. Save and run once to register the repository and githubPush trigger. Confirm each stage succeeds.
4. In GitHub Settings > Webhooks, configure the proxy endpoint http://ELASTIC_IP:9090/github-webhook/ with trailing slash, application/json and push events only. Match the secret in /etc/a4/webhook on the master. The Python receiver verifies the GitHub signature and filters the repository and branch before forwarding to Jenkins. Use HTTPS for production. The administrator UI stays private. Check a delivery returns 2xx and starts the job. The job builds and pushes a commit-specific image and waits for the rolling update.
5. While mail is still in test mode, change RESPONSE_DELAY on main to 3, commit and push. Record the push time. Confirm the dashboard reaches about 3 s and the HighPageResponseTime email arrives within 10 minutes. Allow two continuous minutes plus scrape, evaluation, grouping and SMTP time. Save screenshots. Push 0 immediately after evidence is collected and verify the recovery and resolved email. Never disable the webhook after this test.
6. Invite the instructor via GitHub Settings > Collaborators using qasimalik@gmail.com. Verify the account before granting write access. Verify no alerts are firing, then repeat the monitor command with submit in place of test. That selects the instructor address and retains the data volumes. Confirm the Viewer login and all three public links from outside AWS. Keep the instances running throughout grading.

## Verification and report

    python -m pip install -r web/requirements.txt pytest requests playwright pyyaml reportlab python-docx pypdf
    python -m pytest -q
    python tests/smoke.py http://ELASTIC_IP:30080
    docker run --rm -v "$PWD/monitoring/alerts.yml:/config/alerts.yml:ro" -v "$PWD/tests/alerts.test.yml:/config/test.yml:ro" -w /config --entrypoint promtool prom/prometheus:v3.17.0 test rules test.yml
    python scripts/report.py

Browser tests use installed Chrome. See evidence/README.md. Only report verified results. The PDF and DOCX generated locally are excluded from Git. Submit the report and complete the [Google form](https://forms.gle/S97Nvy2MQ3W25mrK9). Check the [response sheet](https://docs.google.com/spreadsheets/d/1xcp3BiMHipubkJnDSID8OHawkbJ7err7tGyGBUAG2xc/). Use a unique Viewer password because form responses may be visible to others.

References include [K3s requirements](https://docs.k3s.io/installation/requirements), [Blackbox exporter relabelling](https://github.com/prometheus/blackbox_exporter#prometheus-configuration), [HPA walkthrough](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale-walkthrough/), [Jenkins on Linux](https://www.jenkins.io/doc/book/installing/linux/) and [Alertmanager configuration](https://prometheus.io/docs/alerting/latest/configuration/).
