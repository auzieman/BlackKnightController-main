"""Build a guarded resale USB ISO. Run on host with xorriso, cpio and openssl.
The output directory contains a private one-time owner password: never commit it.
This script creates an image only; it does not write a block device.
"""
import argparse, gzip, hashlib, json, os, secrets, shutil, subprocess, sys
from pathlib import Path

source = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('iso', type=Path)
parser.add_argument('out', type=Path)
parser.add_argument('--quick', action='store_true')
parser.add_argument('--perc-tools', type=Path, help='Directory containing static perccli64 and jq; enables guarded PERC preparation')
parser.add_argument('--target-mac', choices=['20:04:0f:e9:70:40', '80:18:44:de:fd:38'], default='20:04:0f:e9:70:40')
options = parser.parse_args()
iso = options.iso.resolve()
out = options.out.resolve()
quick = options.quick
target_mac = options.target_mac
target_label = ':'.join(target_mac.split(':')[-2:]).upper()
out.mkdir(parents=True, exist_ok=True)
os.chmod(out, 0o700)
expected = 'a7ef94ac2fb9a7fec454552abd629b7cc9d5155c886165a45649f5ce6167e355'
assert hashlib.file_digest(iso.open('rb'), 'sha256').hexdigest() == expected, 'Official ISO checksum mismatch'

def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)

for name in ['install.amd/initrd.gz', 'md5sum.txt']:
    dst = out / Path(name).name
    run('xorriso', '-osirrox', 'on', '-indev', str(iso), '-extract', '/' + name, str(dst))

# Ignore USB installation media, but refuse multiple internal drives.
guard = (source / 'disk-guard.sh').read_text().replace(
    'disks=$(list-devices disk)',
    '''disks=''
for candidate in $(list-devices disk); do
 candidate_name=${candidate#/dev/}
 [ "$(cat /sys/class/block/$candidate_name/removable)" = 0 ] || continue
 case "$(readlink -f /sys/class/block/$candidate_name/device)" in *usb*) continue;; esac
 disks="$disks $candidate"
done''')
assert guard != (source / 'disk-guard.sh').read_text()
if quick:
    start = guard.index('sectors=$(cat ')
    end = guard.index('. /usr/share/debconf/confmodule', start)
    guard = guard[:start] + "printf 'User selected repartition/install only. No complete disk overwrite or sanitization performed.\\n' > /tmp/bkc-resale-install.complete\n" + guard[end:]
    assert 'dd if=' not in guard
guard = guard.replace('20:04:0f:e9:70:40', target_mac).replace('R630 70:40', 'R630 '+target_label)
if options.perc_tools:
    guard = guard.replace("disks=''", ". /bkc-perc/perc-prepare.sh\ndisks=''", 1)
