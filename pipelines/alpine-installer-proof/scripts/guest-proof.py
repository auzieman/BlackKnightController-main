"""Call the installed public backend against only the EIFYDPROOF disk."""
import json
import os
from pathlib import Path
import runpy
import secrets
import subprocess
import sys
import tempfile

sys.path.insert(0, '/usr/libexec')
backend = runpy.run_path('/usr/libexec/eifyd-install')
storage = backend['storage']
phase = sys.argv[1]
if phase == 'install':
    subprocess.run(['apk', '--no-cache', 'add', 'tree'], check=True)
    subprocess.run(['apk', '--no-cache', 'fix', '--reinstall', 'e-theme-transient-color'], check=True)
    subprocess.run(['tree', '--version'], check=True)
    print('PUBLIC REPOSITORY PROOF: native install and signed theme reinstall passed.', flush=True)
inventory = storage.disks()
print('PROOF DISK INVENTORY: ' + json.dumps(inventory), flush=True)
proof_links = list(Path('/dev/disk/by-id').glob('*EIFYDPROOF'))
proof_paths = {str(p.resolve()) for p in proof_links}
found = [d for d in inventory if d.get('serial') == 'EIFYDPROOF' or d['path'] in proof_paths]
assert len(found) == 1, 'Expected exactly one tagged disposable disk'
disk = found[0]['path']
assert not storage.in_use(found[0]), 'Proof disk is mounted or in use'
assert int(found[0]['size']) == 100*1024**3, 'Unexpected proof disk size'
if phase == 'flatpak-check':
    separator = 'p' if disk[-1].isdigit() else ''
    with backend['workspace']() as work:
        mount = work/'target'
        mount.mkdir()
        subprocess.run(['mount', disk+separator+'3', str(mount)], check=True)
        try:
            args = ['list', '--system', '--app', '--columns=application']
            result = subprocess.run(['chroot', str(mount), 'flatpak', *args], text=True, capture_output=True)
            print('ORIGINAL CHROOT EXIT:', result.returncode, flush=True)
            print('ORIGINAL CHROOT STDERR:', result.stderr, flush=True)
            env = os.environ.copy()
            env['FLATPAK_SYSTEM_DIR'] = str(mount/'var/lib/flatpak')
            result = subprocess.run(['flatpak', *args], env=env, text=True, capture_output=True)
            print('NATIVE TARGET EXIT:', result.returncode, flush=True)
            print('NATIVE TARGET STDERR:', result.stderr, flush=True)
            print('NATIVE TARGET APPS:', result.stdout, flush=True)
            result.check_returncode()
        finally:
            subprocess.run(['umount', str(mount)], check=True)
    sys.exit(0)
plan = dict(disk=disk, username='eifydtest', hostname='eifyd-proof', timezone='UTC', root_gib=48,
            flatpak=['com.github.tchx84.Flatseal'])
if phase == 'preserve':
    separator = 'p' if disk[-1].isdigit() else ''
    plan.update(mode='existing', root=disk+separator+'3', home=disk+separator+'4',
                boot_partition=disk+separator+'2', format_home=False, format_boot=True)
    with tempfile.TemporaryDirectory() as mount:
        subprocess.run(['mount', plan['home'], mount], check=True)
        try:
            (Path(mount)/'eifyd-preservation-proof.txt').write_text('keep this home filesystem\n')
        finally:
            subprocess.run(['umount', mount], check=True)
receipt, token = storage.inspect(plan)
print(storage.describe(receipt), flush=True)
# Ephemeral test-account password: never printed or persisted outside this process.
backend['install'](receipt['plan'], token, secrets.token_urlsafe(24))
home = next(r['device'] for r in receipt['partitions'] if r['mount'] == '/home')
root = next(r['device'] for r in receipt['partitions'] if r['mount'] == '/')
with tempfile.TemporaryDirectory() as mount:
    subprocess.run(['mount', root, mount], check=True)
    try:
        target = Path(mount)
        assert 'eifydtest:x:' in (target/'etc/passwd').read_text()
        assert 'root:!:' in (target/'etc/shadow').read_text()
        assert not (target/'etc/sudoers.d/alpine-live').exists()
        assert '/home' in (target/'etc/fstab').read_text()
        assert (target/'var/lib/eifyd/installation.json').is_file()
        assert (target/'usr/bin/enlightenment').exists()
        print('TARGET PROOF: user, locked root, removed live sudo, home fstab, receipt and E executable verified.')
    finally:
        subprocess.run(['umount', mount], check=True)
if phase == 'preserve':
    with tempfile.TemporaryDirectory() as mount:
        subprocess.run(['mount', '-o', 'ro,noload', home, mount], check=True)
        try:
            assert (Path(mount)/'eifyd-preservation-proof.txt').read_text() == 'keep this home filesystem\n'
            print('HOME PRESERVATION PROOF: sentinel survived reinstall.')
        finally:
            subprocess.run(['umount', mount], check=True)
