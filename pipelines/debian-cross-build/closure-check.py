#!/usr/bin/python3
"""Whole-closure cross build-dep check: every blocker class at once, before building.

sbuild and apt report one failure per source, and a source whose producer is not built yet never shows
what lies behind that producer. Here every source the lane will build is given stand-in powerpcspe
binaries (its trixie amd64 stanzas, the versions build-one produces), so dose-builddebcheck
(--deb-emulate-sbuild, the factory's profiles) evaluates the full tree in one pass:

  missing     binaries no repo and no planned source provides -> the producer is added, repeat to fixpoint
  conflict    what really blocks: Multi-Arch: same version skew (amd64 twin vs our +spe/binNMU),
              python3 cross conflicts, etc.
  cycles      planned sources that need each other's binaries (from dose installation sets)
  layers      build order of the closure

Build-Depends are the ones the build will see: adapted control (probe's adapted/<src>/tree),
pinned older sources (run sources/*.dsc), per-source bootstrap profiles, and the build-world
nocheck test-dep rule. Read-only.

  closure-check.py --run-dir RUN --native Packages-amd64 --sources Sources --values values.json [--add-target midori]
"""
import argparse, collections, json, re, subprocess, sys, tempfile
from pathlib import Path
from debian import deb822
import apt_pkg, yaml

apt_pkg.init()
ap = argparse.ArgumentParser()
ap.add_argument('--run-dir', required=True)
ap.add_argument('--native', required=True)
ap.add_argument('--sources', required=True)
ap.add_argument('--values', required=True, help='dictionary values (json); a run snapshot or the dictionary file')
ap.add_argument('--add-target', action='append', default=[])
ap.add_argument('--raw', action='store_true', help='ignore adaptations, profiles and build-world rules (baseline)')
ap.add_argument('--out', default='closure-report.json')
a = ap.parse_args()
run = Path(a.run_dir)
values = json.load(open(a.values))
values = values.get('values', values)
host_arch, build_arch = values['debian']['host_arch'], values['debian']['build_arch']
profiles = set(values['debian']['profiles'].split(','))
src_profiles = {} if a.raw else values['proof'].get('source_profiles', {})
testdeps = [] if a.raw else values['build_world'].get('nocheck_test_deps', [])
older = values['proof'].get('older_sources', {})

