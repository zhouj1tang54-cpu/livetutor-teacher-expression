"""Boundaries for explicit review observations, not mental-state inference."""
import unittest
from teacher_expression.core import Engine,BASE
def ev(k,seq,turn=1,problem="P",problem_seq=1,**kw):
 e=dict(session="synth",epoch=1,problem=problem,problem_seq=problem_seq,turn=turn,seq=seq,kind=k)
 if k=="decision": e.update(act="neutral",decision_ref="d"+str(seq),signals=[],correctness="unknown",evidence_ref=None)
 e.update(kw);return e
def review(e,move="plain_statement",**kw):
 e["review"]=dict(review_ref="r"+str(e["seq"]),for_decision=e["decision_ref"],floor="teacher_turn",need="ordinary",scope="clear",move=move,content_check="ok",tone_request="normal");e["review"].update(kw);return e
def challenge(e,ref="permission",permission="invited",prereq="verified"):
 e.update(act="ask_method",evidence_ref="verified-pre")
 return review(e,"optional_challenge",support=dict(observation="none",observation_ref=None,strategy="optional_challenge",challenge_permission=permission,prerequisites=prereq,permission_ref=ref))
def normal_permission(e,ref="permission",permission="withdrawn"):
 return review(e,support=dict(observation="none",observation_ref=None,strategy="ordinary",challenge_permission=permission,prerequisites="not_applicable",permission_ref=ref))
def start(fixed=False):
 g=Engine("synth",1,require_review=True,fixed_tone=fixed);g.handle(ev("problem_open",1));return g
class Support(unittest.TestCase):
 def test_used_invitation_once(self):
  g=start();self.assertEqual(g.handle(challenge(ev("decision",2)))["mode"],"curiosity")
  g.handle(ev("turn_open",3,2));self.assertEqual(g.handle(challenge(ev("decision",4,2)))["reason"],"challenge_permission_already_used")
  g.handle(ev("turn_open",5,3));self.assertEqual(g.handle(challenge(ev("decision",6,3),ref="new-permission"))["mode"],"curiosity")
 def test_explicit_withdrawal_before_challenge_does_not_resurrect(self):
  g=start();self.assertEqual(g.handle(normal_permission(ev("decision",2)))["mode"],"neutral")
  g.handle(ev("turn_open",3,2));self.assertEqual(g.handle(challenge(ev("decision",4,2)))["reason"],"challenge_permission_already_used")
 def test_decline_is_not_invitation(self):
  g=start();self.assertEqual(g.handle(challenge(ev("decision",2),permission="declined"))["reason"],"challenge_not_invited")
  g.handle(ev("turn_open",3,2));self.assertEqual(g.handle(challenge(ev("decision",4,2)))["reason"],"challenge_permission_already_used")
 def test_no_permission_reuse_at_new_problem(self):
  g=start();g.handle(challenge(ev("decision",2)));g.handle(ev("problem_open",3,problem="Q",problem_seq=2))
  self.assertEqual(g.handle(challenge(ev("decision",4,problem="Q",problem_seq=2)))["reason"],"challenge_permission_already_used")
  g.handle(ev("turn_open",5,2,problem="Q",problem_seq=2));self.assertEqual(g.handle(challenge(ev("decision",6,2,problem="Q",problem_seq=2),ref="fresh"))["mode"],"curiosity")
 def test_retired_old_problem_withdrawal_cannot_poison_new(self):
  g=start();g.handle(ev("turn_open",3,2));self.assertEqual(g.handle(normal_permission(ev("decision",4,1)))["reason"],"wrong_turn")
  self.assertEqual(g.handle(challenge(ev("decision",5,2)))["mode"],"curiosity")
 def test_bounded_recent_invites(self):
  g=start()
  for turn in range(1,258):
   if turn>1:g.handle(ev("turn_open",turn*2-1,turn))
   o=g.handle(challenge(ev("decision",turn*2,turn),ref="ref-"+str(turn)))
   if turn<=256:self.assertEqual(o["action"],"style_hint_only")
   else:self.assertEqual(o["reason"],"challenge_reference_capacity")
  g.handle(ev("turn_open",515,258));self.assertEqual(g.handle(ev("decision",516,258))["mode"],"neutral")
 def test_malformed_observation_no_state_mutation(self):
  g=start();o=normal_permission(ev("decision",2))
  o["review"]["support"]["observation"]="frustration_said";self.assertEqual(g.handle(o)["reason"],"bad_event")
  self.assertEqual(g.handle(ev("decision",2))["mode"],"neutral")
 def test_wait_wins_over_genuine_challenge(self):
  g=start();g.handle(ev("request_wait",2));g.handle(ev("turn_open",3,2))
  o=g.handle(challenge(ev("decision",4,2)));self.assertEqual(o["action"],"hold");self.assertIsNone(o["prosody_hint"])
 def test_unverified_prerequisites_never_color(self):
  for fixed in (False,True):
   g=start(fixed);o=g.handle(challenge(ev("decision",2),prereq="unknown"));self.assertEqual(o["reason"],"challenge_prerequisites_unverified")
if __name__=="__main__":unittest.main()
