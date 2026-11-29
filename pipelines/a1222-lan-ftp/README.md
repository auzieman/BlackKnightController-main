# A1222 lab FTP

Active task, 2026-10-26: user authorized establishing ftp.lab.auzietek.com for
A1222/MuIRC and theme transfers, explicitly lab/LAN only. Existing lab/Swarm/VM
execution is authorized. Owner: BKC bounded service pipeline on lab-edge.

Plan: pinned Alpine 3.24.2 image, native pyftpdlib package, nonroot constrained
container on 192.168.1.15, TCP 21 and passive 30000–30009. Read-only anonymous
downloads; virtual a1222 login can write only uploads. Password material is
created on edge outside source and logs; server receives only its salted hash.
Allow only 192.168.1.0/24, 10.20.0.0/24 and local bridge health-check traffic.
DNS uses existing ns1 IONOS helper; RFC1918 answer follows other lab services.
No public NAT or IPFire WAN rule. Native Amiga client test remains separate.

Rollback: stop/remove only a1222-lan-ftp container; retain /srv/a1222-ftp data
and /var/lib/bkc/a1222-ftp secrets. Remove only the dedicated hostname if needed.
Acceptance: FTP hostname resolution, passive binary download checksum, denied
anonymous write and denied user download overwrite, authenticated upload and
retrieval, wrong-password rejection, persisted state and constrained runtime.
Plain FTP is for this lab; do not expose it through internet forwarding.

Gitea remains source control. FTP distributes archives/binaries and receives
uploads without assuming the A1222 has a compatible Git/TLS client. E theme EDJs
are Linux Enlightenment packages, not native AmigaOS themes.


Result: BKC run `760c90ca-6ae5-46dd-b341-5eb5b82c137a` completed. Image built
from pinned Alpine 3.24.2 with py3-pyftpdlib 2.2.0-r1. Service is running on
lab-edge. Existing ns1 IONOS helper created only the dedicated CNAME to
swarm1.lab.auzietek.com; workstation resolution returns 192.168.1.15. No local
DNS daemon restart, IPFire/WAN forwarding or existing service change.

Passive listing/download, 1-MiB binary upload/retrieval/checksum, wrong-password
rejection, anonymous write denial, authenticated download-write denial, path
escape denial and foreign active-mode target denial all pass. Files persist in
/srv/a1222-ftp; container restart policy is unless-stopped, nonroot UID 10001,
read-only rootfs, dropped capabilities, 0.25 CPU and 128 MiB memory limit.
No actual A1222 client test or Amiga binary publication claimed.

Connect: ftp.lab.auzietek.com, port 21, plain FTP, passive mode. Anonymous
read-only login exposes downloads. The a1222 login sees /downloads and /uploads;
only uploads is writable. Credentials are stored privately on the workstation
at ~/.local/share/a1222-ftp/login.txt (0600), with the original retained only
on edge under /var/lib/bkc/a1222-ftp. Credentials are never included in Git,
images, logs or this evidence. Use a dedicated FTP credential, not account reuse.

Protocol/library reference: https://pyftpdlib.readthedocs.io/en/latest/api.html

Final check: uploaded test bytes and virtual-user login survive a container
restart. Runtime UID, read-only root filesystem and limits were inspected and
match the declared configuration. See verification-20261026.json.
