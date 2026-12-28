"use strict";
const path=require("node:path"),assert=require("node:assert/strict"),{performance}=require("node:perf_hooks");
const {TeacherExpressionAdapter:A,bindApprovedSegments,makeSegmentRequest,adviceRoute,VERSION}=require(path.resolve(process.argv[2]||path.join(__dirname,".."),"adapter/index.cjs"));
const parts=["先看左边。","两边同时加2。","你看到了什么？"].map((text,i)=>({text,segment_role:i===1?"key_relation":"plain",segment_id:"s"+i})),full=parts.map(x=>x.text).join("");
const e=(b,kind,seq,extra={})=>({...b,kind,seq,...extra});
async function setup(s){const b={session:s,epoch:2,problem:"p",problem_seq:1,turn:1},a=new A({session:s,epoch:2,timeoutMs:3000,python:process.env.PYTHON||"python3"});
 await a.submit(e(b,"problem_open",1));const p=bindApprovedSegments(e(b,"decision",2,{decision_ref:"d",act:"neutral",signals:[],correctness:"unknown",evidence_ref:null}),full,"c","plan",parts,"ordinary_host_approved");
 assert.equal(adviceRoute(await a.submit(p)),"segment_plan_bound");const q=makeSegmentRequest(p,3,1),r=await a.submit(q);assert(a.matchesCurrentSegmentAdvice(r,q,parts[0].text));
 return{b,a,p,q,r};}
const results=[];
async function rejected(label,make){
 const {b,a,p,q,r}=await setup(label);try{
 const pending=a.submit(make(b,p));const immediate=a.matchesCurrentSegmentAdvice(r,q,parts[0].text);
 const x=await pending;const after=a.matchesCurrentSegmentAdvice(r,q,parts[0].text);
 const q2=makeSegmentRequest(p,9,2),r2=await a.submit(q2),next=a.matchesCurrentSegmentAdvice(r2,q2,parts[1].text);
 results.push({label,immediate,after,reason:x.advice?.reason,next,pass:immediate&&after&&next&&x.advice?.action==="ignore"});
 }finally{await a.shutdown();}
}
async function control(label,make){
 const {b,a,p,q,r}=await setup(label);try{
 const pending=a.submit(make(b,p));const immediate=a.matchesCurrentSegmentAdvice(r,q,parts[0].text);
 const x=await pending;const after=a.matchesCurrentSegmentAdvice(r,q,parts[0].text);
 const q2=makeSegmentRequest(p,9,2),r2=await a.submit(q2);
 results.push({label,immediate,after,reason:x.advice?.reason,next:r2.advice?.action,pass:!after&&r2.advice?.action==="ignore"});
 }finally{await a.shutdown();}
}
async function pending(label,bad){
 if(process.platform==="win32"){results.push({label,skip:true});return;}
 const {b,a,p,q,r}=await setup(label);try{
 assert(a.child.kill("SIGSTOP"));const q2=makeSegmentRequest(p,4,2);const p2=a.submit(q2);
 const event=bad?{...p,seq:5,unknown_field:1}:e(b,"request_wait",5);
 const final=a.submit(event);a.child.kill("SIGCONT");
 const old=await p2,x=await final;const current=a.matchesCurrentSegmentAdvice(old,q2,parts[1].text);
 results.push({label,old:old.status,oldReason:old.advice?.reason??old.reason,control:x.advice?.reason,current,pass:bad?old.status==="ok"&&current&&x.advice?.reason==="bad_event":old.status==="unavailable"&&!current&&x.advice?.action==="hold"});
 }finally{await a.shutdown();}
}
async function busyClose(){
 if(process.platform==="win32"){results.push({label:"busy-close",skip:true});return;}
 const {a,b,p}=await setup("busy-close");let closed=false;a.child.on("close",()=>{closed=true;});
 try{assert(a.child.kill("SIGSTOP"));const inflight=a.submit(makeSegmentRequest(p,4,2)),queued=a.submit(makeSegmentRequest(p,5,3));
 const result=await a.shutdown();const closedAtReturn=closed;const replies=await Promise.all([inflight,queued]);
 const repeat=await a.shutdown();results.push({label:"busy-close",closedAtReturn,unavailable:replies.map(x=>x.status),result:result??null,repeat:repeat??null,pass:closedAtReturn&&replies.every(x=>x.status==="unavailable")});
 }finally{await a.shutdown();}
}
(async()=>{
 await rejected("bad-review",(b,p)=>({...p,seq:4,decision_ref:"different",presentation:{...p.presentation,for_decision:"different"},review:{floor:"teacher_turn"}}));
 await rejected("bad-seg-extra",(b,p)=>({...makeSegmentRequest(p,4,2),extra:true}));
 await rejected("late-open",(b)=>e(b,"problem_open",2,{problem:"q",problem_seq:2}));
 await rejected("late-turn",(b)=>e(b,"turn_open",2,{turn:2}));
 await rejected("mutated-same-seq",(b)=>e(b,"cancel",3));
 await control("new-decision",(b,p)=>({...p,seq:4,decision_ref:"different",presentation:{...p.presentation,for_decision:"different"}}));
 await control("same-wait",(b,p)=>({...p,seq:4,signals:["self_try"]}));
 await control("explicit-wait",(b)=>e(b,"request_wait",4));
 await control("fresh-turn",(b)=>e(b,"turn_open",4,{turn:2}));
 await control("fresh-topic",(b)=>e(b,"problem_open",4,{problem:"q",problem_seq:2}));
 await control("new-preference",(b)=>e(b,"preference",4,{preference_ref:"pref",updates:{pace:"slower"},feedback_seq:4}));
 await pending("valid-inflight-malformed",true);await pending("valid-inflight-wait",false);await busyClose();
 if(results.some(x=>!x.pass&&!x.skip))process.exitCode=1;
 console.log(JSON.stringify({moduleVersion:VERSION,real_api_calls:0,results},null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
