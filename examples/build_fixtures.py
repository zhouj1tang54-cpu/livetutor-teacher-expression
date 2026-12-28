"""Only invented structured signals. No student transcripts, profiles or math answers."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def events():
    base={"session":"demo","epoch":3,"problem":"Q1","problem_seq":1,"turn":1}
    rows=[]
    def event(kind,expected,**extra):
        z=dict(base,kind=kind,seq=len(rows)+1)
        if kind=="decision":
            z.update(act="neutral",decision_ref="approved-"+str(z["seq"]),signals=[],correctness="unknown",evidence_ref=None)
        z.update(extra); rows.append((z,expected))
    def turn():base["turn"]+=1;event("turn_open","ignore")
    event("problem_open","ignore")
    event("decision","curiosity",act="ask_method",signals=["asks_why"])
    turn();event("decision","discovery_pause",act="notice_relation",signals=["target_visible","conditional_contrast"],evidence_ref="diagram-2")
    event("cancel","retire");event("decision","ignore",act="affirm_step",signals=["independent_step"],correctness="correct",evidence_ref="step-2")
    turn();event("request_wait","silence");event("decision","silence")
    turn();event("decision","silence",act="rephrase")
    turn();event("resume","ignore");event("decision","patient",act="rephrase",signals=["asks_rephrase"])
    turn();event("decision","careful_correction",act="correct_step",correctness="incorrect",evidence_ref="checked-4")
    turn();event("decision","own_mistake",act="revise_teacher",signals=["teacher_error_verified"],evidence_ref="teacher-readback")
    turn();event("decision","specific_recognition",act="affirm_step",signals=["independent_step"],correctness="correct",evidence_ref="new-step")
    base.update(problem="Q2",problem_seq=2,turn=1)
    event("problem_open","ignore");event("decision","ignore",problem="Q1",problem_seq=1,turn=8)
    event("decision","silence",act="affirm_step",correctness="correct",evidence_ref="assisted-step")
    turn();event("decision","gentle_humor",act="analogy",signals=["invites_playfulness"])
    turn();event("decision","neutral");event("close","retire")
    return rows
if __name__=="__main__":
    rows=events()
    (ROOT/'synthetic.jsonl').write_text(''.join(json.dumps(x,separators=(',',':'))+'\n' for x,_ in rows),encoding='utf-8')
    (ROOT/'expected.txt').write_text('\n'.join(m for _,m in rows)+'\n',encoding='utf-8')
