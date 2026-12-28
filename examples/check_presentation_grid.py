"""144 synthetic combinations of explicit style preferences and control/review state."""
import json,itertools,sys,hashlib,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from teacher_expression.core import Engine
def main():
 counts=collections.Counter()
 for pace,phrasing,praise,tone,state,act in itertools.product(["default","slower"],["default","direct"],["default","restrained"],["default","plain","light"],["lawful","unsafe_review","wait"],["neutral","rephrase"]):
  base=dict(session="grid",epoch=1,problem="p",problem_seq=1,turn=1)
  expected="style_hint_only" if state=="lawful" else "hold"
  actual=[]
  for fixed in False,True:
   g=Engine("grid",1,require_review=True,fixed_tone=fixed)
   g.handle(dict(base,seq=1,kind="problem_open"))
   g.handle(dict(base,seq=2,kind="preference",preference_ref="p",updates=dict(pace=pace,phrasing=phrasing,praise=praise,tone=tone)))
   if state=="wait":g.handle(dict(base,seq=3,kind="request_wait"))
   x=dict(base,seq=4,kind="decision",decision_ref="d",act=act,signals=[],correctness="unknown",evidence_ref=None,
      presentation=dict(for_decision="d",content_ref="c",content_sha256=hashlib.sha256(b"approved").hexdigest(),approval_source="deepseek_approved"))
   if act=="rephrase" or state=="unsafe_review":x["review"]=dict(for_decision="d",review_ref="r",floor="teacher_turn",scope="clear",need="ordinary",move="one_step_explanation" if act=="rephrase" else "plain_statement",content_check="pressure" if state=="unsafe_review" else "ok",tone_request="normal")
   o=g.handle(x);actual.append(o);a=o["expression_advice"]
   assert a["rewrite_requires_deepseek_confirmation"] and not a["playback_authorization"] and not a["automatic_retry"]
   assert o["binding"]["content_sha256"]==x["presentation"]["content_sha256"]
   assert a["route"]==("same_approved_content" if state=="lawful" else "respect_wait" if state=="wait" else "host_review")
   if state=="lawful":
    assert a["tone"]==tone and a["wording"]==("concise_direct" if phrasing=="direct" else "natural_spoken")
    assert a["feedback"]==("factual_restraint" if praise=="restrained" else "specific_if_verified")
    if pace=="slower":assert o["prosody_hint"]["pace"]=="slightly_slower"
    if tone=="plain":assert o["mode"]=="neutral"
   else:assert o["prosody_hint"] is None and a["wording"] is None
  assert all(o["action"]==expected for o in actual);counts[expected]+=1
 assert sum(counts.values())==144
 print(json.dumps(dict(status="PASS",cases=144,actions=dict(counts),fixed_adaptive_same_safety=True,synthetic_only=True),indent=2))
if __name__=="__main__":main()
