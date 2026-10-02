# Laptop access to server2 OKD

Configured and verified 2026-09-07 for auzieman's Fedora laptop.

Clients are in `~/.local/bin` (already on PATH):

- `oc`: 4.22.0-okd-scos.9, copied from the cluster installation's factory tools.
- `kubectl`: v1.35.2, from the same OKD client binary distribution.
- `k9s`: v0.51.0, official Linux amd64 release, archive SHA256
  `c3752ad51a5a4015a113819c4eeb6e55a4d0e4b8e652494797532f6fc8161dd7`.

The oc/kubectl executable SHA256 is
`6d4c746a6d0347638bd128f1f4275d70d1b05ccad6f8fbe802abcb6c99eb8f84`.
K9s required a user-owned `~/.local/share/k9s` directory because the existing
parent directory is owned by root. Only that application directory was created;
the ownership of the parent and other applications was left intact.

## Connection

Private `~/.kube/config` (0600) selects context `okd-server2`. Credentials use
the installed cluster's administrative client identity (`system:admin`). No
credential contents are stored in this repository.

The user service `okd-api-tunnel.service` is enabled for login and running:

`127.0.0.1:16443 -> SSH lab-ns1 -> 10.20.0.241:6443`

Kubeconfig retains the cluster CA and explicitly validates TLS server name
`api.openshift01.morgans.lan`; certificate validation is not disabled. All three
clients use the same tunnel and context. The laptop must be able to SSH to
`lab-ns1`; this does not create remote access to the lab from arbitrary networks.

The service source is [okd-api-tunnel.service](../ops/okd/okd-api-tunnel.service).
Optional overrides belong in `~/.config/bkc/okd-api-tunnel.env`. Coordinate port
changes with the kubeconfig endpoint.

```sh
kubectl get nodes
oc get projects
k9s --context okd-server2
systemctl --user status okd-api-tunnel
systemctl --user restart okd-api-tunnel
```

Validated with a Ready node read through kubectl, oc identity/project reads,
and the k9s Nodes view showing openshift01 Ready. K9s was tested in read-only
mode and exited afterward. The persistent tunnel remains running.

The web console uses its existing HTTPS route:
https://sft-console.lab.auzietek.com — no additional browser tunnel needed.

## Follow-on infrastructure

The built-in image-registry operator is present but its registry remains
Removed with no storage configured. Local Git and a persistent registry are
separate deployment work, captured in
[the native Kubernetes design](bkc-native-kubernetes-git-and-storage.md).

For Proxmox VMs, assess each guest before moving it. Recreate reproducible
services from clean images and BKC provisioning stages, then transfer state.
For guests that need their installed disks preserved, an offline disk export
and KubeVirt DataVolume import is a candidate; inspect boot mode, disk format,
drivers and networking first. No Proxmox VM was modified during client setup.
