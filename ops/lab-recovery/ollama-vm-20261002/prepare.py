"""Run on OKD with GPU_SCRIPT supplied. Render/server-validate; do not apply MachineConfig."""
import base64,json,subprocess
from pathlib import Path
K='/etc/kubernetes/static-pod-resources/kube-apiserver-certs/secrets/node-kubeconfigs/localhost-recovery.kubeconfig'
out=Path('/var/lib/bkc/ollama-vm-20261002');out.mkdir(parents=True,exist_ok=True)
def data(s):return 'data:text/plain;charset=utf-8;base64,'+base64.b64encode(s.encode()).decode()
activate='''#!/bin/bash
set -euo pipefail
for pair in '0x5000c500984a7a07 S402E28Y' '0x5000c5008f85bcab S400XVSB'; do
 read -r wwn serial <<< "$pair"
 disk=/dev/disk/by-id/wwn-$wwn
 test "$(lsblk -dn -o SERIAL "$disk" | xargs)" = "$serial"
done
exec /usr/sbin/vgchange -ay --devices /dev/disk/by-id/wwn-0x5000c500984a7a07,/dev/disk/by-id/wwn-0x5000c5008f85bcab vg_llm
'''
unit='''[Unit]
Description=Activate preserved Ollama model mirror
After=systemd-udev-settle.service
Wants=systemd-udev-settle.service
Before=kubelet.service
[Service]
Type=oneshot
ExecStart=/usr/local/sbin/bkc-activate-llm
RemainAfterExit=yes
[Install]
WantedBy=multi-user.target
'''
mc={'apiVersion':'machineconfiguration.openshift.io/v1','kind':'MachineConfig','metadata':{'name':'99-master-ollama-vfio','labels':{'machineconfiguration.openshift.io/role':'master'}},'spec':{'kernelArguments':['intel_iommu=on','iommu=pt','rd.driver.pre=vfio-pci','vfio-pci.ids=10de:2486,10de:228b'],'config':{'ignition':{'version':'3.2.0'},'storage':{'files':[{'path':'/etc/modules-load.d/ollama-vfio.conf','mode':420,'contents':{'source':data('vfio_pci\nvfio_iommu_type1\n')}},{'path':'/etc/modprobe.d/ollama-vfio.conf','mode':420,'contents':{'source':data('options vfio-pci ids=10de:2486,10de:228b\nsoftdep snd_hda_intel pre: vfio-pci\n')}},{'path':'/usr/local/sbin/bkc-activate-llm','mode':493,'contents':{'source':data(activate)}}]},'systemd':{'units':[{'name':'bkc-llm-activate.service','enabled':True,'contents':unit}]}}}}
mc['spec']['config']['storage']['files'].append({'path':'/usr/local/sbin/bkc-bind-ollama-gpu','mode':493,'contents':{'source':data(GPU_SCRIPT)}})
mc['spec']['config']['systemd']['units'].append({'name':'bkc-ollama-vfio.service','enabled':True,'contents':'[Unit]\nDescription=Bind isolated Ollama GPU to VFIO\nAfter=systemd-udev-settle.service\nWants=systemd-udev-settle.service\nBefore=kubelet.service\n[Service]\nType=oneshot\nExecStart=/usr/local/sbin/bkc-bind-ollama-gpu\nRemainAfterExit=yes\n[Install]\nWantedBy=multi-user.target\n'})
(out/'machineconfig.json').write_text(json.dumps(mc,indent=2)+'\n')
subprocess.run(['oc','--kubeconfig='+K,'apply','--dry-run=server','-f',str(out/'machineconfig.json')],check=True)
print('Validated MachineConfig staged only. Applying it will reboot the single OKD node.')