embedded = out / 'embedded'
embedded.mkdir(exist_ok=True)
(embedded / 'bkc-disk-guard.sh').write_text(guard)
run('sh', '-n', str(embedded / 'bkc-disk-guard.sh'))
credential = out / 'owner-login.json'
if not credential.exists():
    fd = os.open(credential, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w') as f:
        json.dump({'username': 'owner', 'password': secrets.token_urlsafe(24),
                   'change_required_at_first_login': True}, f, indent=2)
password = json.loads(credential.read_text())['password']
pw_hash = subprocess.check_output(['openssl', 'passwd', '-6', '-stdin'], input=password+'\n', text=True).strip()
preseed = (source / 'preseed.cfg.in').read_text().replace('r630-trixie-7040', 'r630-trixie-'+target_label.replace(':', '').lower())
lines = []
for line in preseed.splitlines():
    if line.startswith('d-i partman/early_command '):
        line = "d-i partman/early_command string sh /bkc-disk-guard.sh || { echo 'Disk guard failed; stopped' >/dev/console; while :; do sleep 3600; done; }"
    if line.startswith('d-i preseed/late_command '):
        line = 'd-i preseed/late_command string sh /bkc-finish.sh'
    if line.startswith('d-i pkgsel/include '):
        line = 'd-i pkgsel/include string openssh-server sudo'
    if line.startswith('d-i netcfg/get_domain '):
        line = 'd-i netcfg/get_domain string localdomain'
    if line.startswith('d-i clock-setup/ntp '):
        line = 'd-i clock-setup/ntp boolean false'
    lines.append(line)
lines.extend(['d-i passwd/user-password-crypted password '+pw_hash,
              'd-i netcfg/enable boolean false',
              'd-i apt-setup/use_mirror boolean false',
              'd-i apt-setup/services-select multiselect',
              'd-i cdrom-detect/eject boolean false',
              'd-i debian-installer/exit/poweroff boolean true'])
(embedded / 'preseed.cfg').write_text('\n'.join(lines)+'\n')
(embedded / 'bkc-finish.sh').write_text('''#!/bin/sh
set -eu
cp /tmp/bkc-resale-wipe.complete /target/var/log/resale-wipe.txt
in-target chage -d 0 owner
nic=''
for address in /sys/class/net/*/address; do
 if grep -qi '^20:04:0f:e9:70:40$' "$address"; then nic=${address%/address}; nic=${nic##*/}; fi
done
[ -n "$nic" ]
printf 'auto lo\\niface lo inet loopback\\n\\nallow-hotplug %s\\niface %s inet dhcp\\n' "$nic" "$nic" >/target/etc/network/interfaces
printf 'deb https://deb.debian.org/debian trixie main non-free-firmware\\ndeb https://deb.debian.org/debian trixie-updates main non-free-firmware\\ndeb https://security.debian.org/debian-security trixie-security main non-free-firmware\\n' >/target/etc/apt/sources.list
''')
if quick:
    finish = embedded / 'bkc-finish.sh'
    finish.write_text(finish.read_text().replace('/tmp/bkc-resale-wipe.complete', '/tmp/bkc-resale-install.complete').replace('/target/var/log/resale-wipe.txt', '/target/var/log/resale-install.txt'))
finish = embedded / 'bkc-finish.sh'
finish.write_text(finish.read_text().replace('20:04:0f:e9:70:40', target_mac))
run('sh', '-n', str(finish))
if options.perc_tools:
    bundle = embedded / 'bkc-perc'
    bundle.mkdir()
    for name in ['perccli64', 'jq']:
        shutil.copyfile(options.perc_tools / name, bundle / name)
        (bundle / name).chmod(0o755)
    for name in ['perc-prepare.sh', 'perc-guard.jq']:
        shutil.copyfile(source / name, bundle / name)
    finish.write_text(finish.read_text() + 'cp /tmp/bkc-perc.complete /target/var/log/resale-perc.txt\ncp -r /tmp/bkc-perc /target/var/log/resale-perc\n')
archive = subprocess.check_output(['cpio', '-o', '-H', 'newc'],
    input=('\n'.join(str(p.relative_to(embedded)) for p in sorted(embedded.rglob('*'))) + '\n').encode(), cwd=embedded)
initrd = out / 'initrd.gz'
initrd.chmod(0o600)
with initrd.open('ab') as f:
    f.write(gzip.compress(archive, mtime=0))
# Explicit opt-in, with a harmless default. The installation then needs no input.
kargs = 'auto=true priority=critical interface=auto --- quiet'
(out / 'grub.cfg').write_text('''set default=0
set timeout=-1
menuentry 'STOP - no disks changed (choose next entry to wipe)' {
    halt
}
menuentry 'R630 70:40 - FULL HDD WIPE and unattended Trixie install' {
    linux /install.amd/vmlinuz '''+kargs+'''
    initrd /install.amd/initrd.gz
}
''')
(out / 'isolinux.cfg').write_text('''DEFAULT vesamenu.c32
PROMPT 0
TIMEOUT 0
MENU TITLE R630 70:40 resale installer - erases sole internal HDD
LABEL stop
 MENU LABEL STOP - no disks changed
 MENU DEFAULT
 LOCALBOOT 0
LABEL resale
 MENU LABEL FULL HDD WIPE and unattended Trixie install
 KERNEL /install.amd/vmlinuz
 APPEND initrd=/install.amd/initrd.gz '''+kargs+'\n')
if quick:
    for name in ['grub.cfg', 'isolinux.cfg']:
        menu = out / name
        menu.write_text(menu.read_text().replace('FULL HDD WIPE and unattended Trixie install', 'REPARTITION and install Trixie - no full wipe').replace('choose next entry to wipe', 'choose next entry to install').replace('erases sole internal HDD', 'repartitions sole internal HDD'))
for name in ['grub.cfg', 'isolinux.cfg']:
    menu = out / name
    menu.write_text(menu.read_text().replace('R630 70:40', 'R630 '+target_label))
if options.perc_tools:
    for name in ['grub.cfg', 'isolinux.cfg']:
        menu = out / name
        menu.write_text(menu.read_text().replace('REPARTITION', 'RESET PERC + REPARTITION').replace('FULL HDD WIPE', 'RESET PERC + FULL HDD WIPE'))
mapping = {'/install.amd/initrd.gz': initrd, '/boot/grub/grub.cfg': out/'grub.cfg',
           '/isolinux/isolinux.cfg': out/'isolinux.cfg'}
sums = out/'md5sum.txt'
sums.chmod(0o600)
updated = []
for line in sums.read_text().splitlines():
    digest, name = line.split(maxsplit=1)
    path = '/' + name.removeprefix('./')
    if path in mapping:
        digest = hashlib.md5(mapping[path].read_bytes()).hexdigest()
    updated.append(digest+'  '+name)
sums.write_text('\n'.join(updated)+'\n')
mapping['/md5sum.txt'] = sums
image = out/'r630-trixie-resale.iso'
assert not image.exists(), 'Output image already exists'
args = ['xorriso', '-indev', str(iso), '-outdev', str(image)]
for dest, local in mapping.items():
    args += ['-map', str(local), dest]
args += ['-boot_image', 'any', 'replay']
run(*args)
image.chmod(0o600)
receipt = {'source_sha256': expected, 'image_sha256': hashlib.file_digest(image.open('rb'), 'sha256').hexdigest(),
           'mac': target_mac, 'mode': 'Offline unattended after explicit wipe-menu selection; powers off on success',
           'credentials': 'Private owner-login.json; password change required on first login',
           'target': 'Sole non-USB non-removable HDD on 16 GB PowerEdge R630', 'hardware_boot_tested': False}
receipt['full_disk_overwrite'] = not quick
receipt['perc_preparation'] = bool(options.perc_tools)
if options.perc_tools:
    receipt['perc_tools_sha256'] = {name: hashlib.sha256((options.perc_tools / name).read_bytes()).hexdigest() for name in ['perccli64', 'jq']}
if quick:
    receipt['mode'] = 'Offline unattended repartition/install only; no full overwrite or sanitization; powers off on success'
(out/'build-receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
print(json.dumps(receipt, indent=2))
