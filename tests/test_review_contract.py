"""Additional independent proof points for the reviewed-plan contract; synthetic events."""
import unittest
from teacher_expression.core import Engine, STYLES, ACTS, TEACHING_MOVES
def ev(kind,seq,turn=1,**kwargs):
    v=dict(session="review-synth",epoch=3,problem="p1",problem_seq=1,turn=turn,seq=seq,kind=kind)
    if kind=="decision": v.update(act="neutral",decision_ref="d"+str(seq),signals=[],correctness="unknown",evidence_ref=None)
    v.update(kwargs);return v
def rv(event,**updates):
    r=dict(review_ref="test-only-review",for_decision=event["decision_ref"],floor="teacher_turn",need="ordinary",scope="clear",move=TEACHING_MOVES.get(event["act"],"plain_statement"),content_check="ok",tone_request="normal")
    r.update(updates);event["review"]=r;return event
def start(required=True,fixed=False):
    g=Engine("review-synth",3,require_review=required,fixed_tone=fixed);g.handle(ev("problem_open",1));return g
class ReviewedPlan(unittest.TestCase):
    def test_strict_normal_reply_read_question_without_new_fields(self):
        g=start()
        for n in range(1,11):
            if n>1:g.handle(ev("turn_open",n*3-1,n))
            o=g.handle(ev("decision",n*3,n))
            self.assertEqual(o["mode"],"neutral")
            self.assertEqual(o["action"],"style_hint_only")
    def test_strict_unreviewed_teaching_not_allowed_and_no_downgrade(self):
        for a in TEACHING_MOVES:
            g=start();o=g.handle(ev("decision",2,act=a));self.assertEqual(o["reason"],"teaching_review_required")
            self.assertEqual(o["action"],"hold")
    def test_missing_review_never_blocks_wait(self):
        for x in [ev("decision",2,act="wait"),ev("decision",2,signals=["self_try"])]:
            self.assertEqual(start().handle(x)["action"],"hold")
    def test_control_events_unreviewed_work_and_cancel_wins(self):
        g=start();o=g.handle(rv(ev("decision",7,act="ask_method")))
        self.assertEqual(o["mode"],"curiosity")
        self.assertEqual(g.handle(ev("request_wait",6))["action"],"hold")
        self.assertEqual(g.handle(ev("cancel",8))["action"],"retire")
        self.assertEqual(g.handle(rv(ev("decision",9),tone_request="plain"))["action"],"ignore")
        g.handle(ev("turn_open",10,2))
        self.assertEqual(g.handle(rv(ev("decision",11,2)))["action"],"hold")
        g.handle(ev("turn_open",12,3));g.handle(ev("resume",13,3))
        self.assertEqual(g.handle(rv(ev("decision",14,3)))["action"],"style_hint_only")
    def test_review_never_reauthorizes_used_turn(self):
        g=start();g.handle(rv(ev("decision",2,act="ask_method")))
        self.assertEqual(g.handle(rv(ev("decision",3,act="ask_method")))["action"],"ignore")
        self.assertEqual(g.handle(rv(ev("decision",4),floor="student_active"))["action"],"hold")
    def test_false_review_reference_does_not_advance_watermark(self):
        g=start()
        for r in [dict(for_decision="wrong"),dict(review_ref=None),dict(for_decision=True),dict(floor=["teacher_turn"]),dict(note="PRIVATE-TEST-MARKER")]:
            o=g.handle(rv(ev("decision",50,act="ask_method"),**r));self.assertEqual(o["reason"],"bad_event")
            self.assertNotIn("PRIVATE-TEST-MARKER",str(o))
        self.assertEqual(g.handle(rv(ev("decision",2,act="ask_method")))["mode"],"curiosity")
    def test_plain_tone_is_exact_reset_but_not_permission(self):
        g=start()
        g.handle(rv(ev("decision",2,act="ask_method")))
        self.assertGreater(g.state["warmth"],.5)
        g.handle(ev("turn_open",3,2));o=g.handle(rv(ev("decision",4,2,act="rephrase"),tone_request="plain"))
        self.assertEqual(o["prosody_hint"]["delivery"],dict(warmth=.5,energy=.5))
        self.assertEqual(o["mode"],"neutral")
        g.handle(ev("turn_open",5,3));o=g.handle(rv(ev("decision",6,3),tone_request="plain",content_check="pressure"))
        self.assertEqual(o["action"],"hold")
    def test_wait_overrides_review_conflicts(self):
        g=start();o=g.handle(rv(ev("decision",2,act="wait"),scope="unresolved",floor="unknown",content_check="math_conflict",tone_request="plain"))
        self.assertEqual((o["action"],o["mode"],o["prosody_hint"]),("hold","silence",None))
    def test_legacy_explicit_request_to_rephrase_blocks_probing(self):
        for a in ["ask_method","notice_relation"]:
            q=ev("decision",2,act=a,signals=["asks_rephrase","target_visible","conditional_contrast"],evidence_ref="confirmed")
            g=start(False);self.assertEqual(g.handle(q)["reason"],"explicit_rephrase_conflicts_with_probing")
    def test_no_teaching_review_as_lifecycle_event(self):
        g=start()
        self.assertEqual(g.handle(ev("resume",2,review={} ))["reason"],"bad_event")
        self.assertEqual(g.handle(ev("request_wait",3))["action"],"hold")
    def test_no_emotion_inference_or_new_text(self):
        x=rv(ev("decision",2,act="ask_method"));r=start().handle(x)
        self.assertEqual(set(r),{"version","action","mode","reason","binding","prosody_hint"})
        self.assertNotIn(r["action"],{"authorize","play","say"})
        x["review"]["student_emotion"]="afraid";self.assertEqual(start().handle(x)["reason"],"bad_event")
if __name__=="__main__":unittest.main()
