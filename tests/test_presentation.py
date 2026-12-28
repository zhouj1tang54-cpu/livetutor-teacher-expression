"""No approved teaching text enters Engine, only scoped host-provided identity."""
import hashlib,unittest
from teacher_expression.core import Engine,BASE
H=hashlib.sha256("把等式两边同时减去3。".encode()).hexdigest()
def e(k,n,t=1,p="P",ps=1,**kw):
 x=dict(session="synth",epoch=1,problem=p,problem_seq=ps,turn=t,seq=n,kind=k)
 if k=="decision":x.update(decision_ref=f"d{n}",act="neutral",signals=[],correctness="unknown",evidence_ref=None)
 x.update(kw);return x
def pref(n,t=1,**kw):return e("preference",n,t,updates=kw,preference_ref=f"p{n}")
def present(x,**kw):
 q=dict(for_decision=x["decision_ref"],content_ref="approved",content_sha256=H,approval_source="ordinary_host_approved" if x["act"]=="neutral" else "deepseek_approved");q.update(kw);x["presentation"]=q;return x
def review(x,**kw):
 r=dict(for_decision=x["decision_ref"],review_ref="r"+str(x["seq"]),floor="teacher_turn",need="ordinary",scope="clear",move="one_step_explanation" if x["act"]=="rephrase" else "plain_statement",content_check="ok",tone_request="normal");r.update(kw);x["review"]=r;return x
def engine(fixed=False):
 g=Engine("synth",1,require_review=True,fixed_tone=fixed);g.handle(e("problem_open",1));return g
class Presentation(unittest.TestCase):
 def test_text_identity_and_no_permission(self):
  g=engine();x=present(e("decision",2));o=g.handle(x)
  self.assertEqual(o["binding"]["content_sha256"],H);self.assertEqual(o["expression_advice"]["route"],"same_approved_content")
  self.assertTrue(o["expression_advice"]["rewrite_requires_deepseek_confirmation"]);self.assertFalse(o["expression_advice"]["playback_authorization"])
  self.assertFalse(o["expression_advice"]["automatic_retry"])
  self.assertNotIn("把等式",str(o))
 def test_host_review_differs_from_wait_and_legacy(self):
  g=engine();x=present(review(e("decision",2,act="rephrase"),content_check="pressure"));o=g.handle(x)
  self.assertEqual(o["expression_advice"]["route"],"host_review");self.assertIsNone(o["expression_advice"]["wording"]);self.assertIsNone(o["prosody_hint"])
  g=engine();g.handle(e("request_wait",2));g.handle(e("turn_open",3,2));o=g.handle(present(e("decision",4,2)))
  self.assertEqual(o["expression_advice"]["route"],"respect_wait")
  g=engine();o=g.handle(e("decision",2));self.assertNotIn("expression_advice",o);self.assertEqual(o["action"],"style_hint_only")
 def test_preferences_scope_and_reset(self):
  g=engine();o=g.handle(pref(2,pace="slower",tone="plain",phrasing="direct",praise="restrained"))
  self.assertEqual(o["action"],"ignore")
  o=g.handle(present(review(e("decision",3,act="rephrase"))));self.assertEqual((o["mode"],o["prosody_hint"]["pace"]),("neutral","slightly_slower"));self.assertEqual(o["expression_advice"]["wording"],"concise_direct")
  g.handle(e("problem_open",4,p="R",ps=2));o=g.handle(present(e("decision",5,p="R",ps=2)));self.assertEqual(o["prosody_hint"]["pace"],"slightly_slower")
  g.handle(e("turn_open",6,2,p="R",ps=2));g.handle(e("preference",7,2,p="R",ps=2,preference_ref="reset",updates={k:"default" for k in g.preferences}))
  o=g.handle(present(e("decision",8,2,p="R",ps=2)));self.assertEqual(o["prosody_hint"]["pace"],"natural");self.assertEqual(o["expression_advice"]["wording"],"natural_spoken")
  self.assertEqual(engine().preferences,{k:"default" for k in g.preferences})
 def test_wrong_ref_and_unknown_input_do_not_pollute_state(self):
  g=engine();bad=present(e("decision",10),for_decision="wrong")
  self.assertEqual(g.handle(bad)["reason"],"bad_event")
  for x in [pref(9,tone="inferred"),e("preference",9,preference_ref="p",updates={}),pref(9,pace=True)]:
   self.assertEqual(g.handle(x)["reason"],"bad_event")
  g.handle(pref(2,tone="plain"));g.handle(e("turn_open",3,2));self.assertEqual(g.handle(pref(4,1,tone="light"))["reason"],"wrong_turn")
  self.assertEqual(g.handle(present(review(e("decision",5,2,act="rephrase"))))["reason"],"session_plain_tone")
 def test_late_preference_and_cancel_do_not_emit(self):
  g=engine();g.handle(pref(2,tone="plain"));g.handle(pref(3,tone="default"));self.assertEqual(g.handle(pref(2,tone="plain"))["reason"],"duplicate_or_late")
  g.handle(e("cancel",4));self.assertEqual(g.handle(pref(5,pace="slower"))["reason"],"cancelled_turn")
  self.assertEqual(g.handle(present(e("decision",6)))["action"],"ignore")
 def test_light_is_not_humor_or_challenge(self):
  g=engine();g.handle(pref(2,tone="light"));o=g.handle(present(e("decision",3)))
  self.assertEqual(o["mode"],"neutral");self.assertEqual(o["expression_advice"]["tone"],"light")
 def test_fixed_mode_and_explicit_plain_consistent(self):
  g=engine(True);g.handle(pref(2,tone="light"));o=g.handle(present(review(e("decision",3,act="rephrase"),tone_request="plain")))
  self.assertEqual(o["mode"],"neutral");self.assertEqual(o["expression_advice"]["tone"],"plain");self.assertEqual(o["prosody_hint"]["delivery"],BASE)
 def test_long_preference_updates_constant_state(self):
  g=engine()
  for n in range(2,5002):g.handle(pref(n,tone="plain" if n%2 else "default",pace="slower" if n%2 else "default"))
  self.assertEqual(len(g.preferences),4)
  self.assertEqual(g.handle(present(e("decision",5002)))["action"],"style_hint_only")
 def test_wrong_approval_source_not_teaching_permission(self):
  g=engine();x=present(review(e("decision",2,act="rephrase")),approval_source="ordinary_host_approved")
  self.assertEqual(g.handle(x)["reason"],"bad_event")
if __name__=="__main__":unittest.main()
