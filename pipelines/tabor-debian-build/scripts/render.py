"""Template adapter for the recovered edge runner; no package/build logic here."""
import ast,hashlib,json,os,subprocess,sys
from pathlib import Path
from jinja2 import Environment,FileSystemLoader,StrictUndefined
from services.pipeline_catalog import pipeline_by_id,resolve_pipeline_dictionary
root=Path(__file__).resolve().parents[1]
run=os.environ['BKC_RUN_ID']
resolved=resolve_pipeline_dictionary(pipeline_by_id('tabor-debian-build'))
if resolved['missing']:raise ValueError(resolved['missing'])
name=sys.argv[1]
if name not in {'mate-review.py.j2','mate-detail.py.j2','mate-execute.py.j2','dependency-closure.py.j2'}:raise ValueError('Undeclared template')
env=Environment(loader=FileSystemLoader(str(root/'templates')),undefined=StrictUndefined)
content=env.get_template(name).render(dictionary=resolved['values'],run_id=run)
ast.parse(content, filename=name.removesuffix('.j2'))
dest=Path('/app/dictionaries/artifacts')/run;dest.mkdir(parents=True,exist_ok=True)
artifact=dest/name.removesuffix('.j2');artifact.write_text(content)
meta={'template':name,'sha256':hashlib.sha256(content.encode()).hexdigest(),'artifact':str(artifact),'configuration_layers':resolved['layers']}
(dest/(name+'.render.json')).write_text(json.dumps(meta,indent=2)+'\n')
print(json.dumps(meta),flush=True)
result=subprocess.run(['python3',str(artifact)],text=True,capture_output=True,timeout=3600)
(dest/(name+'.stdout')).write_text(result.stdout);(dest/(name+'.stderr')).write_text(result.stderr)
print(result.stdout[-5500:]);print(result.stderr[-500:])
raise SystemExit(result.returncode)
