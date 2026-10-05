"""Build Debian's interactive text installer with SSH network-console and PERC diagnostics.
No automatic controller reset, partitioning, password, or hardware-identity gate.
Requires host xorriso and cpio. Writes an ISO only, never a block device.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('iso', type=Path)
parser.add_argument('out', type=Path)
parser.add_argument('--perc-tools', type=Path, required=True)
a = parser.parse_args()
iso, out = a.iso.resolve(), a.out.resolve()
expected = 'a7ef94ac2fb9a7fec454552abd629b7cc9d5155c886165a45649f5ce6167e355'
assert hashlib.file_digest(iso.open('rb'), 'sha256').hexdigest() == expected
out.mkdir(mode=0o700, parents=True, exist_ok=True)
image = out/'r630-trixie-interactive.iso'
assert not image.exists(), 'Use a fresh output directory'
def run(*args, **kw):
    return subprocess.run(args, check=True, **kw)
for name in ['install.amd/initrd.gz', 'md5sum.txt']:
    run('xorriso', '-osirrox', 'on', '-indev', str(iso), '-extract', '/'+name, str(out/Path(name).name))
# Check network-console is actually on this medium, not dependent on a mirror.
listing = subprocess.check_output(['xorriso', '-indev', str(iso), '-find', '/pool', '-name', 'network-console*.udeb'], text=True)
assert 'network-console_' in listing
embedded = out/'embedded'
embedded.mkdir()
(embedded/'bkc-perc').mkdir()
for name in ['perccli64', 'jq']:
    shutil.copyfile(a.perc_tools/name, embedded/'bkc-perc'/name)
    (embedded/'bkc-perc'/name).chmod(0o755)
(embedded/'preseed.cfg').write_text('''d-i debian-installer/locale string en_US.UTF-8
d-i keyboard-configuration/xkb-keymap select us
d-i netcfg/enable boolean true
d-i netcfg/choose_interface select auto
d-i netcfg/get_hostname string r630-installer
d-i netcfg/get_domain string localdomain
d-i anna/choose_modules string network-console
''')
(embedded/'bkc-status').write_text('''#!/bin/sh
# Read-only diagnostics. PERC output and installer logs remain available in RAM.
mkdir -p /tmp/bkc-diagnostics
{
 date
 cat /sys/class/dmi/id/product_name
 cat /proc/partitions
 ip -4 addr
 ip route
 /bkc-perc/perccli64 /call show all J
 tail -n 100 /var/log/syslog
} > /tmp/bkc-diagnostics/status.txt 2>&1
cat /tmp/bkc-diagnostics/status.txt
''')
(embedded/'bkc-status').chmod(0o755)
run('sh', '-n', str(embedded/'bkc-status'))
archive = subprocess.check_output(['cpio', '-o', '-H', 'newc'], cwd=embedded,
    input=('\n'.join(str(p.relative_to(embedded)) for p in sorted(embedded.rglob('*')))+'\n').encode())
initrd = out/'initrd.gz'
initrd.chmod(0o600)
with initrd.open('ab') as f:
    f.write(gzip.compress(archive, mtime=0))
kargs = 'priority=medium interface=auto DEBIAN_FRONTEND=newt ---'
(out/'grub.cfg').write_text("""set default=0
set timeout=-1
menuentry 'STOP - no disks changed' {
    halt
}
menuentry 'Trixie text installer + SSH - interactive disk setup' {
    linux /install.amd/vmlinuz """+kargs+"""
    initrd /install.amd/initrd.gz
}
""")
(out/'isolinux.cfg').write_text('''DEFAULT vesamenu.c32
PROMPT 0
TIMEOUT 0
MENU TITLE Trixie interactive installer with SSH
LABEL stop
 MENU LABEL STOP - no disks changed
 MENU DEFAULT
 LOCALBOOT 0
LABEL interactive
 MENU LABEL Trixie text installer + SSH - interactive disk setup
 KERNEL /install.amd/vmlinuz
 APPEND initrd=/install.amd/initrd.gz '''+kargs+'\n')
mapping = {'/install.amd/initrd.gz': initrd, '/boot/grub/grub.cfg': out/'grub.cfg', '/isolinux/isolinux.cfg': out/'isolinux.cfg'}
sums = out/'md5sum.txt'
sums.chmod(0o600)
lines = []
for line in sums.read_text().splitlines():
    digest, name = line.split(maxsplit=1)
    path = '/'+name.removeprefix('./')
    if path in mapping: digest = hashlib.md5(mapping[path].read_bytes()).hexdigest()
    lines.append(digest+'  '+name)
sums.write_text('\n'.join(lines)+'\n')
mapping['/md5sum.txt'] = sums
args = ['xorriso', '-indev', str(iso), '-outdev', str(image)]
for dest, local in mapping.items(): args += ['-map', str(local), dest]
run(*args, '-boot_image', 'any', 'replay')
image.chmod(0o600)
receipt = {'source_sha256': expected, 'image_sha256': hashlib.file_digest(image.open('rb'), 'sha256').hexdigest(),
 'mode': 'Interactive newt TUI, DHCP, Debian network-console SSH', 'automatic_disk_changes': False,
 'hardware_identity_guards': False, 'full_disk_overwrite': False,
 'ssh_login': 'installer; temporary password chosen at local network-console prompt',
 'diagnostics': '/bkc-status; /tmp/bkc-diagnostics/status.txt; /var/log/syslog',
 'hardware_boot_tested': False, 'usb_written': False}
(out/'build-receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
print(json.dumps(receipt, indent=2))
