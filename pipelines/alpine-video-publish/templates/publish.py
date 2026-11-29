"""Back up and insert the approved link without replacing existing page content."""
from pathlib import Path
import hashlib
import json
import re
import shutil
import sys
import time
import urllib.request

run_id = sys.argv[1]
assert re.fullmatch('[a-f0-9-]+', run_id)
video = 'https://youtu.be/JF7gO9Wty5I'
description = ('A conversation about Imitated Intelligence, FHS and the unpaved road '
               'of custom Linux layouts, followed by a tour of our Alpine-based Enlightenment workstation.')
html = ('<section class="card"><h2>Watch the AlpinE’ifyd walkthrough</h2><p>'
        + description + '</p><p><a href="' + video + '">Watch the video on YouTube</a></p></section>\n')
markdown = ('## Video companion: AlpinE’ifyd\n\n'
            '[Watch the discussion and desktop walkthrough](' + video + ').\n'
            'The video opens with Imitated Intelligence and the unpaved road of FHS,\n'
            'then tours our Alpine-based Enlightenment workstation.\n\n')
content = Path('/svc/micro-blog/content/posts/public-lanes')
changes = [
    (Path('/srv/auzix/site/index.html'), '    <section class="card">\n      <!-- EIFYD_SCREENSHOTS -->', html),
    (Path('/srv/auzix/site/alpine/index.html'), '<section><h2>From the workstation', html),
    (content / 'auzietek-imitated-intelligence-smart-macro.md', '## Imitated Intelligence, not a new species', markdown),
    (content / 'linux-users-llm-off-mainstream-layouts.md', '## Success analogue: AlpinE on a mainstream spine', markdown),
]
# The published homepage has its screenshot placeholder expanded already.
path, marker, addition = changes[0]
if marker not in path.read_text():
    changes[0] = (path, '    <section class="card showcase">', addition)
prepared = []
for path, marker, addition in changes:
    before = path.read_text()
    assert video in before or before.count(marker) == 1, str(path) + ': insertion marker mismatch'
    prepared.append((path, before, before if video in before else before.replace(marker, addition + marker, 1)))
backup = Path('/srv/archive/backups/alpine-video-' + run_id)
backup.mkdir(mode=0o700, parents=True, exist_ok=False)
manifest = {}
for path, before, after in prepared:
    saved = backup / str(path).lstrip('/')
    saved.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, saved)
    manifest[str(path)] = {'before': hashlib.sha256(path.read_bytes()).hexdigest(),
                           'after': hashlib.sha256(after.encode()).hexdigest()}
(backup / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
print('BACKUP: ' + str(backup), flush=True)
for path, before, after in prepared:
    if before != after:
        temporary = path.with_name(path.name + '.video-tmp')
        temporary.write_text(after)
        shutil.copymode(path, temporary)
        temporary.replace(path)
# Update only the two matching filesystem articles; read deployment identity privately.
admin = next(line.split('=', 1)[1].strip().strip('\"\'')
             for line in Path('/svc/micro-blog/.env').read_text().splitlines()
             if line.startswith('ADMIN_EMAIL='))
for keyword in ('Imitated Intelligence — LLMs as a giant smart macro', 'When the map is not FHS — LLMs, common patterns, and the bush problem'):
    payload = {'root_path': '/content', 'content_subdir': 'posts/public-lanes',
               'sync_mode': 'update', 'status': 'published', 'admin_email': admin,
               'keyword_filter': keyword}
    request = urllib.request.Request('http://127.0.0.1:18080/admin/bootstrap/filesystem-sync',
                                    data=json.dumps(payload).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
        print('ARTICLE SYNC: ' + json.dumps(result), flush=True)
urls = ['https://auzix.auzietek.com/', 'https://auzix.auzietek.com/alpine/',
        'https://beta.auzietek.com/post/imitated-intelligence-llms-as-smart-macros?lane=auzietek',
        'https://linux-users.auzietek.com/post/when-the-map-is-not-fhs-llms-custom-layouts']
for url in urls:
    for attempt in range(30):
        with urllib.request.urlopen(url, timeout=20) as response:
            body = response.read().decode()
            if video in body:
                print('VERIFIED HTTP ' + str(response.status) + ': ' + url, flush=True)
                break
        time.sleep(2)
    else:
        raise RuntimeError('Video link did not appear: ' + url)
print('COMPLETE: four public video links; no runtime rebuild or release artifact changes.', flush=True)
