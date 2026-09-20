# IONOS SSH access repair — 2026-09-20

Target: root@74.208.45.165. User authorized repairing the observed login drops
and using the workstation key. Repeated MaxStartups throttling is confirmed in
auth.log; unauthenticated password attempts fill the listener. Main sshd_config
says PasswordAuthentication no, but the earlier cloud-init include sets yes.
Fail2ban is not installed. Web/Swarm services are running and resources healthy.

Plan: deliver the tracked repair script through the authenticated workstation
connection, preserving that session and all authorized keys. Restore key-only
authentication in an earlier drop-in; grace time 30 seconds, per-source pending
limit 3, global startup threshold 30:30:100. Validate effective config and reload,
not restart. Script retains a receipt and rolls back on validation/reload failure.
Verify new workstation and BKC key connections afterward. BKC publication run
92c6e328-2546-4168-a937-ce605edd21de records the failed access that prompted this.
This repair uses the operator-requested workstation-key route; it is not a
successful BKC deployment run and does not install new authorized keys.

Applied at 18:17:22 UTC. Script validated sshd config and effective values,
reloaded SSH successfully, and retained receipt at
/var/lib/bkc/ionos-ssh-repair/20260920T181722Z. A fresh, non-multiplexed
workstation-key login succeeded and confirmed key-only authentication.

BKC fresh-key login also succeeded at 18:19:08 UTC using the pipeline’s
/app/keys/bkc_id_rsa and /tmp/bkc-edge-storage-known_hosts settings.
The initial ad-hoc verification used the wrong known-hosts location; no
server authorized-key changes were needed. Both operator and BKC access
are now confirmed after the SSH reload.
