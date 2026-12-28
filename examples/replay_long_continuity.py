import json,sys,subprocess,time
from pathlib import Path
module=Path(sys.argv[1]).resolve();fixtures=json.load(open(sys.argv[2]));t=time.monotonic()
data=[]
for group in fixtures:
 ev=group["events"]
 stream=subprocess.check_output([sys.executable,"-B","-m","teacher_expression",group["session"],str(group["epoch"]),"--require-review"],cwd=module,input="".join(json.dumps(x)+"\n" for x in ev),text=True)
 out=[json.loads(x) for x in stream.splitlines()]
 assert len(out)==len(ev)
 for x,o in zip(ev,out):
  assert o["action"] in {"ignore","retire","hold","style_hint_only"}
  if o["binding"] is not None:
   assert all(o["binding"][k]==x[k] for k in ("session","epoch","problem","problem_seq","turn","seq"))
  if o["action"]=="style_hint_only":
   assert o["expression_advice"]["playback_authorization"] is False
   assert o["expression_advice"]["rewrite_requires_deepseek_confirmation"] is True
   assert o["expression_advice"]["automatic_retry"] is False
   assert o["binding"]["content_sha256"]==x["presentation"]["content_sha256"]
   assert all(0<=v<=1 for v in o["prosody_hint"]["delivery"].values())
  else:assert o["prosody_hint"] is None
  assert "text" not in o and "say" not in o and "board" not in o
 data.append(dict(session=group["session"],iter=group["iterations"],events=len(ev),rows=out))
print(json.dumps(dict(wall_seconds=time.monotonic()-t,sessions=data,real_api_calls=0),ensure_ascii=False,indent=2))
