# R730 — k3d smoke

Gentle kube on the build host: **k3s inside Docker**, not kubeadm on the metal.

R730 (`10.20.0.130`) stays the AUZiX/Ollama box. The OpenShift smoke
cluster stays on kube1/2/3. This lane only adds `k3d` cluster `r730-smoke`.

```text
status   disk, docker, ollama, existing cluster
create   install k3d if needed, create r730-smoke (refuses <8G free)
destroy  k3d cluster delete r730-smoke
```
