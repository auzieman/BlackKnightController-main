# Server2 OKD status and diagnostics

This regular-queue companion to `baremetal-openshift-lab-prepare` remains
available while a long installation occupies the slow worker.

1. `install-status` snapshots and stages the shared factory payload, then reads
   Kubernetes or the Agent watcher API. During reboots it reports recent installer
   events. Credentials remain private.
2. `install-debug` records unavailable/progressing/degraded operators, static-pod
   revisions, failed pods, node network addresses, boot identity, virtualization
   support, and bounded service logs. It reports an unreachable node without
   interrupting the deployment.

3. `edge-debug` records IPFire forwarding rules, both network addresses, DNS,
   the console HTTP response, and Console/OAuth operator health.

Factory and node checks are delivered as per-run executable payloads. Debugging
collects evidence; recovery actions in the deployment pipeline change state.
The installed OS has a separate SSH known-hosts file from the installer media.
Retained payloads and run events are the diagnostic receipts.
