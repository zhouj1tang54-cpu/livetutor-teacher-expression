"use strict";
const path=require("node:path"),assert=require("node:assert/strict");
const {TeacherExpressionAdapter:A,bindApprovedSegments,makeSegmentRequest,adviceRoute,VERSION}=require(path.resolve(process.argv[2]||path.join(__dirname,".."),"adapter/index.cjs"));
const parts=[{text:"先读。",segment_id:"s1",segment_role:"plain"},{text:"再看。",segment_id:"s2",segment_role:"plain"}];
const text=parts.map(p=>p.text).join("");
const event=(b,kind,seq,vals={})=>({...b,kind,seq,...vals});
const plan=(b,seq)=>bindApprovedSegments(event(b,"decision",seq,{act:"neutral",signals:[],correctness:"unknown",evidence_ref:null,decision_ref:"d"+seq}),text,"c"+seq,"plan"+seq,parts,"ordinary_host_approved");
async function flow(session,fn){const a=new A({session,epoch:1,python:process.env.PYTHON||"python3"}),b={session,epoch:1,problem:"p",problem_seq:1,turn:1};try{await a.submit(event(b,"problem_open",1));return await fn(a,b);}finally{await a.shutdown();}}
(async()=>{
 const preference=await flow("queued-pref",async(a,b)=>{
 const p=plan(b,3);const [o,ack]=await Promise.all([a.submit(event(b,"preference",2,{preference_ref:"pref",feedback_seq:2,updates:{pace:"slower"}})),a.submit(p)]);
 assert.equal(o.advice.reason,"session_preference_updated");assert.equal(adviceRoute(ack),"segment_plan_bound");
 const q1=makeSegmentRequest(p,4,1),r1=await a.submit(q1);const first=a.matchesCurrentSegmentAdvice(r1,q1,parts[0].text);
 const q2=makeSegmentRequest(p,5,2),x=a.submit(q2),retiredImmediately=!a.matchesCurrentSegmentAdvice(r1,q1,parts[0].text),r2=await x;const next=a.matchesCurrentSegmentAdvice(r2,q2,parts[1].text);
 return{label:"queued_preference_then_plan",first,retiredImmediately,next,pass:first&&retiredImmediately&&next};});
 const future=await flow("queued-next",async(a,b)=>{
 const c={...b,turn:2},p=plan(c,3),q=makeSegmentRequest(p,4,1);
 const [opened,ack,r,stop]=await Promise.all([a.submit(event(c,"turn_open",2)),a.submit(p),a.submit(q),a.submit(event(c,"cancel",5))]);
 assert.equal(opened.advice.reason,"scope_bound");assert.equal(adviceRoute(ack),"segment_plan_bound");assert.equal(stop.advice.action,"retire");
 const after=a.matchesCurrentSegmentAdvice(r,q,parts[0].text);
 return{label:"queued_future_scope_cancel",priorResult:r.status,reason:r.advice?.reason??r.reason,acceptedCancel:stop.advice.reason,currentAfterCancel:after,pass:!after};});
 if(!preference.pass||!future.pass)process.exitCode=1;
 console.log(JSON.stringify({moduleVersion:VERSION,real_api_calls:0,results:[preference,future]},null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
