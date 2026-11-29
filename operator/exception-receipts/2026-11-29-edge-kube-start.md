# Exception receipt — 2026-11-29 — start edge Kubernetes VMs

- Operator approval: user, in session, 2026-11-29 ("yeah").
- Why direct: no BKC lane starts Proxmox guests. `lab-bringup-health-gate` targets
  the retired ESXi/OpenStack/IPMI topology, and `ops/lab-power.py` is from the OKD-on-R730 era.
- Symptom: `https://lab.auzietek.com/gitea/` returns 502. Upstream kube1 192.168.1.14 is unreachable.
  Proxmox pve (192.168.1.9) shows kube1 118, kube2 124 and kube3 120 stopped.
- Action: `qm start 118 124 120` on pve. No clone, wipe, redeploy or config change.
- Validation: nodes Ready, `gitea` deployment available, its PVCs Bound, Gitea API 200 via edge.
- Reconciliation debt: add a `pve-guest-tier-start` stage (start the named VMIDs, wait, validate
  upstream URLs) to `lab-bringup-health-gate`, and retarget its map to the current lab.

## Correction (same day): this action was wrong

- The real edge Kubernetes nodes are VMs **147/148/149** (Proxmox names `trixie-openshift-smoke-*`).
  Source: `runtime/pipelines/edge-storage-prepare/{README.md,defaults.json}`. VMs 118/124/120, also named
  kube1–3, are the old cluster and share hostnames and IPs with the real nodes.
- Sequence (pve task log): root@pam started 147–149; about 2.5 min later this action started 118/124/120;
  about 2.5 min after that, root@pam stopped 118/124/120. The overlap made the real control plane flap
  (kube-apiserver and controller-manager restarts, and kube1 flannel CrashLoopBackOff on the 10.96.0.1 service VIP).
- Afterwards: the real nodes are Ready; gitea is Running on kube3 (149); PVCs `gitea`/`gitea-db` are Bound;
  Gitea 1.27.3 answers on `.239:30301`. ARP for .14 resolves to 147's net1 MAC on the laptop and on edge.
- Lessons: Proxmox VM names are not identity. Resolve targets from BKC inventory and lane defaults.
  Old duplicate VMs should be renamed or tagged `retired-do-not-start`. That is a debt item that needs operator approval.

## Repository reconciliation debt found the same day

- `operator/session-bootstrap.policy.json` lists `docs/codex-lab-routing-cheatsheet.md`, but that file exists
  in no commit. Write it from `docs/codex-lab-operator-memory.md` or drop it from the authority order.
- The live edge nginx still routes `bkc-okd`/`rx-okd`/`sft-*` to OKD `10.20.0.241`. OKD is retired
  (the R730 is now a Debian Trixie build host), so these are dead routes. Remove them in a reviewed edge publish.
