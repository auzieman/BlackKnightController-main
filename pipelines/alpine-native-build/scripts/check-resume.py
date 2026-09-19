#!/usr/bin/env python3
"""Allow compiler reuse for a maintainer-comment correction before packaging."""
import re
import sys
from pathlib import Path

previous, current = map(Path, sys.argv[1:])
image = (previous/'compiler.id').read_text().strip()
assert re.fullmatch('sha256:[a-f0-9]{64}', image)
work = previous.parents[1]/'work'/image.split(':')[1]
def inputs(root):
    return {p.relative_to(root): p.read_bytes() for directory in ('build', 'aports')
            for p in (root/directory).rglob('*') if p.is_file()}
old, new = inputs(previous/'source'), inputs(current/'source')
assert old.keys() == new.keys(), 'Resume requires unchanged build input file set'
for path in old:
    if old[path] == new[path]:
        continue
    assert path.name == 'APKBUILD', 'Compiler/build input changed: '+str(path)
    strip = lambda b: re.sub(rb'^# Maintainer:.*$', b'', b, flags=re.M)
    assert strip(old[path]) == strip(new[path]), 'Recipe change requires a normal build: '+str(path)
    assert not (work/path.parent/'.build-complete').exists(), 'Changed package already completed; rebuild explicitly'
    print('Resume accepts maintainer metadata correction: '+str(path))
(current/'compiler.id').write_text(image+'\n')
print('Verified unchanged compiler inputs and completed recipe inputs; retaining existing output.')
