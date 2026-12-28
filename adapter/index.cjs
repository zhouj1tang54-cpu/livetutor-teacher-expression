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
const VERSION = "0.1.3-rc.1";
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
function validOutput(o,e) {
  if (!keys(o,["version","action","mode","reason","binding","prosody_hint"]) || o.version!==VERSION || !ACTION.has(o.action) || typeof o.reason!=="string") return false;
  if (o.binding!==null) {
    if (!keys(o.binding,e.kind==="decision"?[...scope,"decision_ref"]:scope) || !scope.every(k=>o.binding[k]===e[k]))return false;
    if (e.kind==="decision" && o.binding.decision_ref!==e.decision_ref)return false;
  } else if (o.action!=="ignore")return false;
  if(o.action==="style_hint_only") {
    const h=o.prosody_hint;
    if(!MODES.has(o.mode)||!keys(h,["pace","emphasis","pause","delivery"])||!keys(h.delivery,["warmth","energy"])||!PACE.has(h.pace)||!EMPHASIS.has(h.emphasis)||!PAUSE.has(h.pause))return false;
    if(!["warmth","energy"].every(k=>Number.isFinite(h.delivery[k])&&h.delivery[k]>=0&&h.delivery[k]<=1))return false;
  } else if (o.prosody_hint!==null || (o.action==="hold"?o.mode!=="silence":o.mode!==null))return false;
  return true;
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
module.exports={TeacherExpressionAdapter,VERSION};
