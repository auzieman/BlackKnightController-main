"""Run in the AI VM as root. Installs the pinned official Linux binary."""
import hashlib,io,tarfile,urllib.request
from pathlib import Path
url='https://github.com/AlexsJones/llmfit/releases/download/v1.1.16/llmfit-v1.1.16-x86_64-unknown-linux-gnu.tar.gz'
data=urllib.request.urlopen(url,timeout=60).read()
assert hashlib.sha256(data).hexdigest()=='27fad93d5e579156e4d87609e1bdef51675342cef3da111ef0f58e1ec10be7f1'
with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as tar:
 members=[m for m in tar.getmembers() if m.isfile() and Path(m.name).name=='llmfit']
 assert len(members)==1
 p=Path('/usr/local/bin/llmfit')
 p.write_bytes(tar.extractfile(members[0]).read());p.chmod(0o755)
print('Installed llmfit v1.1.16. Run llmfit for the TUI, or llmfit recommend --no-dashboard for JSON estimates.')
