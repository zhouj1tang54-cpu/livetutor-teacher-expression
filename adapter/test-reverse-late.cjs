"use strict";
const path=require("node:path"),assert=require("node:assert/strict");
const {TeacherExpressionAdapter:A,bindApprovedSegments,makeSegmentRequest,VERSION}=require(path.resolve(process.argv[2]||path.join(__dirname,".."),"adapter/index.cjs"));
const parts=[{text:"第一句。",segment_role:"plain",segment_id:"s1"},{text:"下一句。",segment_role:"plain",segment_id:"s2"}];
async function f(id,fn){const a=new A({session:id,epoch:1,python:process.env.PYTHON||"python3"}),b={session:id,epoch:1,problem:"p",problem_seq:1,turn:1};
 const e=(scope,kind,seq,ex={})=>({...scope,kind,seq,...ex});
 const p=(scope,n)=>bindApprovedSegments(e(scope,"decision",n,{decision_ref:"d"+n,act:"neutral",signals:[],correctness:"unknown",evidence_ref:null}),parts.map(x=>x.text).join(""),"c","plan",parts,"ordinary_host_approved");
 try{await a.submit(e(b,"problem_open",1));return await fn(a,b,e,p);}finally{await a.shutdown();}}
(async()=>{const late=await f("late-close",async(a,b,e,p)=>{const d=p(b,2);await a.submit(d);const q=makeSegmentRequest(d,3,1),r=await a.submit(q);
 assert(a.matchesCurrentSegmentAdvice(r,q,parts[0].text));const old=a.submit(e(b,"close",2)),immediate=a.matchesCurrentSegmentAdvice(r,q,parts[0].text),o=await old;
 const current=a.matchesCurrentSegmentAdvice(r,q,parts[0].text);return {label:"late-close",reason:o.advice.reason,immediate,current,pass:immediate&&current&&o.advice.reason==="duplicate_or_late"};});
 const wait=await f("future-wait",async(a,b,e,p)=>{const c={...b,turn:2},d=p(c,3),q=makeSegmentRequest(d,4,1);
 const [opened,ack,r,stop]=await Promise.all([a.submit(e(c,"turn_open",2)),a.submit(d),a.submit(q),a.submit(e(c,"request_wait",5))]);
 assert.equal(opened.advice.reason,"scope_bound");assert.equal(ack.advice.reason,"segment_plan_bound");assert.equal(stop.advice.action,"hold");
 const current=a.matchesCurrentSegmentAdvice(r,q,parts[0].text);return {label:"future-wait",reason:stop.advice.reason,current,pass:!current};});
 if(!late.pass||!wait.pass)process.exitCode=1;
 console.log(JSON.stringify({moduleVersion:VERSION,real_api_calls:0,results:[late,wait]},null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
