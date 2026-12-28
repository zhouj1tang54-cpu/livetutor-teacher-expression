"use strict";
const assert=require("node:assert/strict");
const {TeacherExpressionAdapter,bindApprovedContent,matchesReviewedContent,adviceRoute}=require("./index.cjs");
const PY=process.env.PYTHON||"python3";
const TEXT="把等式两边同时减去3。";
function ctx(session="p-synth",epoch=1){return {session,epoch,problem:"p",problem_seq:1,turn:1};}
function event(b,kind,seq,kw={}){return {...b,seq,kind,...kw};}
function pref(b,seq,updates){return event(b,"preference",seq,{preference_ref:"p"+seq,updates});}
function candidate(b,n,act="rephrase",review={}) {
 let x=event(b,"decision",n,{act,signals:[],correctness:"unknown",evidence_ref:null,decision_ref:"d"+n});
 if(act!=="neutral"||Object.keys(review).length)x.review={for_decision:x.decision_ref,review_ref:"r"+n,floor:"teacher_turn",scope:"clear",need:"ordinary",move:act==="rephrase"?"one_step_explanation":"plain_statement",content_check:"ok",tone_request:"normal",...review};
 return bindApprovedContent(x,TEXT,"same-factual-content",act==="neutral"?"ordinary_host_approved":"deepseek_approved");
}
async function good(a,e,act,mode,route){
 const o=await a.submit(e);assert.equal(o.status,"ok");assert.equal(o.advice.action,act);
 if(mode)assert.equal(o.advice.mode,mode);
 if(route)assert.equal(adviceRoute(o),route);
 return o;
}
async function main(){
 const report=[];const a=new TeacherExpressionAdapter({session:"p-synth",epoch:1,python:PY});
 try{
  let b=ctx();
  await good(a,event(b,"problem_open",1),"ignore");
  const x=candidate(b,2);const x1=await good(a,x,"style_hint_only","patient","same_approved_content");
  assert(matchesReviewedContent(x1,x,TEXT));assert(!matchesReviewedContent(x1,x,"把等式两边同时加上3。"));assert(!matchesReviewedContent(x1,x,TEXT+" "));
  assert(!matchesReviewedContent(x1,{...x,presentation:{...x.presentation,for_decision:"alien"}},TEXT));
  assert(!matchesReviewedContent(x1,x,"\ud800"));assert.throws(()=>bindApprovedContent(x,"\ud800","bad"));
  b={...b,turn:2};await good(a,event(b,"turn_open",3),"ignore");
  await good(a,pref(b,4,{pace:"slower",phrasing:"direct",praise:"restrained"}),"ignore");
  const y=candidate(b,5);const y1=await good(a,y,"style_hint_only","patient","same_approved_content");
  assert.equal(y1.advice.binding.content_sha256,x1.advice.binding.content_sha256);assert(matchesReviewedContent(y1,y,TEXT));
  assert.equal(y1.advice.expression_advice.wording,"concise_direct");assert.equal(y1.advice.expression_advice.feedback,"factual_restraint");
  const oldwrong={...y,presentation:{...y.presentation,content_ref:"different-ref"}};assert(!matchesReviewedContent(y1,oldwrong,TEXT));assert(!matchesReviewedContent(x1,y,TEXT));
  b={...b,turn:3};await good(a,event(b,"turn_open",6),"ignore");await good(a,pref(b,7,{tone:"plain"}),"ignore");
  const z=candidate(b,8);const z1=await good(a,z,"style_hint_only","neutral","same_approved_content");
  assert.equal(z1.advice.binding.content_sha256,x1.advice.binding.content_sha256);assert(matchesReviewedContent(z1,z,TEXT));assert.equal(z1.advice.expression_advice.tone,"plain");
  assert.equal(z1.advice.expression_advice.playback_authorization,false);
  report.push({check:"same approved content across three actual local advice styles; mismatched bytes/ref/decision blocked",mode_sequence:[x1.advice.mode,y1.advice.mode,z1.advice.mode]});
  b={...b,turn:4};await good(a,event(b,"turn_open",9),"ignore");
  const risk=candidate(b,10,"rephrase",{content_check:"pressure"});const blocked=await good(a,risk,"hold","silence","host_review");
  assert(!matchesReviewedContent(blocked,risk,TEXT));assert.equal(blocked.advice.expression_advice.automatic_retry,false);
  b={...b,turn:5};await good(a,event(b,"turn_open",11),"ignore");
  await good(a,event(b,"request_wait",12),"hold","silence","respect_wait");
  b={...b,turn:6};await good(a,event(b,"turn_open",13),"ignore");
  const waited=await good(a,candidate(b,14),"hold","silence","respect_wait");assert.equal(waited.advice.expression_advice.wording,null);
  report.push({check:"host re-review distinct from learner wait; neither authorizes playback"});
  // Kill actual worker. A new host-owned epoch explicitly starts from defaults.
  a.child.kill("SIGKILL");
  const lost=await a.submit(candidate(b,15));assert.equal(adviceRoute(lost),"advisor_unavailable");
  const revived=new TeacherExpressionAdapter({session:"p-synth",epoch:2,python:PY});
  try{
   const next=ctx("p-synth",2);await good(revived,event(next,"problem_open",1),"ignore");
   const re=candidate(next,2,"neutral");const ans=await good(revived,re,"style_hint_only","neutral","same_approved_content");
   assert.equal(ans.advice.prosody_hint.pace,"natural");assert.equal(ans.advice.expression_advice.wording,"natural_spoken");
   assert(!matchesReviewedContent(z1,re,TEXT));assert(matchesReviewedContent(ans,re,TEXT));
   await good(revived,event(next,"close",3),"retire");
  }finally{await revived.shutdown();}
  report.push({check:"real worker failure, explicit new connection epoch, preferences not carried over, old advice cannot match"});
 }finally{await a.shutdown();}
 console.log(JSON.stringify({status:"PASS",real_python_jsonl:true,real_API_calls:0,checks:report},null,2));
}
main().catch(e=>{console.error(e);process.exitCode=1;});
