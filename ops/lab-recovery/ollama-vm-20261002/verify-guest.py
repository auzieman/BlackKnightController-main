"""Run as root in the Ollama guest; credentials never leave the process."""
import json,subprocess,urllib.request
from pathlib import Path

def request(url,data=None,token=None,timeout=180):
 headers={'Content-Type':'application/json'}
 if token:headers['Authorization']='Bearer '+token
 req=urllib.request.Request(url,data=None if data is None else json.dumps(data).encode(),headers=headers)
 with urllib.request.urlopen(req,timeout=timeout) as r:return json.load(r)
assert Path('/var/lib/bkc-ai-setup/complete').exists()
subprocess.run(['nvidia-smi','--query-gpu=name,memory.total,driver_version','--format=csv'],check=True)
tags=request('http://127.0.0.1:11434/api/tags')['models']
names=[m['name'] for m in tags]
assert 'qwen2.5-coder:1.5b' in names
result=request('http://127.0.0.1:11434/api/generate',{'model':'qwen2.5-coder:1.5b','prompt':'Reply with the word ready.','stream':False,'options':{'num_predict':16}})
assert result.get('done') and result.get('response')
loaded=request('http://127.0.0.1:11434/api/ps')['models']
assert any(m.get('size_vram',0)>0 for m in loaded),'Inference did not use GPU memory'
assert request('http://127.0.0.1:8080/health')['status'] is True
env=dict(line.split('=',1) for line in Path('/root/openwebui-initial.env').read_text().splitlines())
auth=request('http://127.0.0.1:8080/api/v1/auths/signin',{'email':env['WEBUI_ADMIN_EMAIL'],'password':env['WEBUI_ADMIN_PASSWORD']})
assert auth['role']=='admin'
models=request('http://127.0.0.1:8080/api/models',token=auth['token'])['data']
assert any(m['id']=='qwen2.5-coder:1.5b' for m in models)
receipt={'ollama_models':names,'gpu_inference':True,'webui_admin_login':True,'webui_models':len(models)}
Path('/var/lib/bkc-ai-setup/verified.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt))
