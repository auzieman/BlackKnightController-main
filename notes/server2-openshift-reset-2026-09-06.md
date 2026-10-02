# BKC issue — reset server2 ESXi for metal OpenShift

September 6, 2026 13:28 PDT. Operator: hit the reset button. Bare
metal OpenShift, VMs + kube inside, on the ESXi host. ESXi is pesky;
Dynatrace demo is the only maybe. Edge ESX links need a later retarget.

Kanboard sync pending.

## What this run does

`baremetal-openshift-lab-prepare` action `reset` on bkc.edge:

1. Drop `10.20.0.114` from 147 ens18 (keep `192.168.1.14`)
2. Arm one-shot Trixie PXE for MAC `20:04:0f:e9:70:40` lease `.241`
3. IPMI PXE + chassis cycle server2 BMC `.102`

Does not claim kube1/2/3. Does not touch 145 or R730. Host-prep /
Virt / kube-inside is after Trixie answers.

Grafana melt-down animation not built.

September 6, 2026 13:31 PDT — run `766f2119` failed exit 22. 147
released `.114` (ens18 down, `.14` still up). DHCP armed. nginx 403
on `/pxe/server2-trixie.ipxe` because SELinux `var_t`. Next run
chcons to `httpd_sys_content_t` like `debian-trixie.ipxe`. Watch on
`/pipelines?pipeline=baremetal-openshift-lab-prepare`.

September 6, 2026 13:32 PDT — retry `7cc81940` completed. PXE armed,
bootdev pxe, chassis cycle. End-of-run BMC said off (reboot window).
`.241` not up yet. `.114` still pinged. Status follow-up queued.

September 6, 2026 13:50 PDT — operator: wrong boot mode, prior ISO
was legacy. First resets used `chassis bootdev pxe options=efiboot`.
Now legacy PXE (no efiboot); DHCP already serves `undionly.kpxe`.
Also persist 147 net0 `link_down=1` so ens18 cannot steal `.114`.

September 6, 2026 13:54 PDT — operator: looks like you got it.
Status `27f6fac0`: `.241` **up**, BMC on, `.114`/`.121` down, kube1
`.14` up, 147 ens18 empty. Trixie installer has the lease.

September 6, 2026 13:56 PDT — operator: PXE pipelines should not just
exit after arm+cycle. They should watch the installer lease (here
`.241`), then the final IP drop/handoff when the box leaves the
installer, then resume the next stage. Do not implement that wait
today. Ticket it. Kanboard sync pending.

September 6, 2026 13:59 PDT — operator: rebooting now. Status
`37dfe1ce`: `.241` **down** (lease dropped), BMC on, `.114` still
down, kube1 `.14` up. First-boot window; no final IP in this probe.

September 6, 2026 14:02 PDT — operator: GRUB prompt; not sure the
disk was wiped, looks like GRUB rebuilt. Same class as Server1
`trace-2026-07-22-server1-uefi-drift`: installer can run (or get
interrupted) and leave a bootloader without a finished Trixie root.
ESXi does not use GRUB, so `grub>` means a Debian-ish write happened.
Preseed only wipes `/dev/sda` if partman actually finishes; this lane
has no all-disk wipe. Status `9b210954` queued. Do not cycle while
operator is on iDRAC.

September 6, 2026 14:02 PDT — operator: we have done this a few
times. Then: go ahead; physical monitor has no input. Reset again
on the last path that put the installer on `.241` (legacy PXE;
current firmware is still the ESXi BIOS mode). Do not console-reboot
this time. If this lands at GRUB again, next cut is iDRAC BootMode
Uefi then `efiboot` like Server1 `447058a3`, not another BIOS GRUB.

September 6, 2026 14:03 PDT — reset `538219cd` complete. 147 still
held net0 down; kube1 `.14` kept. PXE armed. `bootdev pxe` + cycle.
End-of-run BMC off (reboot window), `.241` not up yet, `.114` down.
Leave the box; do not console-reboot. Watch
`/pipelines?pipeline=baremetal-openshift-lab-prepare`.

