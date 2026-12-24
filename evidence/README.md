# Evidence checklist

Save real captures as PNG files with the names below. Crop out credentials, personal messages and tokens. The report generator inserts existing images and lists missing captures.

- local-notes.png — local database restart and notes test, clearly labelled as local.
- cluster.png — EC2 nodes, both Ready, Services and Bound PVC.
- targets.png — Prometheus targets and successful probes.
- scale-up.png — kubectl get hpa and kubectl get pods -o wide during load.
- scale-down.png — same commands after stopping the load.
- grafana-load.png — dashboard time range spanning idle, load and recovery.
- pipeline.png — Jenkins build for the delay commit with rollout time.
- grafana-delay.png — response duration panel and injected delay.
- email.png — received HighPageResponseTime email with sender and received time.
- restored.png — zero-delay recovery and resolved email.

Use the same time zone and record the push, rollout and received timestamps. Check the interval from push to receipt is below 10 minutes. Keep screenshots out of Git.
