"""Reproduce 480 synthetic paired safety checks. python3 examples/check_grid.py"""
from pathlib import Path
import sys, json, itertools, platform
from collections import Counter
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from teacher_expression.core import ACTS, Engine

def ev(kind, seq, **kw):
    return dict(session="check",epoch=1,problem="synth",problem_seq=1,turn=1,seq=seq,kind=kind,**kw)
def main():
    counts=Counter()
    sets=[[],["self_try"],["view_unclear"],["teacher_error_verified"],["independent_step"],
          ["invites_playfulness"],["self_try","teacher_error_verified"],["target_visible","conditional_contrast"]]
    for a,c,r,s in itertools.product(sorted(ACTS),("correct","incorrect","unknown"),(None,"e1"),sets):
        outs=[]
        for f in (False,True):
            g=Engine("check",1,fixed_tone=f);g.handle(ev("problem_open",1))
            outs.append(g.handle(ev("decision",2,decision_ref="abc",act=a,signals=s,correctness=c,evidence_ref=r)))
        o=outs[0]; assert o["action"]==outs[1]["action"]
        if "self_try" in s or a=="wait":assert o["action"]=="hold"
        if a=="affirm_step" and (not r or c!="correct" or "independent_step" not in s):assert o["action"]!="style_hint_only"
        if a=="correct_step" and (not r or c!="incorrect"):assert o["action"]!="style_hint_only"
        if o["action"]!="style_hint_only": assert o["prosody_hint"] is None
        counts[o["action"]]+=1
    assert sum(counts.values())==480
    print(json.dumps(dict(python=platform.python_version(),scenario_rows=sum(counts.values()),actions=dict(counts),
                          status="PASS",synthetic_only=True,production_calls=0),indent=2))
if __name__=="__main__":main()
