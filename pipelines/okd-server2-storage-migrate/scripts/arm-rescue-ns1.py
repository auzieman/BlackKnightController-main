#!/usr/bin/env python3
from pathlib import Path
import os,subprocess
run=os.environ['BKC_RUN_ID']
p=Path('/etc/dhcp/dhcpd.d/bkc-server2-okd.conf')
bak=p.with_name(p.name+'.before-rescue-'+run)
text=p.read_text()
assert '20:04:0f:e9:70:40' in text and '10.20.0.241' in text
if not bak.exists(): bak.write_text(text)
new='''# BKC server2 rescue; retain management reservation.
host server2-okd {
 hardware ethernet 20:04:0f:e9:70:40;
 fixed-address 10.20.0.241;
 option domain-name-servers 10.20.0.10;
 option host-name "openshift01";
 next-server 10.20.0.10;
 if exists user-class and option user-class = "iPXE" {
  filename "http://10.20.0.10/pxe/rescue-systemrescue-13.02/server2-rescue.ipxe";
 } elsif option arch = 00:07 or option arch = 00:09 {
  filename "ipxe-snponly-x86_64.efi";
 } else {
  filename "undionly.kpxe";
 }
}
'''
p.write_text(new)
try:
 subprocess.run(['dhcpd','-t','-cf','/etc/dhcp/dhcpd.conf'],check=True)
 subprocess.run(['systemctl','restart','dhcpd'],check=True)
except Exception:
 p.write_text(text); subprocess.run(['systemctl','restart','dhcpd']); raise
print('rescue PXE armed for server2 management MAC only; backup='+str(bak))
