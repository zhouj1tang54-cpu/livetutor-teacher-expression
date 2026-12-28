import unittest,hashlib
from teacher_expression.core import Engine
def h(s):return hashlib.sha256(s.encode()).hexdigest()
PARTS=[dict(segment_id="s1",segment_index=1,segment_sha256=h("一。"),segment_role="plain"),dict(segment_id="s2",segment_index=2,segment_sha256=h("二？"),segment_role="question")]
def E(k,n,t=1,problem="p",ps=1,**kw):
 x=dict(session="s",epoch=1,problem=problem,problem_seq=ps,turn=t,seq=n,kind=k)
 if k=="decision":x.update(decision_ref=f"d{n}",act="neutral",signals=[],correctness="unknown",evidence_ref=None)
 x.update(kw);return x
def parent(n=2,t=1,**kw):
 x=E("decision",n,t,**kw)
 x["presentation"]=dict(for_decision=x["decision_ref"],content_ref="c",content_sha256=h("一。二？"),approval_source="ordinary_host_approved",plan={"plan_ref":f"p{n}","segments":[dict(a) for a in PARTS]})
 return x
def segment(p,n,i,**kw):
 f={k:p[k] for k in ("session","epoch","problem","problem_seq","turn","decision_ref")};f.update(kind="segment",seq=n)
 q=p["presentation"];f.update({k:q[k] for k in ("content_ref","content_sha256","approval_source")});f.update(plan_ref=q["plan"]["plan_ref"],**q["plan"]["segments"][i-1]);f.update(kw);return f
def pref(n,ref,order=None,t=1,**updates):
 x=E("preference",n,t,preference_ref=ref,updates=updates)
 if order is not None:x["feedback_seq"]=order
 return x
def start():
 g=Engine("s",1,require_review=True);g.handle(E("problem_open",1));return g
class Segments(unittest.TestCase):
 def test_plan_not_speech_and_order(self):
  g=start();p=parent();o=g.handle(p);self.assertEqual(o["reason"],"segment_plan_bound");self.assertEqual(o["action"],"ignore");self.assertIsNone(o["prosody_hint"])
  self.assertEqual(g.handle(segment(p,3,2))["reason"],"segment_out_of_order");a=g.handle(segment(p,4,1));self.assertEqual(a["expression_advice"]["route"],"same_approved_segment")
  self.assertEqual(g.handle(segment(p,5,1))["reason"],"segment_out_of_order")
  b=g.handle(segment(p,6,2));self.assertEqual(b["binding"]["segment_id"],"s2");self.assertEqual(b["prosody_hint"]["pause"],"after_question");self.assertFalse(b["expression_advice"]["playback_authorization"])
  self.assertEqual(g.handle(segment(p,7,2))["reason"],"no_active_segment_plan")
 def test_bound_snapshot_immutable_inputs(self):
  g=start();p=parent();g.handle(p);old=segment(p,3,1);p["presentation"]["plan"]["segments"][0]["segment_id"]="wrong"
  self.assertEqual(g.handle(old)["action"],"style_hint_only")
 def test_output_mutation_not_corrupt_next_hint(self):
  g=start();p=parent();g.handle(p);o=g.handle(segment(p,3,1));o["prosody_hint"]["delivery"]["warmth"]=999;o["expression_advice"]["playback_authorization"]=True
  z=g.handle(segment(p,4,2));self.assertLessEqual(z["prosody_hint"]["delivery"]["warmth"],1);self.assertFalse(z["expression_advice"]["playback_authorization"])
 def test_late_cancel_and_wait_clear(self):
  for k in ("cancel","request_wait"):
   g=start();p=parent();g.handle(p);g.handle(segment(p,5,1));g.handle(E(k,4));self.assertEqual(g.handle(segment(p,6,2))["reason"],"no_active_segment_plan")
 def test_wrong_identity_no_hint(self):
  g=start();p=parent();g.handle(p);self.assertEqual(g.handle(segment(p,3,1,segment_sha256="0"*64))["reason"],"segment_binding_mismatch");self.assertEqual(g.handle(segment(p,4,1))["action"],"style_hint_only")
 def test_duplicate_preference_after_reset(self):
  g=start();g.handle(pref(2,"first",1,tone="plain"));g.handle(pref(3,"reset",3,tone="default"))
  self.assertEqual(g.handle(pref(4,"first",4,tone="plain"))["reason"],"duplicate_preference_reference")
  self.assertEqual(g.handle(pref(5,"late-different",2,tone="plain"))["reason"],"stale_preference_feedback");self.assertEqual(g.preferences["tone"],"default")
 def test_bounded_refs_and_original_order_after_eviction(self):
  g=start();g.handle(pref(2,"first",1,tone="plain"))
  for n in range(3,103):g.handle(pref(n,"r-"+str(n),n,tone="default"))
  self.assertLessEqual(len(g._recent_preference_refs),64)
  self.assertEqual(g.handle(pref(104,"first",1,tone="plain"))["reason"],"stale_preference_feedback");self.assertEqual(g.preferences["tone"],"default")
 def test_new_preference_invalidates_plan_duplicate_does_not(self):
  g=start();g.handle(pref(2,"first",2,pace="slower"));p=parent(3);g.handle(p)
  self.assertEqual(g.handle(pref(4,"first",3,pace="default"))["reason"],"duplicate_preference_reference");self.assertEqual(g.handle(segment(p,5,1))["action"],"style_hint_only")
  g.handle(pref(6,"fresh",6,pace="default"));self.assertEqual(g.handle(segment(p,7,2))["reason"],"no_active_segment_plan")
 def test_plan_bound_peak(self):
  g=start();p=parent();p["presentation"]["plan"]["segments"]=[dict(PARTS[0],segment_id=f"a{i}",segment_index=i) for i in range(1,34)]
  self.assertEqual(g.handle(p)["reason"],"bad_event");self.assertEqual(g.handle(E("decision",3))["action"],"style_hint_only")
if __name__=="__main__":unittest.main()
