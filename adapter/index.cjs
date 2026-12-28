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
const VERSION = "0.1.4-rc.1";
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
function validPresentation(p,e) {
 return keys(p,["for_decision","content_ref","content_sha256","approval_source"])&&
   ident(p.for_decision)&&p.for_decision===e.decision_ref&&ident(p.content_ref)&&
   digest(p.content_sha256)&&SOURCES.has(p.approval_source)&&
   (p.approval_source!=="ordinary_host_approved"||e.act==="neutral");
}
function validOutput(o,e) {
  if(!o||typeof o!=="object")return false;
  const enhanced=e.kind==="decision" && !!e.presentation && o.binding!==null && (o.action==="hold"||o.action==="style_hint_only");
  const wanted=["version","action","mode","reason","binding","prosody_hint"];
  if(enhanced)wanted.push("expression_advice");
  if (!keys(o,wanted) || o.version!==VERSION || !ACTION.has(o.action) || typeof o.reason!=="string")return false;
  if(o.binding!==null) {
    const bound=e.kind==="decision"?[...scope,"decision_ref"]:scope;
    if(enhanced)bound.push(...PRESENTATION);
    if(!keys(o.binding,bound)||!scope.every(k=>o.binding[k]===e[k]))return false;
    if(e.kind==="decision"&&o.binding.decision_ref!==e.decision_ref)return false;
    if(enhanced&&(!validPresentation(e.presentation,e)||!PRESENTATION.every(k=>o.binding[k]===e.presentation[k])))return false;
  }else if(o.action!=="ignore")return false;
  if(o.action==="style_hint_only"){
    const h=o.prosody_hint;
    if(!MODES.has(o.mode)||!keys(h,["pace","emphasis","pause","delivery"])||!keys(h.delivery,["warmth","energy"])||!PACE.has(h.pace)||!EMPHASIS.has(h.emphasis)||!PAUSE.has(h.pause))return false;
    if(!["warmth","energy"].every(k=>Number.isFinite(h.delivery[k])&&h.delivery[k]>=0&&h.delivery[k]<=1))return false;
  }else if(o.prosody_hint!==null||(o.action==="hold"?o.mode!=="silence":o.mode!==null))return false;
  if(enhanced){
    const a=o.expression_advice;
    if(!keys(a,["route","wording","feedback","tone","rewrite_requires_deepseek_confirmation","automatic_retry","playback_authorization"])||
      a.rewrite_requires_deepseek_confirmation!==true||a.automatic_retry!==false||a.playback_authorization!==false)return false;
    if(o.action==="style_hint_only"){
      if(a.route!=="same_approved_content"||!["natural_spoken","concise_direct"].includes(a.wording)||!["specific_if_verified","factual_restraint"].includes(a.feedback)||!["default","plain","light"].includes(a.tone))return false;
    }else if(a.route!==(WAIT_REASONS.has(o.reason)?"respect_wait":"host_review")||a.wording!==null||a.feedback!==null||a.tone!==null)return false;
  }
  return true;
}
// A positive result means bytes and identifiers match. It grants NO playback,
// teaching or board permission; the host must independently check its live gate.
function matchesReviewedContent(result,event,exactText) {
  try {
    if(!result||result.status!=="ok"||!event||!event.presentation)return false;
    const o=result.advice;
    return validOutput(o,event)&&o.action==="style_hint_only"&&o.expression_advice.route==="same_approved_content"&&
      o.binding.content_sha256===contentDigest(exactText);
  } catch{return false;}
}
function adviceRoute(result) {
  if(!result||result.status!=="ok"||!result.advice)return "advisor_unavailable";
  const o=result.advice;
  if(o.expression_advice)return o.expression_advice.route;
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
    this.failed=reason;
    const p=this.pending;this.pending=null;
    if(p){clearTimeout(p.timer);p.resolve(unavailable(reason));}
    // No auto-restart: host must open a new connection epoch if it chooses.
    try{this.child.kill("SIGKILL");}catch{}
  }
  _line(line) {
    if(this.failed)return;
    const p=this.pending;
    if(!p){this._fail("unexpected_worker_response");return;}
    let o;
    try{o=JSON.parse(line);}catch{this._fail("malformed_worker_response");return;}
    if(!validOutput(o,p.event)){this._fail("worker_response_binding_or_shape");return;}
    this.pending=null;clearTimeout(p.timer);p.resolve({status:"ok",advice:o});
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
    this.queue++;
    const result=this.chain.then(()=>this._send(e,body));
    this.chain=result.then(()=>{this.queue--;},()=>{this.queue--;this._fail("adapter_internal_error");});
    return result.catch(()=>{this._fail("adapter_internal_error");return unavailable(this.failed);});
  }
  _send(event,body) {
    if(this.failed)return Promise.resolve(unavailable(this.failed));
    return new Promise(resolve=>{
      const timer=setTimeout(()=>this._fail("worker_timeout"),this.timeoutMs);
      this.pending={event,resolve,timer};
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
module.exports={TeacherExpressionAdapter,VERSION,bindApprovedContent,matchesReviewedContent,adviceRoute};
