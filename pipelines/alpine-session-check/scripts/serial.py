#!/usr/bin/env python3
"""Execute the staged, logged repair through VM145's local serial console."""
import base64
from pathlib import Path
import select
import socket
import sys
import time

script=Path(sys.argv[1]).read_bytes()
s=socket.socket(socket.AF_UNIX)
s.connect('/var/run/qemu-server/145.serial0')
s.setblocking(False)
def read(seconds):
    end=time.monotonic()+seconds
    result=''
    while time.monotonic()<end:
        if select.select([s],[],[],0.2)[0]:
            block=s.recv(65536).decode(errors='replace')
            if not block: raise RuntimeError('Serial console closed')
            result+=block
            print(block,end='',flush=True)
    return result
s.sendall(b'\n')
prompt=read(2)
if 'login:' in prompt:
    s.sendall(b'root\n')
    prompt=read(2)
assert 'alpine-live:' in prompt and '#' in prompt, 'Expected root console prompt'
payload=base64.b64encode(script).decode()
command="printf %s '"+payload+"' | base64 -d > /tmp/alpine-session-check.sh; sh /tmp/alpine-session-check.sh; result=$?; printf '\\nBKC_SESSION_RESULT=%s\\n' \"$result\"\n"
s.sendall(command.encode())
output=''
deadline=time.monotonic()+180
while time.monotonic()<deadline:
    output+=read(1)
    if '\nBKC_SESSION_RESULT=0\r' in output or '\nBKC_SESSION_RESULT=0\n' in output:
        s.close()
        sys.exit(0)
    if '\nBKC_SESSION_RESULT=' in output:
        raise SystemExit('Guest repair failed; see native output')
raise SystemExit('Guest repair timed out; inspect retained output before retry')
