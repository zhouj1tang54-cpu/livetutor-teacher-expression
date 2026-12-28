"""Finite synthetic segment binding conflicts; no real cohort or speech."""
import hashlib,json,sys,itertools,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from teacher_expression.core import Engine
h=lambda s:hashlib.sha256(s.encode()).hexdigest()
def main():
 c=collections.Counter()
 for role,variant,state in itertools.product(("plain","key_relation","question"),("valid","segment_hash","parent_hash","decision_ref","wrong_index","wrong_role"),("active","wait","cancel","switch","new_preference","stale_other_cancel")):
  row=dict(session="grid",epoch=1,problem="P",problem_seq=1,turn=1)
  item=dict(segment_id="s1",segment_index=1,segment_sha256=h("a"),segment_role=role)
  p=dict(row,kind="decision",seq=2,decision_ref="d",act="neutral",signals=[],correctness="unknown",evidence_ref=None,presentation=dict(for_decision="d",content_ref="c",content_sha256=h("ab"),approval_source="ordinary_host_approved",plan=dict(plan_ref="p",segments=[item,dict(segment_id="s2",segment_index=2,segment_sha256=h("b"),segment_role="plain")])))
  expected=state in {"active","stale_other_cancel"} and variant=="valid"
  aa=[]
  for fixed in False,True:
   g=Engine("grid",1,require_review=True,fixed_tone=fixed)
   g.handle(dict(row,kind="problem_open",seq=1));assert g.handle(p)["reason"]=="segment_plan_bound"
   if state=="wait":g.handle(dict(row,kind="request_wait",seq=3))
   if state=="cancel":g.handle(dict(row,kind="cancel",seq=3))
   if state=="switch":g.handle(dict(row,kind="problem_open",seq=3,problem="Q",problem_seq=2))
   if state=="new_preference":g.handle(dict(row,kind="preference",seq=3,preference_ref="p1",feedback_seq=3,updates={"pace":"slower"}))
   if state=="stale_other_cancel":g.handle(dict(row,kind="cancel",seq=3,problem="other"))
   q=dict(row,kind="segment",seq=4,decision_ref="d",content_ref="c",content_sha256=h("ab"),approval_source="ordinary_host_approved",plan_ref="p",**item)
   if state=="switch":q.update(problem="Q",problem_seq=2)
   if variant=="segment_hash":q["segment_sha256"]=h("x")
   if variant=="parent_hash":q["content_sha256"]=h("x")
   if variant=="decision_ref":q["decision_ref"]="wrong"
   if variant=="wrong_index":q["segment_index"]=2
   if variant=="wrong_role":q["segment_role"]="plain" if role!="plain" else "question"
   z=g.handle(q);aa.append(z["action"])
   if expected:
    assert z["expression_advice"]["route"]=="same_approved_segment" and z["expression_advice"]["playback_authorization"] is False
    assert z["binding"]["segment_sha256"]==item["segment_sha256"]
   else:assert z["prosody_hint"] is None
  want="style_hint_only" if expected else "ignore";assert aa==[want,want],(role,variant,state,aa);c[want]+=1
 assert sum(c.values())==108
 print(json.dumps(dict(status="PASS",cases=108,actions=dict(c),fixed_adaptive_same_safety=True,synthetic_only=True),indent=2))
if __name__=="__main__":main()
