#!/usr/bin/env python3
"""Restore intended key-only SSH; validate before reload and retain rollback."""
from pathlib import Path
import datetime
import subprocess

def run(*args):
    return subprocess.run(args, check=True, text=True, capture_output=True)

target = Path('/etc/ssh/sshd_config.d/00-auzietek-key-access.conf')
cloud_dropin = Path('/etc/ssh/sshd_config.d/50-cloud-init.conf')
stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
backup = Path('/var/lib/bkc/ionos-ssh-repair') / stamp
backup.mkdir(parents=True, mode=0o700)
before = run('/usr/sbin/sshd', '-T').stdout
(backup / 'effective-before.txt').write_text(before)
old = target.read_bytes() if target.exists() else None
cloud_old = cloud_dropin.read_bytes() if cloud_dropin.exists() else None
if cloud_old is not None:
    (backup / '50-cloud-init.conf').write_bytes(cloud_old)
if old is not None:
    (backup / 'previous.conf').write_bytes(old)
settings = '''# Managed repair: cloud-init previously overrode key-only authentication.
PubkeyAuthentication yes
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin prohibit-password
LoginGraceTime 30
MaxStartups 30:30:100
PerSourceMaxStartups 3
'''
try:
    # Keep ordinary sshd policy authoritative; archive the stale password override.
    cloud_dropin.unlink(missing_ok=True)
    target.write_text(settings)
    target.chmod(0o644)
    run('/usr/sbin/sshd', '-t')
    after = run('/usr/sbin/sshd', '-T').stdout
    effective = dict(line.split(' ', 1) for line in after.splitlines())
    for key, expected in [('passwordauthentication', 'no'),
                          ('kbdinteractiveauthentication', 'no'),
                          ('pubkeyauthentication', 'yes'),
                          ('logingracetime', '30'),
                          ('persourcemaxstartups', '3')]:
        if effective.get(key) != expected:
            raise RuntimeError(f'Effective {key} does not match {expected}')
    run('systemctl', 'reload', 'ssh')
    run('systemctl', 'is-active', 'ssh')
    (backup / 'effective-after.txt').write_text(after)
except BaseException:
    if cloud_old is not None:
        cloud_dropin.write_bytes(cloud_old)
    if old is None:
        target.unlink(missing_ok=True)
    else:
        target.write_bytes(old)
    run('/usr/sbin/sshd', '-t')
    run('systemctl', 'reload', 'ssh')
    raise
print('SSH configuration validated and reloaded; existing sessions preserved.')
print('Receipt and prior configuration: ' + str(backup))
print('Rollback: restore previous.conf if present, otherwise remove ' + str(target)
      + '; run sshd -t && systemctl reload ssh')
