# ESXi k3s Lab Prepare

Converted lane for moving the lab k3s role off Proxmox `.9` and onto the ESXi
host.

The goal is not to fork the Kubernetes app deployment logic. The goal is:

1. reuse the known-good ESXi `bkc-trixie-base` clone pattern;
2. create three modest k3s VMs;
3. bootstrap k3s;
4. export a stable `bkc-esxi-k3s` kube context;
5. delegate application work to the existing rx-demo k3s deployment pipeline.

## Target shape

```text
server2 / ESXi
  ├─ Docker Swarm lab
  │  ├─ swarm1-esx ... swarm5-esx
  └─ k3s lab
     ├─ kube1-esx  4 vCPU / 8 GB / 80 GB  server
     ├─ kube2-esx  4 vCPU / 8 GB / 80 GB  agent
     └─ kube3-esx  4 vCPU / 8 GB / 80 GB  agent
```

`.9` remains the quiet edge/utility host. kube1/2/3 on Proxmox are migration
candidates, not the default power-return baseline.

## Operator context

Expected operator commands after bootstrap:

```bash
kubectl --context bkc-esxi-k3s get nodes -o wide
kubectl --context bkc-esxi-k3s get all -A
docker --context bkc-esxi-swarm node ls
```

## Gated actions

This pipeline is a candidate and keeps major mutations behind explicit flags:

- `enable_vm_create`
- `enable_k3s_bootstrap`
- `enable_k3s_deploy_invoke`
- `enable_legacy_proxmox_kube_cleanup`

That lets us show the plan, validate capacity, and reuse the context model
without accidentally rebuilding the ESXi lab.

## Post-validation cleanup

After:

```bash
kubectl --context bkc-esxi-k3s get nodes
```

shows `kube1-esx`, `kube2-esx`, and `kube3-esx` Ready, the old Proxmox kube
VMs can be destroyed to free `.9` disk space:

```text
118 kube1.lab.auzietek.com
124 kube2.lab.auzietek.com
120 kube3.lab.auzietek.com
```

That cleanup is intentionally gated. Until ESXi k3s is proven, the old VMs are
offline/migration candidates, not deletion targets.
