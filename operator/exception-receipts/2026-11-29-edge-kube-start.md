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

## Resolution (same day)

- Root cause: on 2026-09-06 `baremetal-openshift-lab-prepare` (`release_147_114`) set VM 147 net0
  `link_down=1` so its ens18 DHCP lease could not take 10.20.0.114 from server2/ESXi. kube1's only
  default route comes from that lease (ens19 LAN is static with no gateway). The cluster kept running
  until today's cold boot. kube1 then had no default route: the 10.96.0.1 service VIP was unreachable,
  flannel crash-looped, coredns (both replicas on kube1) went down, and the dashboard and edge /gitea/ gave 502.
- Fix (user-approved): `qm set 147 --net0 virtio=5A:90:0E:FF:AF:96,bridge=vmbr20,firewall=1`, then
  `ifdown --force ens18; ifup ens18` via the guest agent. ens18 got 10.20.0.100 from ns1, with default via 10.20.0.9
  (pve vmbr20), matching kube2/kube3. A temporary `default via 192.168.1.1 dev ens19` stopgap was removed.
- Verified: 3/3 nodes Ready, 24/24 pods Running, edge /gitea/ 200, kube1 dashboard 200. The Kubernetes
  PKI was never involved (CA to 2036; apiserver, etcd and kubelets to 2027).
- Debt: retire `release_147_114` (server2 is boxed and .114 is free); confirm whether ns1 should hold a static
  assignment for 5a:90:0e:ff:af:96 (it leased .100 from the pool); fix BKC inventory kube1/2/3 → VMIDs
  147/148/149 (it still says 118/124, `k3s-lab`).