def stanzas(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        yield from deb822.Deb822.iter_paragraphs(f, use_apt_pkg=False)

# --- binary universe -------------------------------------------------------------------------------
host_have = set()                                    # names with a powerpcspe (or all) stanza sbuild can see
for p in stanzas(run / 'extra' / 'Packages'):
    if p.get('Architecture') in (host_arch, 'all'):
        host_have.add(p['Package'])
native_by_src = collections.defaultdict(list)        # trixie amd64 arch-specific stanzas per source
src_of = {}                                          # binary or virtual name -> source
meta = {}                                            # binary -> (Architecture, Multi-Arch)
for p in stanzas(a.native):
    s = (p.get('Source') or p['Package']).split()[0]
    src_of.setdefault(p['Package'], s)
    meta.setdefault(p['Package'], (p.get('Architecture', ''), p.get('Multi-Arch', '')))
    if p.get('Architecture') == build_arch:
        native_by_src[s].append(p)
    for v in re.split(r'\s*,\s*', p.get('Provides', '')):
        if v:
            src_of.setdefault(v.split()[0], s)

# --- sources as the build sees them ---------------------------------------------------------------
trixie = {}
for s in stanzas(a.sources):
    trixie.setdefault(s['Package'], s)               # first stanza wins (the Sources index is one suite)

def control_fields(src):
    """Build-Depends* the build will use: adapted tree > pinned dsc > trixie Sources."""
    tree = run / 'adapted' / src / 'tree' / 'debian' / 'control'
    if not a.raw and tree.exists():
        para = next(deb822.Deb822.iter_paragraphs(open(tree, encoding='utf-8', errors='replace'), use_apt_pkg=False))
        base = dict(trixie.get(src, {}))
        dscs = sorted((run / 'sources').glob(f'{src}_*.dsc'))
        if dscs:
            base = dict(deb822.Dsc(open(dscs[0], encoding='utf-8', errors='replace')))
        for k in ('Build-Depends', 'Build-Depends-Arch', 'Build-Depends-Indep',
                  'Build-Conflicts', 'Build-Conflicts-Arch', 'Build-Conflicts-Indep'):
            base.pop(k, None)
            if k in para:
                base[k] = para[k]
        return base, 'adapted'
    if src in older:
        dscs = sorted((run / 'sources').glob(f'{src}_*.dsc'))
        url = older[src]['dsc']                      # the probe's mounts: /ref = reference_dir, /ports = ports index dir
        mounts = {'file:///ref/': values['reference_dir'] + '/',
                  'file:///ports/': values['proof']['ports_index'].rsplit('/', 1)[0] + '/'}
        for pre, host in mounts.items():
            if url.startswith(pre) and Path(host + url[len(pre):]).exists():
                dscs = dscs or [Path(host + url[len(pre):])]
        if dscs:
            return dict(deb822.Dsc(open(dscs[0], encoding='utf-8', errors='replace'))), 'pinned'
    if src in trixie:
        return dict(trixie[src]), 'trixie'
    return None, 'no-source'

def restrict_ok(rest, prof):
    """Debian build-profile formula: any <...> group whose terms all hold."""
    groups = re.findall(r'<([^>]*)>', rest)
    if not groups:
        return True
    return any(all((t[1:] not in prof) if t.startswith('!') else (t in prof) for t in g.split()) for g in groups)

annotate = collections.defaultdict(set)              # src -> build-deps to qualify :native (the probe's rule)
def rewrite(field, src):
    """Apply the build-world nocheck test-dep rule, :native annotations, per-source extra profiles."""
    extra = set(src_profiles.get(src, []))
    out = []
    for entry in field.split(','):
        e = entry.strip()
        if not e:
            continue
        name = re.split(r'[\s(\[<:]', e, maxsplit=1)[0]
        if name in testdeps and '<' not in e:
            e += ' <!nocheck>'
        if name in annotate[src] and not re.match(re.escape(name) + ':', e):
            e = name + ':native' + e[len(name):]
        if extra:                                    # dose takes one global profile set; resolve these here
            alts = [x.strip() for x in e.split('|')]
            keep = []
            for x in alts:
                m = re.search(r'(<.*>)\s*$', x)
                if m and not restrict_ok(m.group(1), profiles | extra):
                    continue
                keep.append(re.sub(r'\s*<.*>\s*$', '', x) if m else x)
            if not keep:
                continue
            e = ' | '.join(keep)
        out.append(e)
    return ', '.join(out)

plan = json.load(open(run / 'plan.json'))
for src, names in plan.get('native_annotations', {}).items():
    annotate[src] |= set(names)
heavy = set(values.get('heavy_sources', []))
provided = set(values['factory'].get('provided_binaries', []))
def is_tool(b):
    """A build-host tool: arch:all, or arch-specific with no Multi-Arch and not a library (probe's native_only_info)."""
    arch, ma = meta.get(b, ('', ''))
    if not arch or ma in ('foreign', 'allowed'):
        return False
    if b.startswith('python3-') and not b.endswith('-dev'):   # Python modules run on the build host (bamf/yelp-tools python3-lxml)
        return True
    return arch == 'all' or (not ma and not b.startswith('lib') and not b.endswith('-dev'))
def head(chains, name):
    """The direct build-dep at the top of a dose depchain (the line to annotate)."""
    for ch in chains or []:
        pk = [d.get('package') for d in ch.get('depchain', [])]
        if len(pk) > 1:
            return str(pk[1])
    return name
heavy_hit, predicted_native = {}, collections.defaultdict(set)
closure = set(plan.get('producers_to_build', [])) | set(plan.get('targets_to_build', [])) | set(a.add_target)
added = {}                                           # producer discovered by the closure -> who needed it
origin = {}

def write_inputs(tmp):
    srcs, standin = [], []
    for s in sorted(closure):
        f, how = control_fields(s)
        origin[s] = how
        if f is None:
            continue
        st = {k: f[k] for k in ('Package', 'Source', 'Version', 'Architecture', 'Build-Depends', 'Build-Depends-Arch',
                                'Build-Depends-Indep', 'Build-Conflicts', 'Build-Conflicts-Arch', 'Build-Conflicts-Indep')
              if k in f}
        st['Package'] = st.pop('Source', None) or st.get('Package') or s
        if 'Package' not in f and 'Source' in f:
            st['Package'] = f['Source']
        for k in [k for k in st if k.startswith('Build-')]:
            st[k] = rewrite(st[k], s)
        srcs.append(deb822.Deb822(st))
        for b in native_by_src.get(s, []):           # stand-ins: what this source will publish for powerpcspe
            if b['Package'] in host_have:
                continue
            c = deb822.Deb822(b)
            c['Architecture'] = host_arch
            c['Description'] = 'stand-in'
            standin.append(c)
    (tmp / 'Sources').write_text('\n'.join(x.dump() for x in srcs))
    (tmp / 'Standin').write_text('\n'.join(x.dump() for x in standin))
    return {x['Package'] for x in standin}

def dose(tmp):
    cmd = ['dose-builddebcheck', f'--deb-native-arch={build_arch}', f'--deb-host-arch={host_arch}',
           f'--deb-profiles={",".join(sorted(profiles))}', '--deb-emulate-sbuild', '-e', '-f', '-s',
           a.native, str(run / 'extra' / 'Packages'), str(tmp / 'Standin'), str(tmp / 'Sources')]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return yaml.safe_load(r.stdout) or {}

with tempfile.TemporaryDirectory() as td:
    tmp = Path(td)
    for rnd in range(12):
        standins = write_inputs(tmp)
        rep = dose(tmp)
        new, changed = {}, False
        for r in rep.get('report') or []:
            if r.get('status') != 'broken':
                continue
            src = str(r['package']).replace('src:', '')
            for reason in r.get('reasons', []):
                miss, conf = reason.get('missing'), reason.get('conflict')
                if miss:
                    dep = miss['pkg']['unsat-dependency']
                    name = dep.split('|')[0].strip().split()[0].split(':')[0]
                    if name in provided:
                        continue
                    if is_tool(name):                # tool/arch-all: the fix is :native on the line that pulls it
                        h = head(miss.get('depchains'), name)
                        if h not in annotate[src] and h != src:
                            annotate[src].add(h); predicted_native[src].add(h); changed = True
                        continue
                    ps = src_of.get(name)
                    if ps and ps in heavy:
                        heavy_hit.setdefault(ps, set()).add(src)
                    elif ps and ps not in closure and ps in trixie:
                        new.setdefault(ps, set()).add(src)
                if conf:                             # same package, same version, both arches: a tool pulled for the host
                    p1, p2 = conf['pkg1'], conf['pkg2']
                    if p1['package'] == p2['package'] and str(p1.get('version')) == str(p2.get('version')):
                        for side in ('depchain1', 'depchain2'):
                            h = head(conf.get(side), p1['package'])
                            if h != src and h not in annotate[src] and (is_tool(h) or h == p1['package']):
                                annotate[src].add(h); predicted_native[src].add(h); changed = True
                                break
        if not new and not changed:
            break
        if not new:
            break
        for s, who in new.items():
            added[s] = sorted(who)
        closure |= set(new)

report = {'closure': len(closure), 'rounds': rnd + 1, 'added_producers': added, 'origin': origin,
          'predicted_native': {k: sorted(v) for k, v in predicted_native.items()},
          'heavy_stops': {k: sorted(v) for k, v in heavy_hit.items()},
          'missing': {}, 'conflicts': {}, 'ok': [], 'edges': {}}
standin_src = {b['Package']: s for s in closure for b in native_by_src.get(s, []) if b['Package'] in standins}
for r in rep.get('report') or []:
    src = str(r['package']).replace('src:', '')
    if r.get('status') == 'ok':
        report['ok'].append(src)
        need = {standin_src[i['package']] for i in r.get('installationset', []) if i.get('package') in standin_src
                and str(i.get('architecture')) == host_arch}
        report['edges'][src] = sorted(need - {src})
        continue
    for reason in r.get('reasons', []):
        if 'missing' in reason:
            report['missing'].setdefault(src, []).append(reason['missing']['pkg']['unsat-dependency'])
        if 'conflict' in reason:
            c = reason['conflict']
            p1, p2 = c['pkg1'], c['pkg2']
            same = p1['package'] == p2['package'] and p1.get('architecture') != p2.get('architecture')
            kind = ('multiarch-skew' if str(p1.get('version')) != str(p2.get('version')) else 'host-tool-both-arches') if same else 'conflict'
            chain = [d.get('package') for d in (c.get('depchain1') or [{}])[0].get('depchain', [])]
            report['conflicts'].setdefault(src, []).append({
                'kind': kind, 'pkg1': f"{p1['package']}:{p1.get('architecture')} {p1.get('version')}",
                'pkg2': f"{p2['package']}:{p2.get('architecture')} {p2.get('version')}",
                'via': ' -> '.join(str(x) for x in chain)})

# cycles (Tarjan) and layers over the ok sources' needs
g = report['edges']
idx, low, on, st, sccs, n = {}, {}, set(), [], [], [0]
def strong(v):
    idx[v] = low[v] = n[0]; n[0] += 1; st.append(v); on.add(v)
    for w in g.get(v, []):
        if w not in idx:
            strong(w); low[v] = min(low[v], low[w])
        elif w in on:
            low[v] = min(low[v], idx[w])
    if low[v] == idx[v]:
        comp = []
        while True:
            w = st.pop(); on.discard(w); comp.append(w)
            if w == v:
                break
        if len(comp) > 1:
            sccs.append(sorted(comp))
sys.setrecursionlimit(10000)
for v in list(g):
    if v not in idx:
        strong(v)
report['cycles'] = sccs
layers, done = [], set()
pending = set(g)
while pending:
    layer = sorted(v for v in pending if set(g[v]) & pending <= {v})
    if not layer:
        break
    layers.append(layer); done |= set(layer); pending -= set(layer)
report['layers'] = layers
report['unordered'] = sorted(pending)
json.dump(report, open(a.out, 'w'), indent=1)

print(f"closure {report['closure']} sources, {report['rounds']} rounds, +{len(added)} producers discovered")
print(f"predicted :native ({sum(len(v) for v in predicted_native.values())}):")
for s, v in sorted(predicted_native.items()):
    print(f'  {s}: {" ".join(sorted(v))}')
for s, who in sorted(heavy_hit.items()):
    print(f'  heavy stop {s} (needed by {", ".join(sorted(who))})')
for s, who in sorted(added.items()):
    print(f'  + {s}  (needed by {", ".join(who)})')
by = collections.defaultdict(list)
for s, cs in report['conflicts'].items():
    for c in cs:
        by[c['kind']].append((s, c))
for kind, items in by.items():
    print(f'{kind}: {len(items)}')
    for s, c in sorted(items, key=lambda x: x[0]):
        print(f"  {s}: {c['pkg1']}  vs  {c['pkg2']}   via {c['via']}")
print(f"missing (no repo, no source): {len(report['missing'])}")
for s, m in sorted(report['missing'].items()):
    print(f'  {s}: {"; ".join(sorted(set(m)))[:200]}')
print(f"cycles: {len(sccs)}")
for c in sccs:
    print('  ' + ' <-> '.join(c))
print(f"ok {len(report['ok'])}; build layers {len(layers)}; unordered {len(report['unordered'])}")
