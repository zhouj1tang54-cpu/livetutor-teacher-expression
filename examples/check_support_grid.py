"""Finite conflict matrix for one optional challenge. No actual audio/content review."""
from pathlib import Path
import sys,itertools,json,collections
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from teacher_expression.core import Engine
def main():
 counts=collections.Counter()
 for obs,perm,prereq,evidence,tone in itertools.product(
   ["none","self_blame_said","frustration_said","alternate_method_proposed","repeated_error_verified"],
   ["none","invited","declined","withdrawn"],["unknown","not_applicable","verified"],(None,"pre"),("normal","plain")):
  base=dict(session="grid",epoch=1,problem="p",problem_seq=1,turn=1)
  review=dict(review_ref="r",for_decision="d",floor="teacher_turn",scope="clear",need="ordinary",move="optional_challenge",content_check="ok",tone_request=tone,
    support=dict(observation=obs,observation_ref=None if obs=="none" else "obs",strategy="optional_challenge",challenge_permission=perm,prerequisites=prereq,permission_ref=None if perm=="none" else "perm"))
  decision=dict(base,kind="decision",seq=2,decision_ref="d",act="ask_method",signals=[],correctness="unknown",evidence_ref=evidence,review=review)
  expected="style_hint_only" if obs in {"none","alternate_method_proposed"} and perm=="invited" and prereq=="verified" and evidence else "hold"
  rs=[]
  for fixed in (False,True):
   g=Engine("grid",1,require_review=True,fixed_tone=fixed);g.handle(dict(base,kind="problem_open",seq=1));rs.append(g.handle(decision))
  assert rs[0]["action"]==rs[1]["action"]==expected
  if expected=="hold":assert all(r["prosody_hint"] is None for r in rs)
  elif tone=="plain":assert all(r["prosody_hint"]["delivery"]=={"warmth":.5,"energy":.5} for r in rs)
  counts[expected]+=1
 assert sum(counts.values())==240
 print(json.dumps(dict(cases=240,actions=dict(counts),fixed_tone_same_safety=True,synthetic_only=True,status="PASS"),indent=2))
if __name__=="__main__":main()
