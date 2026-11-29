"""Read-only factory inventory. Run on the declared build host through BKC."""
import collections,json,pathlib,socket
root=pathlib.Path('/srv/data1/tabor-build/linux-live-001')
if socket.gethostname()!='r730-trixie' or not (root/'work').is_dir():
 raise SystemExit('Wrong build host or factory root; no action taken')
packages=['libglib2.0-dev','libjxl-dev','libepoxy-dev','libgl-dev','libgl1','libglx0','libglx-mesa0']
found={name:[] for name in packages};counts=collections.Counter();successful=0
for r in (root/'work').glob('*/receipt.json'):
 try:a=json.loads(r.read_text())
 except (ValueError,OSError):continue
 status=a.get('status','unknown');counts[status]+=1
 successful+=status=='debian-packages-built-not-target-installed'
for base in [root/'work',pathlib.Path('/srv/data3/tabor-archive/work')]:
 for name in packages:
  for f in base.glob('*/'+name+'_*.deb'):found[name].append(str(f))
archive=root/'archive'
links={str(x):str(x.resolve()) for x in archive.iterdir() if x.is_symlink()}
report={'host':socket.gethostname(),'factory':str(root),'receipt_status_counts':dict(counts),
 'successful_receipts':successful,'active_archive_links':links,'retained_candidates':found,
 'rules':['Payload presence is not admission or package completeness.',
 'Do not rebuild an existing successful complete source set.',
 'Compare exact active and frozen index versions before producer dispatch.'],
 'build_dispatch':'blocked-until-active-repository-and-whole-source-closure-are-pinned',
 'mutation':False}
print(json.dumps(report,indent=2))
