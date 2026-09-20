#!/usr/bin/python3
"""Capture VM145's current display through its local QMP socket."""
import json
from pathlib import Path
import socket
import sys

destination = Path(sys.argv[1]).resolve()
assert str(destination).startswith('/var/lib/bkc/alpine-live-update/')
with socket.socket(socket.AF_UNIX) as connection:
    connection.settimeout(15)
    connection.connect('/var/run/qemu-server/145.qmp')
    stream = connection.makefile('rwb')
    assert 'QMP' in json.loads(stream.readline())
    for number, command in enumerate([
        {'execute': 'qmp_capabilities'},
        {'execute': 'screendump', 'arguments': {'filename': str(destination)}},
    ]):
        command['id'] = number
        stream.write(json.dumps(command).encode() + b'\n')
        stream.flush()
        while True:
            response = json.loads(stream.readline())
            if response.get('id') == number:
                if 'error' in response:
                    raise RuntimeError(response['error'])
                break
print('DESKTOP SNAPSHOT: ' + str(destination))
