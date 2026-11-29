#!/usr/bin/python3
"""Source build closure for workstation targets against the published archive.

Runs on the build server inside a scratch directory and prints one JSON document.
It does not touch the work tree or archive.

Inputs (in the current directory):
  published/*Packages   the target's apt indexes (signed snapshot plus overlays)
  targets.json          {"binaries": [...], "sources": [...]}

Debian metadata comes from the Forge's frozen snapshot. Each round, dose-builddebcheck
cross-checks the pending sources (native amd64, host powerpcspe, profiles
cross,nocheck, Build-Depends-Indep included). Every unsatisfied target-side
dependency is mapped to its Debian source, which joins the closure; that source's
Debian binaries are then assumed built (relabelled powerpcspe) so the next round
reveals the following layer. Round numbers therefore read as a reverse build order; the loop ends when a
round adds no new source.
"""
import collections, json, lzma, re, subprocess, sys, urllib.request
from pathlib import Path
from debian import deb822
import yaml

SNAPSHOT = 'https://snapshot.debian.org/archive/debian/20261102T220000Z/dists/trixie/main'
here = Path.cwd()
targets = json.loads((here / 'targets.json').read_text())
# The board profile chooses the host architecture; the Forge serves several PPC boards.
HOST, NATIVE = targets.get('host_architecture', 'powerpcspe'), 'amd64'
MAX_ROUNDS = 120
# Architecture: all outputs can come from Debian unchanged; this measures what that saves.
DROP_INDEP = bool(targets.get('drop_build_depends_indep'))


def fetch(url, name):
    path = here / name
    if not path.exists():
        with urllib.request.urlopen(url, timeout=300) as r:
            path.write_bytes(lzma.decompress(r.read()))
    return path


sources_file = fetch(SNAPSHOT + '/source/Sources.xz', 'Sources')
native_file = fetch(SNAPSHOT + '/binary-amd64/Packages.xz', 'Packages-amd64')

# Debian has no crossbuild-essential-powerpcspe; the Forge's GCC14 SPE SDK fills that
# role, so stand it in for dose's implicit cross requirement.
SDK_STUB = ('Package: crossbuild-essential-' + HOST + '\nVersion: 12.12+tabor-sdk\n'
            'Architecture: amd64\nMulti-Arch: foreign\n\n')

sources = {}
for s in deb822.Sources.iter_paragraphs(sources_file.open()):
    sources.setdefault(s['Package'], s)

binary_source, stanzas, provides = {}, {}, collections.defaultdict(set)
for p in deb822.Packages.iter_paragraphs(native_file.open()):
    name = p['Package']
    stanzas[name] = p
    binary_source[name] = p.get('Source', name).split()[0]
    for rel in p.relations['provides']:
        provides[rel[0]['name']].add(name)

published = set()
host_lines = []
for f in sorted((here / 'published').glob('*Packages')):
    text = f.read_text()
    host_lines.append(text.rstrip('\n') + '\n\n')
    published.update(re.findall(r'^Package: (\S+)', text, re.M))
published_version = {}
for f in sorted((here / 'published').glob('*Packages')):
    for p in deb822.Packages.iter_paragraphs(f.open()):
        published_version[p['Package']] = p['Version']

# Debian's Architecture: all binaries are usable as-is on the target (the Forge caches
# them from the frozen snapshot), so they join the host list unchanged.
arch_all = {n for n, p in stanzas.items() if p['Architecture'] == 'all'}
host_lines.extend(stanzas[n].dump() + '\n' for n in sorted(arch_all) if n not in published)

# Multi-Arch: same packages must match across architectures. The Forge's native root
# carries the board's rebuilt versions, so align those native stanzas to them.
aligned = []
with (here / 'native-amd64').open('w') as out:
    for name, p in stanzas.items():
        if p.get('Multi-Arch') == 'same' and name in published_version \
                and p['Version'] != published_version[name]:
            p = deb822.Packages(p.dump())
            p['Version'] = published_version[name]
            aligned.append(name)
        out.write(p.dump() + '\n')
    out.write(SDK_STUB)
native_list = here / 'native-amd64'

wanted = {binary_source.get(b, b) for b in targets.get('binaries', []) if b not in published}
wanted |= set(targets.get('sources', []))
unknown_targets = sorted(s for s in wanted if s not in sources)
pending = sorted(s for s in wanted if s in sources)

closure = {}          # source -> {"round": n, "needed_by": [...], "via": [...]}
for s in pending:
    closure[s] = {'round': 0, 'needed_by': ['target'], 'via': []}
assumed = set()       # sources whose Debian binaries are treated as built
unresolved, conflicts, broken_targets = {}, {}, set()


