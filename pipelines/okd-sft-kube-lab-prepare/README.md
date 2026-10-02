# OKD sft-kube1/2/3 — guests + apps

After **Server2 OKD — Console + Virtualization** has a Console
receipt, this lane is the kube1/2/3 shape on virt:

```text
OKD metal + Console
  -> VirtualMachines sft-kube1/2/3
  -> kube inside those VMs
  -> kubectl --context bkc-sft-k8s
  -> rx-demo (existing k3s overlay, new context)
  -> SuiteCRM as namespace+pods (137 stays source, not V2V)
```

Operator Console: `https://sft-console.lab.auzietek.com/` (lab
wildcard cert on lab-edge). Guest FQDNs wait for addresses:
`sft-kube1.lab.auzietek.com`, `sft-kube2`, `sft-kube3`. Add those
to `ops/lab-certs/lab-auzietek-map.json` when the VMs exist.

Do not claim `192.168.1.14` / `.59` / `.239`. Do not claim `.114`.
Do not eat the PVE kube1/2/3 smoke until this context is decent.
Do not apply rx-demo on 147. Do not touch 145.

Planned until `baremetal-openshift-lab-prepare` action `console`
writes `/var/lib/bkc/openshift-console.json`. Trigger from bkc.edge
Queue Run, not chat.
