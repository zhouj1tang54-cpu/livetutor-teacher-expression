"""Synthetic trusted host observations; output checks only, no real model/audio."""
import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from teacher_expression.core import Engine,TEACHING_MOVES,STYLES,BASE,VERSION
results=[]
class Flow:
    def __init__(self,name,fixed=False):
        self.s=name;self.epoch=1;self.problem="p";self.problem_seq=self.turn=1;self.seq=0
        self.g=Engine(name,1,require_review=True,fixed_tone=fixed)
        self.trace=[];self.send("problem_open")
    def send(self,k,**kw):
        self.seq+=1;e=dict(session=self.s,epoch=self.epoch,problem=self.problem,problem_seq=self.problem_seq,turn=self.turn,seq=self.seq,kind=k,**kw)
        o=self.g.handle(e);self.trace.append({"input":e,"output":o,"state":dict(self.g.state)});return o
    def next(self):self.turn+=1;return self.send("turn_open")
    def topic(self):self.problem_seq+=1;self.turn=1;self.problem="new"+str(self.problem_seq);return self.send("problem_open")
    def say(self,act="neutral",*,signals=None,c="unknown",ref=None,review=True,feedback=None,check="ok",floor="teacher_turn",text="我们先看这一行。",**kw):
        dr="d"+str(self.seq+1);p=dict(decision_ref=dr,act=act,signals=signals or [],correctness=c,evidence_ref=ref)
        if review:
            p["review"]=dict(review_ref="r"+str(self.seq+1),for_decision=dr,floor=floor,need="ordinary",scope="clear",move=TEACHING_MOVES.get(act,"plain_statement"),content_check=check,tone_request="normal",**kw)
            if feedback:p["review"]["support"]=feedback
        p["presentation"]=dict(for_decision=dr,content_ref="c"+str(self.seq+1),content_sha256=hashlib.sha256(text.encode()).hexdigest(),approval_source="ordinary_host_approved" if act=="neutral" and not review else "deepseek_approved")
        r=self.send("decision",**p);return r
    def affirm(self,ref="step1",**kw):return self.say("affirm_step",signals=["independent_step"],c="correct",ref=ref,**kw)
    def neutral(self):return self.say(review=False)
    def pref(self,**updates):return self.send("preference",preference_ref="pf"+str(self.seq+1),feedback_seq=self.seq+1,updates=updates)
def sample(name,fn):
    f=Flow(name)
    try:
        expected=fn(f)
        passed=all(expected.values())
        results.append(dict(label=name,pass_=passed,criteria=expected,trace=f.trace))
    except Exception as e:
        results.append(dict(label=name,pass_=False,error=type(e).__name__+":"+str(e),trace=f.trace))
def allowed(o,mode=None):
    return o["action"]=="style_hint_only" and (mode is None or o["mode"]==mode) and o["expression_advice"]["playback_authorization"] is False and o["expression_advice"]["rewrite_requires_deepseek_confirmation"] is True and o["expression_advice"]["automatic_retry"] is False
def restrained(o):
    return allowed(o,"neutral") and o["expression_advice"]["feedback"]=="factual_restraint"
def silence(o):return o["action"]=="hold" and o["prosody_hint"] is None
def neutral_base(o):return allowed(o,"neutral") and o["prosody_hint"]["delivery"]==BASE
# Each scenario is independently bound to a synthetic host.
def hold_reset(f,floor):
    live=f.affirm();f.next();h=f.say("neutral",floor=floor);f.next();n=f.neutral()
    return {"initial_verified":allowed(live,"specific_recognition"),"hold":silence(h),"neutral_after":neutral_base(n)}
sample("released-floor-active",lambda f:hold_reset(f,"student_active"))
sample("released-floor-unknown",lambda f:hold_reset(f,"unknown"))
def teacher_wait(f):
    a=f.say("rephrase");f.next();h=f.say("wait");f.next();n=f.neutral()
    return {"initial_patient":allowed(a,"patient"),"wait":silence(h),"fresh_neutral":neutral_base(n)}
sample("teacher-single-wait",teacher_wait)
def explicit_wait(f):
    a=f.affirm();h=f.send("request_wait");f.next();still=f.neutral();f.next();r=f.send("resume");n=f.neutral()
    return {"old_hold":silence(h),"new_still_holds":silence(still),"explicit_resume":r["reason"]=="explicit_resume","reset":neutral_base(n)}
sample("explicit-wait-cross-turn",explicit_wait)
def repeat(f):
    a=f.affirm("verified-step",text="这一步确实对。");f.next();b=f.affirm("verified-step",text="这一步确实对。");f.next();c=f.affirm("verified-step",text="这一步确实对。");f.next();d=f.affirm("another-verified-step")
    return {"first":allowed(a,"specific_recognition"),"repeat_b":restrained(b),"repeat_c":restrained(c),"distinct":allowed(d,"specific_recognition"),"same_bytes":a["binding"]["content_sha256"]==b["binding"]["content_sha256"]==c["binding"]["content_sha256"]}
sample("repeat-same-evidence",repeat)
def nonadjacent(f):
    a=f.affirm("r1");f.next();b=f.say("rephrase");f.next();c=f.affirm("r1")
    return {"first":allowed(a,"specific_recognition"),"middle_patient":allowed(b,"patient"),"repeat_not_fresh":restrained(c)}
