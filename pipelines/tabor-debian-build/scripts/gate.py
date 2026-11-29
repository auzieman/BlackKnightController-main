"""Read declarative admission state; never initiate an unexplained retry."""
import json
from pathlib import Path
p=Path(__file__).resolve().parents[1]
a=json.loads((p/'build-plan.json').read_text())
print(json.dumps({'status':a['status'],'reuse_complete_sources':a['reuse_complete_sources'],'repair_before_dispatch':a['repair_before_dispatch'],'explicit_producer_review':a['explicit_producer_review'],'evidence_runs':a['evidence_runs'],'compiler_dispatched':False},indent=2))
if a['status']!='ready':raise SystemExit('MATE compilation held: source repairs, complete producer closure and qualified shared Docker inputs must pass before dispatch.')
raise SystemExit('No compiler dispatch adapter qualified yet; no build initiated.')
