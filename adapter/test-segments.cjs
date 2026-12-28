"use strict";
const assert=require("node:assert/strict");
const {TeacherExpressionAdapter,bindApprovedContent,bindApprovedSegments,makeSegmentRequest,matchesReviewedContent,matchesReviewedSegment,adviceRoute}=require("./index.cjs");
const PY=process.env.PYTHON||"python3";
const PARTS=[{segment_id:"s1",segment_role:"plain",text:"看这两行。"},
 {segment_id:"s2",segment_role:"key_relation",text:"两边同时减去3。"},
 {segment_id:"s3",segment_role:"question",text:"接下来你看到什么关系？"}];
const FULL=PARTS.map(x=>x.text).join("");
function base(session="synth",epoch=1){return {session,epoch,problem:"p",problem_seq:1,turn:1};}
function e(b,k,seq,kw={}){return {...b,kind:k,seq,...kw};}
function decision(b,n,review={}){
 const x=e(b,"decision",n,{act:"rephrase",signals:[],correctness:"unknown",evidence_ref:null,decision_ref:"d"+n});
 x.review={for_decision:x.decision_ref,review_ref:"r"+n,floor:"teacher_turn",scope:"clear",need:"ordinary",move:"one_step_explanation",content_check:"ok",tone_request:"normal",...review};return x;
}
async function send(a,x,action,reason){
 const o=await a.submit(x);assert.equal(o.status,"ok");assert.equal(o.advice.action,action);if(reason)assert.equal(o.advice.reason,reason);return o;
}
async function main(){
 const checks=[];
 const a=new TeacherExpressionAdapter({session:"synth",epoch:1,python:PY});
 try{
  let b=base();await send(a,e(b,"problem_open",1),"ignore");
  const raw=decision(b,2);
  assert.throws(()=>bindApprovedSegments(raw,FULL,"c","plan",[PARTS[1],PARTS[0],PARTS[2]]));
  assert.throws(()=>bindApprovedSegments(raw,FULL+" ","c","plan",PARTS));
  const parent=bindApprovedSegments(raw,FULL,"c","plan",PARTS);
  const ack=await send(a,parent,"ignore","segment_plan_bound");assert.equal(adviceRoute(ack),"segment_plan_bound");assert(!matchesReviewedContent(ack,parent,FULL));
  const q1=makeSegmentRequest(parent,3,1);const r1=await send(a,q1,"style_hint_only","approved_segment_hint");
  assert(matchesReviewedSegment(r1,q1,PARTS[0].text));assert(a.matchesCurrentSegmentAdvice(r1,q1,PARTS[0].text));assert(!matchesReviewedContent(r1,parent,FULL));
  const q2=makeSegmentRequest(parent,4,2);const t2=a.submit(q2);assert(!a.matchesCurrentSegmentAdvice(r1,q1,PARTS[0].text));const r2=await t2;
  assert.equal(r2.advice.action,"style_hint_only");assert.equal(r2.advice.prosody_hint.emphasis,"one_step");assert(matchesReviewedSegment(r2,q2,PARTS[1].text));assert(!matchesReviewedSegment(r1,q2,PARTS[1].text));
  const q3=makeSegmentRequest(parent,5,3);const r3=await send(a,q3,"style_hint_only");assert.equal(r3.advice.prosody_hint.pause,"after_question");assert(a.matchesCurrentSegmentAdvice(r3,q3,PARTS[2].text));
  await send(a,e(b,"cancel",6),"retire");assert(!a.matchesCurrentSegmentAdvice(r3,q3,PARTS[2].text));
  await send(a,makeSegmentRequest(parent,7,3),"ignore","no_active_segment_plan");
  checks.push("host-supplied exact segments, bound plan has no speech, independent segment cues, no cross-segment advice, cancel invalidates local cache");
  b={...b,turn:2};await send(a,e(b,"turn_open",8),"ignore");
  const unapproved=bindApprovedContent(decision(b,9,{content_check:"pressure"}),"不许慢。","bad","deepseek_approved");
  const hold=await send(a,unapproved,"hold","content_review_requires_replan");assert.equal(adviceRoute(hold),"host_review");
  // This is a fixture for an already-approved new host decision, not a model
  // call. The module never produces the replacement text and never auto retries.
  let reviewCalls=0;
  function approvedByHostFixture(next){
   reviewCalls++;return bindApprovedContent(decision(next,11),"我们先核对这一行。","approved-new","deepseek_approved");
  }
  b={...b,turn:3};await send(a,e(b,"turn_open",10),"ignore");
  const re=approvedByHostFixture(b);const res=await send(a,re,"style_hint_only");assert(matchesReviewedContent(res,re,"我们先核对这一行。"));assert(!matchesReviewedContent(res,unapproved,"不许慢。"));
  assert.equal(reviewCalls,1);
  await send(a,e(b,"request_wait",12),"hold");b={...b,turn:4};await send(a,e(b,"turn_open",13),"ignore");
  const now=bindApprovedContent(decision(b,14),"先不要讲。","wait","deepseek_approved");const waiting=await send(a,now,"hold");assert.equal(adviceRoute(waiting),"respect_wait");assert.equal(reviewCalls,1);
  await send(a,e(b,"cancel",15),"retire");assert.equal(reviewCalls,1);
  checks.push("actual host_review→host fixture decides/reapproves new text→new decision identity and valid advice; wait/cancel do not invoke re-review");
  b={...b,turn:5};await send(a,e(b,"turn_open",16),"ignore");await send(a,e(b,"resume",17),"ignore");
  const ordinary=bindApprovedContent(e(b,"decision",18,{act:"neutral",decision_ref:"d18",signals:[],correctness:"unknown",evidence_ref:null}),"好的。","ordinary","ordinary_host_approved");
  const oo=await send(a,ordinary,"style_hint_only");assert(matchesReviewedContent(oo,ordinary,"好的。"));assert.equal(reviewCalls,1);
  await send(a,e(b,"close",19),"retire");
  checks.push("ordinary already-authorised path, no new mandatory review");
 }finally{await a.shutdown();}
 if(process.platform!=="win32"){
  const b=new TeacherExpressionAdapter({session:"synth",epoch:1,python:PY});
  try{
   const c=base();await send(b,e(c,"problem_open",1),"ignore");const p=bindApprovedSegments(decision(c,2),FULL,"c","plan",PARTS);
   await send(b,p,"ignore");b.child.kill("SIGSTOP");
   const q=makeSegmentRequest(p,3,1);const pending=b.submit(q);const stop=b.submit(e(c,"cancel",4));
   b.child.kill("SIGCONT");
   const old=await pending;assert.equal(old.status,"unavailable");assert.equal(old.reason,"superseded_segment_advice");assert.equal((await stop).advice.action,"retire");assert(!b.matchesCurrentSegmentAdvice(old,q,PARTS[0].text));
   checks.push("actual paused child, late segment response suppressed immediately by queued current cancel");
  }finally{await b.shutdown();}
 }
 console.log(JSON.stringify({status:"PASS",actual_python_jsonl:true,real_api_calls:0,host_fixture_not_model:true,checks},null,2));
}
main().catch(x=>{console.error(x);process.exitCode=1});