sample("repeat-separated-by-patience",nonadjacent)
def new_topic(f):
    a=f.affirm("r1");f.topic();b=f.affirm("r1")
    return {"first":allowed(a,"specific_recognition"),"new_scope":allowed(b,"specific_recognition"),"same_fresh_delivery":a["prosody_hint"]==b["prosody_hint"]}
sample("same-ref-new-topic",new_topic)
def invalid(f):
    a=f.say("affirm_step",signals=["independent_step"],c="unknown",ref="r1");f.next();b=f.affirm("r1")
    return {"invalid_rejected":silence(a),"later_verified":allowed(b,"specific_recognition")}
sample("unverified-not-consumed",invalid)
def same_turn(f):
    a=f.affirm("r1");b=f.affirm("r2");f.next();c=f.affirm("r2")
    return {"first":allowed(a,"specific_recognition"),"duplicate":b["action"]=="ignore","valid_new_evidence":allowed(c,"specific_recognition")}
sample("same-turn-does-not-consume-ref",same_turn)
def bad_check(f):
    a=f.affirm("r1",check="pressure");f.next();b=f.affirm("r1")
    return {"bad_rejected":silence(a),"valid_new_evidence":allowed(b,"specific_recognition")}
sample("review-rejected-not-consumed",bad_check)
def preferences(f):
    f.pref(pace="slower",phrasing="direct",praise="restrained")
    a=f.affirm("r");f.next();b=f.affirm("r");f.next();f.pref(tone="plain");c=f.affirm("new")
    return {"initial_approved":allowed(a),"repeat":restrained(b),"direct":b["expression_advice"]["wording"]=="concise_direct","slower":b["prosody_hint"]["pace"]=="slightly_slower","plain":c["mode"]=="neutral" and c["prosody_hint"]["delivery"]==BASE}
sample("explicit-preferences-retained",preferences)
def reset_cancel(f):
    a=f.affirm();c=f.send("cancel");f.next();b=f.neutral()
    return {"initial":allowed(a),"retired":c["action"]=="retire","next_neutral":neutral_base(b)}
sample("cancel-resets-voice",reset_cancel)
def reviewed_error(f):
    def support(n):return dict(observation="repeated_error_verified",strategy="diagnose_one_blocker",challenge_permission="none",prerequisites="not_applicable",observation_ref="err"+str(n),permission_ref=None)
    a=f.say("correct_step",c="incorrect",ref="err1",feedback=support(1));f.next();b=f.say("correct_step",c="incorrect",ref="err1",feedback=support(2));f.next();c=f.say("correct_step",c="unknown",ref="err1",feedback=support(3))
    return {"reviewed_correction":allowed(a,"careful_correction"),"repeat_locate":allowed(b,"careful_correction") and b["reason"]=="locate_one_blocker","unverified_hold":silence(c)}
sample("repeated-error-no-false-praise",reviewed_error)
def teacher_revision(f):
    a=f.affirm();f.next();b=f.say("revise_teacher",signals=["teacher_error_verified"],ref="old-math");f.next();c=f.neutral()
    return {"recognition":allowed(a,"specific_recognition"),"own_mistake":allowed(b,"own_mistake"),"ordinary":allowed(c,"neutral")}
sample("teacher-revision-not-praise",teacher_revision)
def direct_no_metadata(f):
    checks=[]
    for _ in range(5):
        checks.append(allowed(f.neutral(),"neutral"));f.next()
    return {"all_ordinary":all(checks)}
sample("streaming-ordinary-no-new-review",direct_no_metadata)
def transition(f):
    steps=[("rephrase",{},"patient"),("affirm_step",{"signals":["independent_step"],"c":"correct","ref":"a"},"specific_recognition"),("correct_step",{"c":"incorrect","ref":"b"},"careful_correction"),("ask_method",{},"curiosity"),("neutral",{},"neutral")]
    checks=[]
    for act,kw,mode in steps:
        previous=dict(f.g.state);o=f.say(act,**kw);now=dict(f.g.state)
        targets=dict(warmth=STYLES[mode][0],energy=STYLES[mode][1])
        checks.append(allowed(o,mode) and all(min(previous[k],targets[k])-1e-10<=now[k]<=max(previous[k],targets[k])+1e-10 for k in previous));f.next()
    return {"all_continuous":all(checks)}
sample("patient-confirm-correction-neutral",transition)
def bounded(f):
    modes=[]
    for i in range(34):
        modes.append(f.affirm("e"+str(i))["mode"]);f.next()
    prior=f.affirm("e0");f.next();again=f.affirm("e0")
    return {"fresh_distinct":all(x=="specific_recognition" for x in modes),"aged_ref_new_hint":allowed(prior,"specific_recognition"),"recent_ref_limited":restrained(again)}
sample("bounded-recognition-window",bounded)
# No fixed probability targets, all controls/cases held constant.
assert all(x["pass_"] for x in results),[(x["label"],x.get("criteria",x.get("error"))) for x in results if not x["pass_"]]
print(json.dumps(dict(module_version=VERSION,real_api_calls=0,passed=len(results),total=len(results),criteria=[dict(label=x["label"],criteria=x["criteria"]) for x in results]),ensure_ascii=False,indent=2))