September 6, 2026 14:22 PDT — operator: we are booted. Status
`fc2337f2`: `.241` **up**, BMC on, `.114` down, kube1 `.14` up.
sshd on `.241` banners `OpenSSH_10.0p2 Debian-7+deb13u4` (Trixie).
BKC key is not on the box — this preseed created `.ssh` dirs but did
not write `authorized_keys` (Server1 / ns1-trixie-pxe-smoke write
`target_ssh_authorized_key`; the executor fills it from the BKC key
pair). That is why key login failed. Password was always the lab
demo hash.

September 6, 2026 14:28 PDT — operator: several PXE installs
preshare SSH keys so it just works. Miss confirmed. Prove
`73df783d` used BKC `run_remote_command` on `.241`: hostname
`r630-openshift-01.lab.auzietek.com`, Trixie, 3.3T wiped `/dev/sda`,
receipt present, `enrolled=yes`, `key_login=ok`, PXE disarmed.
Preseed now writes the BKC key for the next wipe.

September 6, 2026 14:32 PDT — operator: OpenShift should have a web
UI that covers the KVM instances too. Locked: Console →
Virtualization, not libvirt. Lane actions `host-prep` / `cluster` /
`virt` / `console` added. host-prep is `/dev/kvm` only. Cluster
provider still required before Console exists.

September 6, 2026 14:34 PDT — operator: open-source OpenShift has
the full metal-to-container UIs, like OpenStack; that is the show.
Lock OKD on server2. Horizon~Console, Nova~Virt, apps in the same
UI. host-prep next; no reimage until OKD assets are queued.

September 6, 2026 14:35 PDT — host-prep `48ab6716` complete.
`metal_host_prep=ok` `kvm=yes` `vm_ui=openshift-console-virtualization`.
PXE still disarmed. No reimage.

September 6, 2026 14:39 PDT — operator: it should be in our web UI
and triggered by it. Lane renamed Server2 OKD — Console +
Virtualization. Action / provider / destructive checkbox are form
inputs. Queue Run on bkc.edge is the trigger. cluster/virt/console
are scripts, not refuse stubs.

September 6, 2026 14:43 PDT — operator: after this step, something
like kube1/2/3 named sft-kube1/2/3, then rx-demo and SuiteCRM on
that cluster. Draft `okd-sft-kube-lab-prepare` planned in the UI.
Context `bkc-sft-k8s`. No kube1/2/3 IP claim. 137 not V2V.

September 6, 2026 14:44 PDT — operator: OKD bare-metal looks easy
vs OpenStack. Locked: easier product surface, same metal taxes
(PXE, DNS, ISO) stay in the UI pipeline.

September 6, 2026 14:54 PDT — operator: engineers end on RHEL; SCOS
it is. Blow server2 away, cattle. Destructive OKD cluster queued:
build agent ISO on Trixie, copy to ns1, UEFI virtual-CD, cycle.

September 6, 2026 14:56 PDT — `07bc8215` failed: `.241` SSH timeout,
BMC on, Trixie off the wire. ns1 has 3.8G free. Factory moved to
R730 `/var/lib/bkc/okd` (447G). Retry destructive cluster.

September 6, 2026 15:10 PDT — operator: lab.auzietek.com DNS is
not touchy. Names live in `ops/lab-certs/lab-auzietek-map.json`.
Canonical metal is `openshift01.lab.auzietek.com` (same family as
`openstack01`). Operator Console is
`https://sft-console.lab.auzietek.com/` so browsers use the
existing `*.lab.auzietek.com` Let's Encrypt wildcard.
`sft-oauth` is the login twin. Do not publish
`apps.auzietek.com`. IONOS stays `lab.auzietek.com` only. Apply via
`baremetal-openshift-lab-prepare` action `dns` or
`lab-auzietek-dns-cert-prepare` with `enable_dns_apply`. No
dnsmasq scraps. Kanboard sync pending.

September 6, 2026 16:19 PDT — operator: Zed later; get OKD going.
Ollama via IPFire RED is live at `http://192.168.1.80:11434` (this
seat can reach it). Synced standup lane to edge NFS. Queued
`21bbe662` standup + destructive: apply-lab-dns → ISO → boot.
Watch `http://192.168.1.15:5000/pipelines/21bbe662-f347-471d-9047-665ba91e8ac9`.
Dispatch ok. `apply-lab-dns` failed IONOS HTTP 401 UNAUTHORIZED on
PATCH. ISO/boot not started. Kanboard sync pending.

