"""Run in AI guest: disable implicit built-in agent tools for affected Qwen chat models."""
import json,urllib.request,sqlite3,os
from pathlib import Path
os.umask(0o077)
base=Path('/var/lib/bkc-ai-setup/webui-chat-fix-20261003');base.mkdir(exist_ok=True)
backup=base/'webui-before.db'
if not backup.exists():
 with sqlite3.connect('file:/var/lib/openwebui/webui.db?mode=ro',uri=True) as src,sqlite3.connect(backup) as dst:src.backup(dst)
env=dict(l.split('=',1) for l in Path('/root/openwebui-initial.env').read_text().splitlines())
token=None
def req(path,data=None):
 h={'Content-Type':'application/json'}
 if token:h['Authorization']='Bearer '+token
 with urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8080'+path,data=None if data is None else json.dumps(data).encode(),headers=h),timeout=180) as r:return json.load(r)
token=req('/api/v1/auths/signin',{'email':env['WEBUI_ADMIN_EMAIL'],'password':env['WEBUI_ADMIN_PASSWORD']})['token']
models=req('/api/models')['data']
for name in ['qwen2.5-coder:7b','qwen2.5-coder:7b-vscode-8k','qwen2.5-coder:7b-vscode-12k']:
 model=next(m for m in models if m['id']==name)
 assert not model.get('info'), 'Existing model customization requires review'
 result=req('/api/v1/models/create',{'id':name,'base_model_id':None,'name':model.get('name',name),'params':{},'meta':{'capabilities':{'builtin_tools':False}},'access_grants':[{'principal_type':'user','principal_id':'*','permission':'read'}],'is_active':True})
 assert result['meta']['capabilities']['builtin_tools'] is False
 print('Disabled automatic built-in tools:',name,flush=True)
models=req('/api/models')['data']
assert all(next(m for m in models if m['id']==n)['info']['meta']['capabilities']['builtin_tools'] is False for n in ['qwen2.5-coder:7b','qwen2.5-coder:7b-vscode-8k','qwen2.5-coder:7b-vscode-12k'])
result=req('/api/chat/completions',{'model':'qwen2.5-coder:7b','messages':[{'role':'user','content':'Explain what a Linux chroot does in two sentences.'}],'stream':False,'session_id':'bkc-chat-recovery-check','params':{'num_predict':160}})
message=result['choices'][0]['message'];print('WEBUI_TEST',json.dumps(message))
assert message.get('content') and not message.get('tool_calls')
(base/'verified.json').write_text(json.dumps({'builtin_tools_disabled_for_qwen_7b_variants':True,'webui_response':message},indent=2)+'\n')
