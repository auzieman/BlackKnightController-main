"""Read-only model mirror check on the R730; never mounts the VM-owned volume."""
import json,subprocess
pairs=[('0x5000c500984a7a07','S402E28Y'),('0x5000c5008f85bcab','S400XVSB')]
for wwn,serial in pairs:
 disk='/dev/disk/by-id/wwn-'+wwn
 actual=subprocess.check_output(['lsblk','-dn','-o','SERIAL',disk],text=True).strip()
 assert actual==serial,(disk,actual)
r=subprocess.check_output(['lvs','--reportformat','json','-o','lv_name,lv_attr,copy_percent,raid_sync_action','vg_llm'],text=True)
print(r)
status=subprocess.check_output(['dmsetup','status','vg_llm-data'],text=True)
print(status)
assert ' raid raid1 2 AA ' in status,'Model mirror is not healthy on both members'
