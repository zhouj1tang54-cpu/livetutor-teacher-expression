"use strict";
const assert=require("node:assert/strict");
const {TeacherExpressionAdapter,VERSION}=require("./index.cjs");
const PY=process.env.PYTHON||"python3";
function evt(kind,seq,turn=1,extra={}) {
 let x={session:"host-demo",epoch:1,problem:"P",problem_seq:1,turn,seq,kind};
 if(kind==="decision")Object.assign(x,{decision_ref:"d"+seq,act:"neutral",signals:[],correctness:"unknown",evidence_ref:null});
 return Object.assign(x,extra);
}
function review(x,opts={}) {
 x.review={review_ref:"rev"+x.seq,for_decision:x.decision_ref,floor:"teacher_turn",scope:"clear",need:"ordinary",move:"one_question",content_check:"ok",tone_request:"normal",...opts};return x;
}
async function ok(a,x,action,mode) {
 const o=await a.submit(x);assert.equal(o.status,"ok");assert.equal(o.advice.version,VERSION);assert.equal(o.advice.action,action);
 if(mode)assert.equal(o.advice.mode,mode);return o.advice;
}
async function main() {
 const results=[];
 const a=new TeacherExpressionAdapter({session:"host-demo",epoch:1,python:PY,requireReview:true});
 try {
  await ok(a,evt("problem_open",1),"ignore");
  await ok(a,evt("decision",2),"style_hint_only","neutral");
  await ok(a,evt("turn_open",3,2),"ignore");
  await ok(a,evt("decision",4,2,{act:"ask_method"}),"hold","silence");
  await ok(a,evt("turn_open",5,3),"ignore");
  const x=review(evt("decision",6,3,{act:"ask_method",evidence_ref:"verified-pre"}),
    {move:"optional_challenge",support:{observation:"none",observation_ref:null,strategy:"optional_challenge",challenge_permission:"invited",prerequisites:"verified",permission_ref:"inv-current"}});
  const z=await ok(a,x,"style_hint_only","curiosity");assert.equal(z.reason,"optional_invited_challenge");
  // In the real host playback must stop locally first; this just confirms advisor state.
  await ok(a,evt("request_wait",7,3),"hold","silence");
  await ok(a,evt("turn_open",8,4),"ignore");
  await ok(a,evt("decision",9,4),"hold","silence");
  await ok(a,evt("turn_open",10,5),"ignore");
  await ok(a,evt("resume",11,5),"ignore");
  await ok(a,evt("decision",12,5),"style_hint_only","neutral");
  await ok(a,evt("cancel",13,5),"retire");
  await ok(a,evt("decision",14,5),"ignore");
  await ok(a,evt("turn_open",15,6),"ignore");
  const invalid=await a.submit(evt("decision",16,6,{epoch:2}));assert.equal(invalid.status,"unavailable");assert.equal(invalid.advice,null);
  await ok(a,evt("decision",16,6),"style_hint_only","neutral");
  await ok(a,evt("close",17,6),"retire");
  results.push("real Python strict session, ordinary/reviewed challenge/wait/resume/cancel/stale/wrong epoch/close");
 } finally{await a.shutdown();}
 assert.equal((await a.submit(evt("decision",18,6))).status,"unavailable");
 results.push("post-shutdown has no advice");
 const b=new TeacherExpressionAdapter({session:"host-demo",epoch:1,python:PY});
 try{
  await ok(b,evt("problem_open",1),"ignore");
  b.child.kill("SIGKILL");const r=await b.submit(evt("decision",2));assert.equal(r.status,"unavailable");assert.equal(r.advice,null);
  assert.equal((await b.submit(evt("decision",3))).status,"unavailable");
  results.push("actual child disconnect, fail closed, no restart");
 } finally{await b.shutdown();}
 const c=new TeacherExpressionAdapter({session:"host-demo",epoch:1,python:"missing-expression-test-python-6f12",timeoutMs:300});
 try{const r=await c.submit(evt("problem_open",1));assert.equal(r.status,"unavailable");assert.equal(r.advice,null);results.push("missing child executable fails closed");}
 finally{await c.shutdown();}
 if(process.platform!=="win32"){
  const d=new TeacherExpressionAdapter({session:"host-demo",epoch:1,python:PY,timeoutMs:1500});
  try{
   await ok(d,evt("problem_open",1),"ignore");
   d.child.kill("SIGSTOP");const r=await d.submit(evt("decision",2));assert.equal(r.status,"unavailable");assert.equal(r.reason,"worker_timeout");assert.equal(r.advice,null);
   results.push("actual stalled child timeout, no permission or automatic restart");
  } finally{await d.shutdown();}
 }
 const e=new TeacherExpressionAdapter({session:"host-demo",epoch:1,python:PY});
 try {
  const rows=await Promise.all([e.submit(evt("problem_open",1)),e.submit(evt("decision",2)),e.submit(evt("turn_open",3,2)),e.submit(evt("decision",4,2))]);
  assert.deepEqual(rows.map(x=>x.advice.binding.seq),[1,2,3,4]);
  assert.deepEqual(rows.map(x=>x.advice.action),["ignore","style_hint_only","ignore","style_hint_only"]);
  results.push("actual queued JSONL responses retain exact ordering and bindings");
 } finally{await e.shutdown();}
 if(process.platform!=="win32"){
  const f=new TeacherExpressionAdapter({session:"host-demo",epoch:1,python:PY,timeoutMs:1500});
  try{
   await ok(f,evt("problem_open",1),"ignore");
   f.child.kill("SIGSTOP");
   const pending=f.submit(evt("decision",2));
   // Simulate a corrupted worker's stale reply while the real isolated worker is paused.
   for(let i=0;i<10 && !f.pending;i++)await new Promise(resolve=>setImmediate(resolve));
   assert(f.pending);
   f._line(JSON.stringify({version:VERSION,action:"style_hint_only",mode:"neutral",reason:"forged-stale",
    binding:{session:"host-demo",epoch:1,problem:"P",problem_seq:1,turn:1,seq:1,decision_ref:"d1"},
    prosody_hint:{pace:"natural",pause:"natural",emphasis:"none",delivery:{warmth:.5,energy:.5}}}));
   const r=await pending;assert.equal(r.status,"unavailable");assert.equal(r.reason,"worker_response_binding_or_shape");assert.equal(r.advice,null);
   assert.equal((await f.submit(evt("decision",3))).status,"unavailable");
   results.push("injected stale response rejects and retires worker instead of exposing advice");
  } finally{await f.shutdown();}
 }
 console.log(JSON.stringify({status:"PASS",actual_python_jsonl:true,real_api_calls:0,checks:results},null,2));
}
main().catch(e=>{console.error(e);process.exitCode=1;});
