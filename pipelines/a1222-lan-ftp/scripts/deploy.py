"""Run by BKC on lab-edge. No credentials are printed or included in images."""
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess

source = Path(__file__).resolve().parents[1]
state = Path("/var/lib/bkc/a1222-ftp")
state.mkdir(parents=True, exist_ok=True, mode=0o700)
data = Path("/srv/a1222-ftp")
for directory in (data/"downloads", data/"downloads/amigaos4", data/"downloads/amigaos4/muirc", data/"downloads/amigaos4/themes", data/"downloads/enlightenment", data/"uploads"):
    directory.mkdir(parents=True, exist_ok=True)
    directory.chmod(0o755)
os.chown(data/"uploads", 10001, 10001)
(data/"downloads/README.txt").write_text("Auzietek lab transfers for A1222 and workstation projects.\r\nAnonymous login: read-only downloads.\r\nThe a1222 account uploads into /uploads.\r\nAmigaOS4 packages belong in amigaos4; Enlightenment EDJs are Linux-only.\r\nNo Amiga binaries are published by this initial setup.\r\n")
auth = state/"auth.json"
if not auth.exists():
    password = secrets.token_urlsafe(18)
    salt = secrets.token_bytes(16)
    auth.write_text(json.dumps({"salt":salt.hex(), "hash":hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200000).hex()})+"\n")
    auth.chmod(0o400)
    os.chown(auth, 10001, 10001)
    credential = state/"a1222-login.txt"
    credential.write_text("Host: ftp.lab.auzietek.com\nPort: 21\nProtocol: FTP (lab/LAN only)\nMode: Passive\nUsername: a1222\nPassword: "+password+"\nUploads: /uploads\nDownloads: /downloads\nAnonymous read-only access is also available.\n")
    credential.chmod(0o600)
name = "a1222-lan-ftp"
inspect = subprocess.run(["docker","container","inspect",name], capture_output=True, text=True)
if inspect.returncode == 0:
    raise SystemExit("Existing service retained; review source differences before replacing it.")
image = "a1222-lan-ftp:" + hashlib.sha256((source/"service/server.py").read_bytes()+(source/"service/Dockerfile").read_bytes()).hexdigest()[:16]
subprocess.run(["docker","build","--memory=512m","--cpu-quota=50000","-t",image,str(source/"service")], check=True, timeout=480)
command = ["docker","run","-d","--name",name,"--restart","unless-stopped","--cpus=0.25","--memory=128m","--pids-limit=64","--read-only","--tmpfs","/tmp:rw,noexec,nosuid,size=8m","--cap-drop=ALL","--security-opt=no-new-privileges","--log-opt","max-size=5m","--log-opt","max-file=2","-p","192.168.1.15:21:2121","-p","192.168.1.15:30000-30009:30000-30009","-v",str(data/"downloads")+":/data/downloads:ro,Z","-v",str(data/"uploads")+":/data/uploads:rw,Z","-v",str(auth)+":/run/ftp/auth.json:ro,Z",image]
subprocess.run(command,check=True,timeout=60)
proof={"container":name,"image":image,"data":str(data),"ftp":"192.168.1.15:21","passive_ports":"30000-30009","cpu":0.25,"memory_mib":128,"access":"lab/LAN only"}
(state/"deployment.json").write_text(json.dumps(proof,indent=2)+"\n")
print(json.dumps(proof,indent=2))
