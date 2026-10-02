"""Stage only reviewed resale assets on ns1. Does not start a wipe or reboot."""
from pathlib import Path
import hashlib,json,shutil,subprocess,urllib.request
source=Path(__file__).resolve().parent;root=Path('/srv/pxe/r630-trixie-7040')
for name in ['disk-guard.sh','install.ipxe']:shutil.copy2(source/name,root/name)
s=(source/'preseed.cfg.in').read_text().replace('@@GUARD_HASH@@',hashlib.sha256((root/'disk-guard.sh').read_bytes()).hexdigest())
assert 'labtest' not in s and 'authorized_keys' not in s and 'password-crypted' not in s
(root/'preseed.cfg').write_text(s)
(root/'labtest.pub').unlink(missing_ok=True)
for p in root.iterdir():p.chmod(0o644)
subprocess.run(['chcon','-R','-t','httpd_sys_content_t',str(root)],check=True)
subprocess.run(['sh','-n',str(root/'disk-guard.sh')],check=True)
for name in ['install.ipxe','preseed.cfg','disk-guard.sh']:
 data=urllib.request.urlopen('http://192.168.1.10/pxe/r630-trixie-7040/'+name,timeout=10).read()
 assert data==(root/name).read_bytes()
r=Path('/root/r630-trixie-7040-preparation/receipt.json');d=json.loads(r.read_text());d.update(pxe='Ready: explicit FULL HDD WIPE menu selection required; default exits',account='owner; password chosen interactively, no injected lab keys or secrets',wipe_scope='Complete visible-HDD logical-sector zero overwrite plus 17 distributed 1 MiB verification samples; not firmware sanitize of inaccessible sectors',machine_rebooted=False);r.write_text(json.dumps(d,indent=2)+'\n')
print('Resale wipe/install profile verified over HTTP; no lab credentials; no machine reboot requested.')
