"use strict";
/*
 * Node standard-library JSONL adapter for local teacher_expression.
 * This is not the host's approval gate, TTS or MOSS driver.
 * The trusted classroom owner must stop playback independently on wait/cancel,
 * bind reviewed text before final send, and discard invalid/stale advice.
 */
const { spawn } = require("node:child_process");
const { createInterface } = require("node:readline");
const path = require("node:path");
const VERSION = "0.1.5-rc.1";
const {createHash}=require("node:crypto");
const ID = /^[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}$/;
const ACTION = new Set(["ignore","hold","retire","style_hint_only"]);
const MODES = new Set(["neutral","curiosity","discovery_pause","specific_recognition","patient","careful_correction","own_mistake","gentle_humor"]);
const scope = ["session","epoch","problem","problem_seq","turn","seq"];
const PACE = new Set(["natural","measured","slightly_slower"]);
const EMPHASIS = new Set(["none","question_focus","contrast","verified_step","one_step","verified_difference","teacher_revision","analogy"]);
const PAUSE = new Set(["natural","after_question","before_key_relation","between_clauses","brief"]);
const keys = (x,want) => x && typeof x==="object" && !Array.isArray(x) &&
  Object.keys(x).length===want.length && want.every(k=>Object.hasOwn(x,k));
const ident = x => typeof x==="string" && ID.test(x) && !x.includes(String.fromCharCode(13)) && !x.includes(String.fromCharCode(10));
const safeInt = n => Number.isSafeInteger(n) && n > 0;
function unavailable(reason) {return {status:"unavailable",reason,advice:null};}
const PRESENTATION = ["content_ref","content_sha256","approval_source"];
const SOURCES=new Set(["deepseek_approved","ordinary_host_approved"]);
const digest=x=>typeof x==="string" && /^[a-f0-9]{64}$/.test(x) && x.length===64;
const WAIT_REASONS=new Set(["learner_turn","learner_floor_not_released","explicit_self_try","late_current_self_try"]);
function contentDigest(text) {
  if(typeof text!=="string" || Buffer.from(text,"utf8").toString("utf8")!==text)throw new TypeError("invalid exact UTF-8 content");
  return createHash("sha256").update(text,"utf8").digest("hex");
}
// Accept an already-approved text from the trusted host; return only identity.
// The returned event carries no newly generated or modified text.
function bindApprovedContent(event,approvedText,contentRef,approvalSource="deepseek_approved") {
  if(!event || event.kind!=="decision" || !ident(event.decision_ref)||!ident(contentRef)||!SOURCES.has(approvalSource)||
    (approvalSource==="ordinary_host_approved"&&event.act!=="neutral"))throw new TypeError("invalid content binding");
  return {...event,presentation:{for_decision:event.decision_ref,content_ref:contentRef,content_sha256:contentDigest(approvedText),approval_source:approvalSource}};
}
const SEGMENT_ITEM=["segment_id","segment_index","segment_sha256","segment_role"];
const SEGMENT_PARENT=["decision_ref","content_ref","content_sha256","approval_source","plan_ref"];
const SEGMENT_ROLES=new Set(["plain","key_relation","question"]);
const BASE_SCOPE=scope.filter(k=>k!=="seq");
function validItem(p){return keys(p,SEGMENT_ITEM)&&ident(p.segment_id)&&safeInt(p.segment_index)&&p.segment_index<=32&&digest(p.segment_sha256)&&SEGMENT_ROLES.has(p.segment_role);}
function validPlan(p){return keys(p,["plan_ref","segments"])&&ident(p.plan_ref)&&Array.isArray(p.segments)&&p.segments.length>=1&&p.segments.length<=32&&p.segments.every((s,i)=>validItem(s)&&s.segment_index===i+1)&&new Set(p.segments.map(s=>s.segment_id)).size===p.segments.length;}
function validPresentation(p,e) {
 const hasPlan=p&&Object.hasOwn(p,"plan");
 return keys(p,["for_decision","content_ref","content_sha256","approval_source",...(hasPlan?["plan"]:[])])&&
   ident(p.for_decision)&&p.for_decision===e.decision_ref&&ident(p.content_ref)&&
   digest(p.content_sha256)&&SOURCES.has(p.approval_source)&&
   (p.approval_source!=="ordinary_host_approved"||e.act==="neutral")&&(!hasPlan||validPlan(p.plan));
}
// Parts are already chosen and approved by the host. Concatenation here ONLY checks
// exact byte equality; no generated/preserved text is returned to the advisor.
function bindApprovedSegments(event,approvedFullText,contentRef,planRef,parts,source="deepseek_approved"){
 if(!ident(planRef)||!Array.isArray(parts)||parts.length<1||parts.length>32||
   !parts.every(x=>keys(x,["segment_id","segment_role","text"])&&ident(x.segment_id)&&SEGMENT_ROLES.has(x.segment_role)&&typeof x.text==="string"&&x.text.length>0)||
   new Set(parts.map(x=>x.segment_id)).size!==parts.length)throw new TypeError("invalid approved segment list");
 parts.forEach(x=>contentDigest(x.text)); // Reject malformed UTF-8 even at segment boundaries.
 if(parts.map(x=>x.text).join("")!==approvedFullText)throw new TypeError("approved segments do not exactly cover approved full text");
 const bound=bindApprovedContent(event,approvedFullText,contentRef,source);
 bound.presentation.plan={plan_ref:planRef,segments:parts.map((x,i)=>({segment_id:x.segment_id,segment_role:x.segment_role,segment_index:i+1,segment_sha256:contentDigest(x.text)}))};
 return bound;
}
function makeSegmentRequest(parent,seq,index){
 if(!parent||!validPresentation(parent.presentation,parent)||!parent.presentation.plan||!safeInt(seq)||
    !safeInt(index)||index>parent.presentation.plan.segments.length)throw new TypeError("invalid segment identity");
 const p=parent.presentation,b={};
 for(const k of BASE_SCOPE)b[k]=parent[k];
 return {...b,kind:"segment",seq,decision_ref:parent.decision_ref,content_ref:p.content_ref,content_sha256:p.content_sha256,approval_source:p.approval_source,plan_ref:p.plan.plan_ref,...p.plan.segments[index-1]};
}
function validSegmentRequest(e){
 return ident(e.decision_ref)&&ident(e.content_ref)&&digest(e.content_sha256)&&SOURCES.has(e.approval_source)&&ident(e.plan_ref)&&validItem(Object.fromEntries(SEGMENT_ITEM.map(k=>[k,e[k]])));
}
function validOutput(o,e) {
 if(!o||typeof o!=="object")return false;
 const ack=e.kind==="decision"&&!!e.presentation&&o.reason==="segment_plan_bound";
 const segmented=e.kind==="segment"&&o.action==="style_hint_only";
 const enhanced=e.kind==="decision"&&!!e.presentation&&o.binding!==null&&(o.action==="hold"||o.action==="style_hint_only");
 const wanted=["version","action","mode","reason","binding","prosody_hint"];
 if(enhanced||segmented)wanted.push("expression_advice");
 if(!keys(o,wanted)||o.version!==VERSION||!ACTION.has(o.action)||typeof o.reason!=="string")return false;
 if(o.binding!==null){
  const bound=e.kind==="decision"?[...scope,"decision_ref"]:[...scope];
  if(enhanced||ack)bound.push(...PRESENTATION);
  if(ack)bound.push("plan_ref","segment_count");
  if(segmented)bound.push(...SEGMENT_PARENT,...SEGMENT_ITEM);
  if(!keys(o.binding,bound)||!scope.every(k=>o.binding[k]===e[k]))return false;
  if(e.kind==="decision"&&o.binding.decision_ref!==e.decision_ref)return false;
  if((enhanced||ack)&&(!validPresentation(e.presentation,e)||!PRESENTATION.every(k=>o.binding[k]===e.presentation[k])))return false;
  if(ack&&(!e.presentation.plan||o.action!=="ignore"||o.binding.plan_ref!==e.presentation.plan.plan_ref||o.binding.segment_count!==e.presentation.plan.segments.length))return false;
  if(segmented&&(!validSegmentRequest(e)||![...SEGMENT_PARENT,...SEGMENT_ITEM].every(k=>o.binding[k]===e[k])))return false;
 }else if(o.action!=="ignore"||ack||segmented)return false;
 if(o.action==="style_hint_only"){
  // A segmented parent never gets a whole-content style hint.
  if(e.kind==="decision"&&e.presentation?.plan)return false;
  const h=o.prosody_hint;
  if(!MODES.has(o.mode)||!keys(h,["pace","emphasis","pause","delivery"])||!keys(h.delivery,["warmth","energy"])||!PACE.has(h.pace)||!EMPHASIS.has(h.emphasis)||!PAUSE.has(h.pause))return false;
  if(!["warmth","energy"].every(k=>Number.isFinite(h.delivery[k])&&h.delivery[k]>=0&&h.delivery[k]<=1))return false;
 }else if(o.prosody_hint!==null||(o.action==="hold"?o.mode!=="silence":o.mode!==null))return false;
 if(enhanced||segmented){
  const a=o.expression_advice;
  if(!keys(a,["route","wording","feedback","tone","rewrite_requires_deepseek_confirmation","automatic_retry","playback_authorization"])||
    a.rewrite_requires_deepseek_confirmation!==true||a.automatic_retry!==false||a.playback_authorization!==false)return false;
  if(o.action==="style_hint_only"){
   if(a.route!==(segmented?"same_approved_segment":"same_approved_content")||!["natural_spoken","concise_direct"].includes(a.wording)||!["specific_if_verified","factual_restraint"].includes(a.feedback)||!["default","plain","light"].includes(a.tone))return false;
  }else if(a.route!==(WAIT_REASONS.has(o.reason)?"respect_wait":"host_review")||a.wording!==null||a.feedback!==null||a.tone!==null)return false;
 }
 return true;
}
// Identity checks are never playback authorization.
function matchesReviewedContent(result,event,exactText) {
 try {
  if(!result||result.status!=="ok"||!event||!event.presentation||event.presentation.plan)return false;
  const o=result.advice;
  return validOutput(o,event)&&o.action==="style_hint_only"&&o.expression_advice.route==="same_approved_content"&&o.binding.content_sha256===contentDigest(exactText);
 }catch{return false;}
}
function matchesReviewedSegment(result,event,exactText){
 try{
  if(!result||result.status!=="ok"||!event||event.kind!=="segment")return false;
  const o=result.advice;
  return validOutput(o,event)&&o.action==="style_hint_only"&&o.expression_advice.route==="same_approved_segment"&&o.binding.segment_sha256===contentDigest(exactText);
 }catch{return false;}
}
function adviceRoute(result){
 if(!result||result.status!=="ok"||!result.advice)return "advisor_unavailable";
 const o=result.advice;
 if(o.expression_advice)return o.expression_advice.route;
 if(o.reason==="segment_plan_bound")return "segment_plan_bound";
 if(o.action==="hold")return WAIT_REASONS.has(o.reason)?"respect_wait":"host_review";
 if(o.action==="style_hint_only")return "legacy_style_only";
 return o.action==="retire"?"retire":"discard";
}
class TeacherExpressionAdapter {
  constructor({session,epoch,python="python3",requireReview=true,timeoutMs=1500,maxQueue=8}={}) {
    if(!ident(session)||!safeInt(epoch)||typeof python!=="string"||!python||
      typeof requireReview!=="boolean"||!safeInt(timeoutMs)||timeoutMs>30000||!safeInt(maxQueue)||maxQueue>64)throw new TypeError("invalid adapter configuration");
    this.session=session;this.epoch=epoch;this.timeoutMs=timeoutMs;this.maxQueue=maxQueue;
    this.queue=0;this.failed=null;this.pending=null;this.chain=Promise.resolve();
    this.segmentGeneration=0;this.currentSegment=null;this.observedScope=null;this.boundSegmentPlan=null;this.lastBoundSeq=0;
    const args=["-B","-u","-m","teacher_expression",session,String(epoch)];
    if(requireReview)args.push("--require-review");
    this.child=spawn(python,args,{cwd:path.resolve(__dirname,".."),shell:false,stdio:["pipe","pipe","pipe"],windowsHide:true});
    this.child.stderr.resume(); // Drain, never echo or collect raw inputs.
    this.closedPromise=new Promise(resolve=>this.child.once("close",()=>resolve()));
    this.child.on("error",()=>this._fail("worker_start_or_io_error"));
    this.child.stdin.on("error",()=>this._fail("worker_io_error"));
    this.child.once("exit",()=>this._fail("worker_disconnected"));
    this.reader=createInterface({input:this.child.stdout,crlfDelay:Infinity});
    this.reader.on("line",line=>this._line(line));
    this.reader.on("error",()=>this._fail("worker_io_error"));
  }
  _fail(reason) {
    if(this.failed)return;
    this.failed=reason;this.currentSegment=null;this.boundSegmentPlan=null;this.segmentGeneration++;
    const p=this.pending;this.pending=null;
    if(p){clearTimeout(p.timer);p.resolve(unavailable(reason));}
    // No auto-restart: host must open a new connection epoch if it chooses.
    try{this.child.kill("SIGKILL");}catch{}
  }
  _touch(event){
    // Only the precise NEXT segment of the current observed plan displaces a
    // current cached segment. Old/wrong requests cannot poison a newer hint.
    // The core is still authoritative. Urgent host control clears immediately.
    const b=this.observedScope;
    const same=!b||BASE_SCOPE.every(k=>b[k]===event[k]);
    if(event.kind==="segment"){
      const p=this.boundSegmentPlan;
      if(same&&p&&event.seq>this.lastBoundSeq&&validSegmentRequest(event)&&
         SEGMENT_PARENT.every(k=>p.parent[k]===event[k])&&
         p.next<=p.items.length&&SEGMENT_ITEM.every(k=>p.items[p.next-1][k]===event[k])){
        this.currentSegment=null;this.segmentGeneration++;
      }
      return this.segmentGeneration;
    }
    const nextProblem=b&&event.kind==="problem_open"&&event.problem_seq>b.problem_seq;
    const nextTurn=b&&event.kind==="turn_open"&&event.problem===b.problem&&event.problem_seq===b.problem_seq&&event.turn>b.turn;
    const urgent=same&&["request_wait","cancel","close"].includes(event.kind);
    const fresh=same&&event.seq>this.lastBoundSeq&&["decision","resume","problem_open","turn_open"].includes(event.kind);
    if(urgent||fresh||nextProblem||nextTurn){this.currentSegment=null;this.boundSegmentPlan=null;this.segmentGeneration++;}
    return this.segmentGeneration;
  }
  matchesCurrentSegmentAdvice(result,event,exactText){
    return !this.failed&&this.currentSegment!==null&&!!result&&JSON.stringify(result.advice)===this.currentSegment&&matchesReviewedSegment(result,event,exactText);
  }
  _line(line) {
    if(this.failed)return;
    const p=this.pending;
    if(!p){this._fail("unexpected_worker_response");return;}
    let o;
    try{o=JSON.parse(line);}catch{this._fail("malformed_worker_response");return;}
    if(!validOutput(o,p.event)){this._fail("worker_response_binding_or_shape");return;}
    this.pending=null;clearTimeout(p.timer);
    if(o.binding)this.lastBoundSeq=Math.max(this.lastBoundSeq,o.binding.seq);
    if(o.reason==="scope_bound"&&o.binding)this.observedScope=Object.fromEntries(BASE_SCOPE.map(k=>[k,o.binding[k]]));
    if(o.reason==="session_preference_updated"){this.currentSegment=null;this.boundSegmentPlan=null;this.segmentGeneration++;}
    if(o.reason==="segment_plan_bound"&&p.ticket===this.segmentGeneration){
      this.boundSegmentPlan={parent:Object.fromEntries(SEGMENT_PARENT.map(k=>[k,o.binding[k]])),items:p.event.presentation.plan.segments,next:1};
    }
    if(p.event.kind==="segment"&&o.action==="style_hint_only"){
      if(p.ticket!==this.segmentGeneration){p.resolve(unavailable("superseded_segment_advice"));return;}
      this.currentSegment=JSON.stringify(o);
      if(this.boundSegmentPlan&&SEGMENT_PARENT.every(k=>this.boundSegmentPlan.parent[k]===o.binding[k])){
        this.boundSegmentPlan.next=o.binding.segment_index+1;
        if(this.boundSegmentPlan.next>this.boundSegmentPlan.items.length)this.boundSegmentPlan=null;
      }
    }
    p.resolve({status:"ok",advice:o});
  }
  submit(event) {
    if(this.failed)return Promise.resolve(unavailable(this.failed));
    // Snapshot inputs before queuing to prevent caller mutation of identities mid-flight.
    let body,e;
    try {
      if(!event||event.session!==this.session||event.epoch!==this.epoch||
        !ident(event.problem)||
        !["problem_seq","turn","seq"].every(k=>safeInt(event[k])))return Promise.resolve(unavailable("adapter_input_binding"));
      body=JSON.stringify(event);
      if(typeof body!=="string"||Buffer.byteLength(body,"utf8")>8000)return Promise.resolve(unavailable("adapter_input_size"));
      e=JSON.parse(body);
      if(e.session!==this.session||e.epoch!==this.epoch||!scope.every(k=>e[k]===event[k]))return Promise.resolve(unavailable("adapter_input_binding"));
    } catch{return Promise.resolve(unavailable("adapter_input_format"));}
    if(this.queue>=this.maxQueue){this._fail("adapter_queue_limit");return Promise.resolve(unavailable(this.failed));}
    const ticket=this._touch(e);
    this.queue++;
    const result=this.chain.then(()=>this._send(e,body,ticket));
    this.chain=result.then(()=>{this.queue--;},()=>{this.queue--;this._fail("adapter_internal_error");});
    return result.catch(()=>{this._fail("adapter_internal_error");return unavailable(this.failed);});
  }
  _send(event,body,ticket) {
    if(this.failed)return Promise.resolve(unavailable(this.failed));
    return new Promise(resolve=>{
      const timer=setTimeout(()=>this._fail("worker_timeout"),this.timeoutMs);
      this.pending={event,resolve,timer,ticket};
      this.child.stdin.write(body+"\n",err=>{if(err)this._fail("worker_io_error");});
    });
  }
  async shutdown() {
    // The host first submits a normal close lifecycle event if appropriate.
    if(!this.failed && !this.pending && this.queue===0){
      this.failed="adapter_closed";
      try{this.child.stdin.end();}catch{}
    }else if(!this.failed)this._fail("adapter_closed");
    let timer;
    try{await Promise.race([this.closedPromise,new Promise(resolve=>{timer=setTimeout(()=>{try{this.child.kill("SIGKILL");}catch{};resolve();},1000);})]);}
    finally{if(timer)clearTimeout(timer);this.reader.close();}
  }
}
module.exports={TeacherExpressionAdapter,VERSION,bindApprovedContent,bindApprovedSegments,makeSegmentRequest,matchesReviewedContent,matchesReviewedSegment,adviceRoute};