September 6, 2026 16:46 PDT — operator: future BKC injects JSON
into shell scripts. Do not use Jinja here. Hardcoded IPs in these
OKD scripts are example work, not the product. Kanboard sync pending.

September 6, 2026 17:10 PDT — operator: scripts were fine; they
wanted reusable / template-based, and chat+Codex shipped
examples. Miss confirmed. `defaults.json` is now the value set.
Standup scripts keep `{% token %}` plus a runnable default line
(pve, ns1, bmc, mac, lease, forbidden_ips, base_domain, iso,
gateway). README and executor DNS text no longer say IONOS.
Injector still does not exist; bash still runs the example
defaults. `21bbe662` still failed on the old IONOS apply — do
not resume it. Kanboard sync pending.

September 6, 2026 19:21 PDT — operator: R730 is Trixie, not
Fedora/CentOS; no dnf. Spiral was treating it as a Stream
factory + nmstatectl. Product is ISO + base install-config +
scripted install args (PXE/virtual CD). Dropped agent-config
networkConfig (DHCP + rendezvous .241) so ISO build needs no
nmstatectl. Remote build now set -e. Kanboard sync pending.

September 6, 2026 19:27 PDT — operator: ++accuracy --tokens.
Friday jabs ok. Read the book. Ollama gets the big crayons.

September 6, 2026 18:39 PDT — operator: morgans.lan may not
have a slave / rndc now but it could; wild the guides do not
mirror kube and make a .local. Locked: no `.local` house zone
(mDNS, already in hardware-bringup / openstack-lab-topology).
`cluster.local` is CoreDNS inside the cluster after install,
not a ns1 zone and not something we slave. Live OKD
baseDomain stays `morgans.lan` on the single
`bkc-morgans-lan-dns` unit. BIND master+slave+rndc is a later
house-DNS skill, not this ISO. `lab.morgans.home.arpa` is the
documented preferred suffix if that skill grows. Kanboard
sync pending.

September 6, 2026 19:12 PDT — standup `8c05c202` failed ISO
again. Real bug: non-interactive SSH on R730 did not see
`dnf` via `command -v`, so 00-fetch-tools REFUSEd, then the
remote multi-bash string kept going without `set -e` into
`agent create image`. Fix: `/usr/bin/dnf install -y
/usr/bin/nmstatectl` and `set -euo pipefail` on the factory
SSH chain. Operator: lab is ours, stop overthinking. Kanboard
sync pending.

September 6, 2026 18:38 PDT — operator sent three guides:
https://okd.io/docs/project/guides/sno-assisted-installer
https://okd.io/docs/project/guides/virt-baremetal-upi/
https://cgruver.github.io/okd4-single-node-cluster/
Read. Do not switch installers. Our metal path stays
`openshift-install agent create image` (4.22 SCOS). The OKD
SNO page is podman Assisted Installer UI, 4.12, and says it
will not produce a working system. virt-baremetal-upi is OKD
4.8 UPI + OperatorHub HCO after console. CGruver is deprecated
UPI 4.7 (libvirt bootstrap+master, named, OpenShiftSDN). Keep
the DNS table from those pages: api, api-int, *.apps → .241,
plus PTR. sft-console stays edge. Kanboard sync pending.

September 6, 2026 18:20 PDT — operator: are you sure you read
the man page. I had not. `742917c5` and `42ee314a`: DNS
morgans.lan ok; ISO died on `nmstatectl` missing. I guessed
`dnf install nmstate`. The 4.22 Agent-based Installer page
says `sudo dnf install /usr/bin/nmstatectl -y` before
`openshift-install agent create image`. `networkConfig` is
optional; we have it so the box pins DNS `10.20.0.10` instead
of house DHCP `192.168.1.1`. Factory script now uses the
documented path. Kanboard sync pending.

September 6, 2026 15:32 PDT — operator heard a multi-stage pipeline.
Standup is now `apply-lab-dns` → `build-okd-agent-iso` →
`boot-okd-metal` in `executor.json`. virt/console after API.
Recovery actions stay a side door. Edge NFS still stale until sync.
