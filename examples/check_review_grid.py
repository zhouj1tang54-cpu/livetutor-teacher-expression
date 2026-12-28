"""Independent finite reviewer-control cross-product; no audio, math content, network."""
from pathlib import Path
import sys,json,itertools
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from teacher_expression.core import Engine,ACTS,TEACHING_MOVES
def ev(kind,seq,**kw):
    return dict(session="grid",epoch=1,problem="p",problem_seq=1,turn=1,kind=kind,seq=seq,**kw)
def main():
    count=Counter()
    for act,floor,scope,risk,tone in itertools.product(sorted(ACTS),["teacher_turn","student_active","unknown"],["clear","unresolved"],
                  ["ok","unverified","pressure","person_label","spoiler","math_conflict","person_humor"],["normal","plain"]):
        flags,cs,ref=[], "unknown",None
        if act=="notice_relation": flags=["target_visible","conditional_contrast"];ref="relation"
        if act=="affirm_step":flags=["independent_step"];cs="correct";ref="checked"
        if act=="correct_step":cs="incorrect";ref="checked"
        if act=="revise_teacher":flags=["teacher_error_verified"];ref="checked"
        if act=="analogy":flags=["invites_playfulness"]
        review=dict(review_ref="r",for_decision="d",floor=floor,need="ordinary",scope=scope,move=TEACHING_MOVES.get(act,"plain_statement"),content_check=risk,tone_request=tone)
        x=ev("decision",2,act=act,signals=flags,correctness=cs,evidence_ref=ref,decision_ref="d",review=review)
        outputs=[]
        for fixed in (False,True):
            g=Engine("grid",1,require_review=True,fixed_tone=fixed)
            g.handle(ev("problem_open",1));outputs.append(g.handle(x))
        a,b=outputs
        expected="hold" if act=="wait" or floor!="teacher_turn" or risk!="ok" or (scope=="unresolved" and act!="clarify_view") else "style_hint_only"
        assert a["action"]==b["action"]==expected,(act,floor,scope,risk,tone,a,b)
        if expected=="hold":
            assert a["prosody_hint"] is None and b["prosody_hint"] is None
        elif tone=="plain":
            assert a["mode"]==b["mode"]=="neutral"
            assert a["prosody_hint"]["delivery"]==b["prosody_hint"]["delivery"]==dict(warmth=.5,energy=.5)
        count[expected]+=1
    assert sum(count.values())==840
    print(json.dumps(dict(cases=sum(count.values()),actions=dict(count),fixed_tone_same_safety=True,status="PASS",synthetic_only=True),indent=2))
if __name__=="__main__":main()
