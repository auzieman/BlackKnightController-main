"""Back up selected pages/posts/assets and publish the two Tabor Linux articles + AUZiX card."""
from pathlib import Path
import hashlib, json, re, shutil, sys, tarfile, time, urllib.request

run, stage = sys.argv[1:3]
assert re.fullmatch('[a-f0-9-]+', run)

content = Path('/svc/micro-blog/content')
backup = Path('/srv/archive/backups/tabor-content-' + run)
backup.mkdir(mode=0o700, parents=True, exist_ok=False)

prepared = []
with tarfile.open(Path(stage) / 'payload.tgz') as archive:
    for member in archive.getmembers():
        if member.name.startswith('content/') and member.isfile():
            relative = Path(member.name).relative_to('content')
            assert '..' not in relative.parts
            assert relative.parts[0] in ('assets', 'posts')
            prepared.append((content / relative, archive.extractfile(member).read()))

card = (
    '<section class="card" id="tabor-linux-a1222">'
    '<h2>Tabor Linux (AmigaOne A1222+ PowerPC SPE)</h2>'
    '<p>Custom Debian Trixie <code>powerpcspe</code> desktop with Enlightenment/EFL, '
    'LibreOffice 25.2, GIMP 3.0.4, Ephoto, Enaptic on APT, accelerated Midori, Rage, and 4,884 consolidated packages.</p>'
    '<p><a href="https://beta.auzietek.com/post/tabor-linux-a1222-desktop-milestone?lane=auzietek">Read the AuzieTek milestone post</a> '
    '· <a href="https://retro-users.auzietek.com/post/a1222-tabor-linux-desktop-flythrough">Retro-Users A1222+ fly-through</a>.</p>'
    '</section>\n'
)
auzix_index = Path('/srv/auzix/site/index.html')
before = auzix_index.read_text()
assert before.count('</main>') == 1
after = (
    re.sub(r'<section class="card" id="tabor-linux-a1222">.*?</section>\n?', card, before, flags=re.S)
    if 'id="tabor-linux-a1222"' in before
    else before.replace('</main>', card + '</main>', 1)
)
prepared.append((auzix_index, after.encode()))

manifest = {}
for path, data in prepared:
    exists = path.is_file()
    manifest[str(path)] = {
        'before': hashlib.sha256(path.read_bytes()).hexdigest() if exists else None,
        'after': hashlib.sha256(data).hexdigest(),
    }
    if exists:
        saved = backup / str(path).lstrip('/')
        saved.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, saved)
(backup / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
print('BACKUP:', backup, flush=True)

for path, data in prepared:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.tabor-tmp')
    temp.write_bytes(data)
    temp.chmod(path.stat().st_mode & 0o777 if path.exists() else 0o644)
    temp.replace(path)

admin = next(
    line.split('=', 1)[1].strip().strip('"\'')
    for line in Path('/svc/micro-blog/.env').read_text().splitlines()
    if line.startswith('ADMIN_EMAIL=')
)
titles = (
    'Tabor Linux on the AmigaOne A1222+ — Desktop Milestone & Signed APT Consolidation',
    'AmigaOne A1222+ Desktop Fly-Through — GIMP, LibreOffice, Games & Web on Tabor Linux',
)
for title in titles:
    payload = {
        'root_path': '/content',
        'content_subdir': 'posts/public-lanes',
        'sync_mode': 'update',
        'status': 'published',
        'admin_email': admin,
        'keyword_filter': title,
    }
    req = urllib.request.Request(
        'http://127.0.0.1:18080/admin/bootstrap/filesystem-sync',
        data=json.dumps(payload).encode(),
        headers={'Content-Type': 'application/json'},
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        result = json.load(response)
        print('ARTICLE SYNC:', json.dumps(result), flush=True)

checks = [
    ('https://auzix.auzietek.com/', 'id="tabor-linux-a1222"'),
    ('https://beta.auzietek.com/post/tabor-linux-a1222-desktop-milestone?lane=auzietek', 'tabor-efl-desktop-enaptic-ejamz.jpg'),
    ('https://retro-users.auzietek.com/post/a1222-tabor-linux-desktop-flythrough', 'tabor-gimp-libreoffice-impress.jpg'),
]
for url, proof in checks:
    for _ in range(20):
        with urllib.request.urlopen(url, timeout=20) as response:
            body = response.read().decode()
            if proof in body and response.status == 200:
                print('VERIFIED HTTP 200:', url, flush=True)
                break
        time.sleep(2)
    else:
        raise RuntimeError('Public proof missing: ' + url)

print('COMPLETE: Tabor Linux articles (auzietek + retro-users), 4 screenshots, and AUZiX card published.', flush=True)
