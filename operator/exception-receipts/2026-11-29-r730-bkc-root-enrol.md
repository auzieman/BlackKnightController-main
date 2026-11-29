# Exception receipt — 2026-11-29 — enrol the rebuilt R730 for BKC (key-only root)

- Approval: user, in session ("re-enable remote root and copy bkc's key there").
- Why direct: the R730 was rebuilt as a bare-metal Debian Trixie build host. BKC held no credential for it,
  so `bkc_cli.py scan-subnet --install-key` could not enrol it.
- Action on r730-trixie (10.20.0.130), via owner + sudo:
  - appended the BKC worker public key (`/app/keys/bkc_id_rsa.pub`, `root@ns1.lab.auzietek.com`) to
    `/root/.ssh/authorized_keys` (0600, in /root/.ssh 0700)
  - added `/etc/ssh/sshd_config.d/05-bkc-root.conf`: `PermitRootLogin prohibit-password`. No earlier
    PermitRootLogin directive existed. `sshd -t` passed, then `systemctl reload ssh`.
- Effective: permitrootlogin=without-password (key-only root). passwordauthentication=yes still applies to
  non-root users. This is unchanged, and whether to tighten it is a separate decision.
- Validation: from the edge BKC container, `ssh -i /app/keys/bkc_id_rsa root@10.20.0.130` returns
  `r730-trixie root none`. Host key ED25519 SHA256:MT/PFoA7VYtAlQc8EtkMCGHjCjOKAaMqC+upr2T9CYQ.
- Rollback: remove the drop-in and that authorized_keys line, then reload ssh.
- Reconciliation debt: record the R730 in BKC inventory (node, role build-host, host key) and pin that host
  key in the Tabor lane's known_hosts.
