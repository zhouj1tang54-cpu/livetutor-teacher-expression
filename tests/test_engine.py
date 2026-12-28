import unittest
from itertools import product
from teacher_expression.core import Engine, BASE, ACTS, VERSION

def e(kind, seq, turn=1, **kw):
    obj = dict(session="fake-session", epoch=1, problem="Q1", problem_seq=1, turn=turn, seq=seq, kind=kind)
    if kind == "decision":
        obj.update(decision_ref=f"decision-{seq}", act="neutral", correctness="unknown", evidence_ref=None, signals=[])
    obj.update(kw)
    return obj
def fresh(fixed=False):
    g = Engine("fake-session", 1, fixed_tone=fixed); g.handle(e("problem_open", 1)); return g
def run(**opts):
    return fresh().handle(e("decision",2,**opts))
def mode(**opts): return run(**opts)["mode"]
class Behavior(unittest.TestCase):
    def test_eight_styles(self):
        samples=[
          ("curiosity",dict(act="ask_method")),("discovery_pause",dict(act="notice_relation",signals=["target_visible","conditional_contrast"],evidence_ref="r")),
          ("specific_recognition",dict(act="affirm_step", signals=["independent_step"],correctness="correct",evidence_ref="r")),
          ("patient",dict(act="rephrase",signals=["asks_rephrase"])),
          ("careful_correction",dict(act="correct_step",correctness="incorrect",evidence_ref="r")),
          ("own_mistake",dict(act="revise_teacher",signals=["teacher_error_verified"],evidence_ref="r")),
          ("gentle_humor",dict(act="analogy",signals=["invites_playfulness"])),
          ("silence",dict(act="wait"))]
        for m,x in samples:
            with self.subTest(m=m): self.assertEqual(mode(**x),m)
    def test_no_forced_performance(self): self.assertEqual(mode(),"neutral")
    def test_uncertain_not_praised_or_corrected(self):
        for a in ("affirm_step","correct_step"): self.assertEqual(run(act=a)["action"],"hold")
    def test_no_empty_praise(self):
        for c,ref,s in product(("correct","unknown","incorrect"),(None,"r"),([],["independent_step"])):
            m=mode(act="affirm_step",correctness=c,evidence_ref=ref,signals=s)
            self.assertEqual(m=="specific_recognition", bool(c=="correct" and ref and s))
    def test_teacher_error_priority(self):
        for a in ACTS-{"wait","revise_teacher"}:
            self.assertEqual(run(act=a,signals=["teacher_error_verified"],evidence_ref="r")["action"],"hold")
    def test_not_confessed_without_evidence(self):
        for kw in (dict(signals=[]),dict(signals=["teacher_error_verified"],evidence_ref=None)):
            self.assertEqual(mode(act="revise_teacher",**kw),"silence")
    def test_repair_without_guessing(self):
        for a in ACTS-{"wait","clarify_view"}:
            self.assertEqual(mode(act=a,signals=["view_unclear"]),"silence")
        self.assertEqual(mode(act="clarify_view",signals=["view_unclear"]),"patient")
    def test_no_teasing(self):
        for signs,c in [([],"correct"),(["invites_playfulness","student_confused"],"unknown"),
                         (["invites_playfulness","asks_rephrase"],"unknown"),(["invites_playfulness"],"incorrect")]:
            self.assertEqual(mode(act="analogy",signals=signs,correctness=c),"neutral")
    def test_dont_fake_suspense(self):
        self.assertEqual(mode(act="notice_relation",signals=["target_visible"]),"neutral")
    def test_one_turn_one_hint(self):
        g=fresh(); p=e("decision",2,act="ask_method"); self.assertEqual(g.handle(p)["action"],"style_hint_only")
        self.assertEqual(g.handle(p)["reason"],"duplicate_or_late")
        self.assertEqual(g.handle(dict(p,seq=3,decision_ref="new"))["action"],"ignore")
    def test_same_seq_modified(self):
        g=fresh(); g.handle(e("decision",2)); self.assertEqual(g.handle(e("decision",2,act="ask_method"))["action"],"ignore")
    def test_explicit_wait_until_new_turn_and_resume(self):
        g=fresh(); self.assertEqual(g.handle(e("request_wait",2))["mode"],"silence")
        self.assertEqual(g.handle(e("resume",3))["reason"],"fresh_turn_required")
        self.assertEqual(g.handle(e("decision",4))["action"],"hold"); g.handle(e("turn_open",5,2))
        g.handle(e("resume",6,2)); self.assertEqual(g.handle(e("decision",7,2))["mode"],"neutral")
    def test_wait_survives_problem_change(self):
        g=fresh();g.handle(e("request_wait",2));kw=dict(problem="Q2",problem_seq=2)
        g.handle(e("problem_open",3,**kw)); self.assertEqual(g.handle(e("decision",4,**kw))["action"],"hold")
    def test_self_try_overrides_everything(self):
        for a in ACTS:
            x=run(act=a,signals=["self_try","view_unclear","teacher_error_verified"])
            self.assertEqual((x["action"],x["mode"],x["prosody_hint"]),("hold","silence",None))
    def test_interrupt_instant_and_tombstone(self):
        g=fresh(); g.handle(e("decision",2)); self.assertEqual(g.handle(e("cancel",3))["action"],"retire")
        self.assertEqual(g.handle(e("resume",4))["action"],"ignore"); self.assertEqual(g.handle(e("decision",5))["action"],"ignore")
        g.handle(e("turn_open",6,2)); self.assertEqual(g.handle(e("decision",7,2))["action"],"style_hint_only")
    def test_late_interrupt_same_scope_wins_once(self):
        g=fresh();g.handle(e("decision",8));self.assertEqual(g.handle(e("cancel",7))["action"],"retire")
        self.assertEqual(g.handle(e("cancel",7))["action"],"ignore");self.assertEqual(g.handle(e("decision",9))["action"],"ignore")
    def test_wrong_scope_does_not_advance_watermark(self):
        for bad in (dict(session="elsewhere"),dict(epoch=2),dict(turn=9),dict(problem="Q2"),dict(problem_seq=2)):
            g=fresh(); self.assertEqual(g.handle(e("decision",100000,**bad))["action"],"ignore")
            self.assertEqual(g.handle(e("decision",2))["action"],"style_hint_only")
    def test_old_cancel_does_not_mute_next_turn(self):
        g=fresh();g.handle(e("turn_open",9,2))
        for n in (7,20): self.assertEqual(g.handle(e("cancel",n,1))["action"],"ignore")
        self.assertEqual(g.handle(e("decision",10,2))["action"],"style_hint_only")
    def test_old_problem_cannot_reopen(self):
        g=fresh(); scope=dict(problem_seq=2,problem="Q2")
        g.handle(e("problem_open",6,**scope));self.assertEqual(g.handle(e("problem_open",8))["action"],"ignore")
        self.assertEqual(g.handle(e("decision",9))["action"],"ignore")
        self.assertEqual(g.handle(e("decision",7,**scope))["action"],"style_hint_only")
    def test_closed_stays_closed(self):
        g=fresh();self.assertEqual(g.handle(e("close",2))["action"],"retire")
        self.assertEqual(g.handle(e("problem_open",3,problem_seq=2))["reason"],"inactive_connection")
    def test_invalid_and_unknown_fields_fail_closed_without_echo(self):
        for obj in (None, [], {}, e("decision",9,age=9), e("decision",True), e("decision",2,act=[]),
                    e("decision",9,signals=[{}]), e("decision",2,signals=["asks_why","asks_why"]),
                    e("decision",2,signals=["voice_sounds_sad"]),e("decision",2,epoch=1.0),e("decision",2,problem="§"),
                    e("decision",2,proof="SENSITIVE-MARKER"),e("decision",2,evidence_ref=True)):
            g=fresh();o=g.handle(obj);self.assertEqual(o["reason"],"bad_event");self.assertNotIn("SENSITIVE-MARKER",str(o))
            self.assertEqual(g.handle(e("decision",2))["action"],"style_hint_only")
    def test_continuity_and_decay(self):
        g=fresh();g.handle(e("decision",2,act="rephrase"));w=g.state["warmth"]
        g.handle(e("turn_open",3,2));self.assertLess(g.state["warmth"],w);self.assertGreater(g.state["warmth"],.5)
        g.handle(e("problem_open",4,problem_seq=2,problem="Q2"));self.assertEqual(g.state,BASE)
    def test_deterministic_bounded_style(self):
        g=fresh();h=fresh()
        for n in range(1,300):
            for ev in [e("turn_open",n*3,n+1),e("decision",n*3+1,n+1,act="rephrase")]:
                self.assertEqual(g.handle(ev),h.handle(ev))
            self.assertTrue(all(0<=val<=1 for val in g.state.values()))
    def test_fixed_baseline_same_gates_not_same_colors(self):
        for a in ACTS:
            x=e("decision",2,act=a); y=fresh().handle(x);z=fresh(True).handle(x)
            self.assertEqual(y["action"],z["action"])
            if z["action"]=="style_hint_only":self.assertEqual(z["mode"],"neutral")
    def test_no_output_content_or_permission(self):
        for a in ACTS:
            z=run(act=a);self.assertEqual(set(z),{"version","action","mode","reason","binding","prosody_hint"})
            self.assertNotIn(z["action"],{"play","speak","authorize"});self.assertEqual(z["version"],VERSION)
    def test_late_current_self_try_holds_and_persists_without_replaying(self):
        g=fresh();g.handle(e("decision",8))
        off=g.handle(e("request_wait",6));self.assertEqual((off["reason"],off["action"]),("late_current_self_try","hold"))
        self.assertEqual(g.handle(e("request_wait",6))["action"],"ignore")
        g.handle(e("turn_open",9,2));self.assertEqual(g.handle(e("decision",10,2))["action"],"hold")
    def test_late_wait_other_turn_problem_or_cancelled_ignored(self):
        for override in (dict(turn=3),dict(problem="Q5"),dict(epoch=2)):
            g=fresh();g.handle(e("decision",10));self.assertEqual(g.handle(e("request_wait",7,**override))["action"],"ignore")
            self.assertFalse(g.waiting)
        g=fresh();g.handle(e("cancel",9));g.handle(e("request_wait",7));g.handle(e("request_wait",11))
        self.assertFalse(g.waiting)
    def test_teacher_wait_does_not_prevent_next_turn(self):
        g=fresh();self.assertEqual(g.handle(e("decision",2,act="wait"))["action"],"hold")
        g.handle(e("turn_open",3,2));self.assertEqual(g.handle(e("decision",4,2))["action"],"style_hint_only")
    def test_session_bind_constructor(self):
        for s,n in [("fake",0),("bad name",1),("fake",True),(None,1)]:
            with self.assertRaises(ValueError):Engine(s,n)
if __name__=="__main__": unittest.main()