def assume_built(src):
    out = []
    for name, p in stanzas.items():
        if binary_source[name] == src and p['Architecture'] != 'all' and name not in published:
            q = deb822.Packages(p.dump())
            q['Architecture'] = HOST
            out.append(q.dump())
    assumed.add(src)
    return out


def resolve(dep):
    """Return the Debian source that would satisfy a target-side dependency name."""
    name = dep.split(':')[0]
    if name in published or name in arch_all:
        return None
    if name in stanzas:
        return binary_source[name]
    providers = sorted(provides.get(name, ()))
    return binary_source[providers[0]] if providers else False


for rnd in range(1, MAX_ROUNDS + 1):
    if not pending:
        break
    (here / 'Sources-round').write_text(''.join(sources[s].dump() + '\n' for s in pending))
    (here / f'host-{HOST}').write_text(''.join(host_lines))
    run = subprocess.run(['dose-builddebcheck', '--deb-native-arch=' + NATIVE, '--deb-host-arch=' + HOST,
                          '--deb-profiles=cross,nocheck', '-f', '-e', '-o', 'report.yaml',
                          *(['--deb-drop-b-d-indep'] if DROP_INDEP else []),
                          str(native_list), str(here / f'host-{HOST}'), str(here / 'Sources-round')],
                         capture_output=True, text=True)
    if run.returncode not in (0, 1):
        sys.exit('dose-builddebcheck failed: ' + run.stderr[-2000:])
    report = yaml.load((here / 'report.yaml').read_text(), Loader=yaml.CSafeLoader) or {}
    discovered = collections.defaultdict(set)
    for entry in report.get('report') or []:
        src = str(entry.get('package', '')).removeprefix('src:')
        for reason in entry.get('reasons') or []:
            if 'missing' in reason:
                text = str(reason['missing']['pkg'].get('unsat-dependency', ''))
                alts = [a.strip().split()[0] for a in text.split('|') if a.strip()]
                picks = [resolve(a) for a in alts]
                if None in picks:
                    continue
                choice = next((p for p in picks if p), False)
                if choice is False:
                    unresolved.setdefault(text, set()).add(src)
                elif choice == src:
                    conflicts.setdefault(src, set()).add('self-dependency ' + text)
                else:
                    discovered[choice].add((src, text))
            elif 'conflict' in reason:
                c = reason['conflict']
                conflicts.setdefault(src, set()).add(
                    '{} vs {}'.format(c.get('pkg1', {}).get('package'), c.get('pkg2', {}).get('package')))
    new = []
    for choice, needers in discovered.items():
        if choice not in sources:
            for src, text in needers:
                unresolved.setdefault(text, set()).add(src)
            continue
        info = closure.setdefault(choice, {'round': rnd, 'needed_by': [], 'via': []})
        for src, text in sorted(needers):
            if src not in info['needed_by']:
                info['needed_by'].append(src)
                info['via'].append(text)
        if choice not in assumed:
            new.append(choice)
    for src in pending:
        if src not in assumed:
            host_lines.extend(s + '\n' for s in assume_built(src))
    for src in new:
        host_lines.extend(s + '\n' for s in assume_built(src))
    # Recheck the whole closure: newly assumed binaries can expose further gaps.
    pending = sorted(closure) if new else []

complete = not pending
layers = collections.defaultdict(list)
for src, info in closure.items():
    layers[info['round']].append(src)

json.dump({
    'snapshot': SNAPSHOT,
    'assumptions': ['crossbuild-essential-' + HOST + ' stubbed as the Forge GCC14 SPE SDK',
                    'profiles cross,nocheck; Build-Depends-Indep ' + ('dropped' if DROP_INDEP else 'included'),
                    'sources in the closure are assumed buildable with Debian binary splits',
                    'Debian Architecture: all binaries used unchanged',
                    'native Multi-Arch: same versions aligned to the published board versions'],
    'published_binaries': len(published),
    'targets': targets,
    'targets_already_published': sorted(b for b in targets.get('binaries', []) if b in published),
    'unknown_target_sources': unknown_targets,
    'closure_complete': complete,
    'multi_arch_same_aligned': sorted(aligned),
    'sources_to_build': len(closure),
    'layers_reverse_build_order': {str(k): sorted(v) for k, v in sorted(layers.items())},
    'closure': dict(sorted(closure.items())),
    'unresolved_dependencies': {k: sorted(v) for k, v in sorted(unresolved.items())},
    'conflicts': {k: sorted(v) for k, v in sorted(conflicts.items())},
}, sys.stdout, indent=1)
