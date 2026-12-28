"use strict";
const path=require("node:path"),{performance}=require("node:perf_hooks"),assert=require("node:assert/strict");
const lib=require(path.resolve(process.argv[2]||path.join(__dirname,".."),"adapter/index.cjs"));
const {TeacherExpressionAdapter:A,bindApprovedContent,bindApprovedSegments,makeSegmentRequest,matchesReviewedContent,adviceRoute}=lib;
const results=[]; const parts=[{segment_id:"part-1",segment_role:"plain",text:"看这两行。"},{segment_id:"part-2",segment_role:"key_relation",text:"两边同时加2。"},{segment_id:"part-3",segment_role:"question",text:"现在有什么关系？"}];
const full=parts.map(x=>x.text).join("");
const base=s=>({session:s,epoch:1,problem:"p",problem_seq:1,turn:1});
const ev=(b,k,n,extra={})=>({...b,kind:k,seq:n,...extra});
const normal=(b,n,ref="d"+n)=>ev(b,"decision",n,{act:"neutral",signals:[],correctness:"unknown",evidence_ref:null,decision_ref:ref});
async function plan(s){const b=base(s),a=new A({session:s,epoch:1,timeoutMs:2000,python:process.env.PYTHON||"python3"});await a.submit(ev(b,"problem_open",1));
 const p=bindApprovedSegments(normal(b,2),full,"c","plan",parts,"ordinary_host_approved");
 assert.equal(adviceRoute(await a.submit(p)),"segment_plan_bound");const q=makeSegmentRequest(p,3,1),r=await a.submit(q);assert(a.matchesCurrentSegmentAdvice(r,q,parts[0].text));return {a,b,p,q,r};}
async function rejectedProbe(label,makeEvent,want){
 const {a,b,p,q,r}=await plan(label);
 try{const wrong=await a.submit(makeEvent(b,p));const current=a.matchesCurrentSegmentAdvice(r,q,parts[0].text);
  const q2=makeSegmentRequest(p,9,2),next=await a.submit(q2);
  const nextValid=a.matchesCurrentSegmentAdvice(next,q2,parts[1].text);
  results.push({label,rejected:wrong.status==="ok"&&wrong.advice.action==="ignore",reason:wrong.advice?.reason,expectedPreserve:want,preserved:current,next:next.advice?.reason,nextValid,pass:wrong.status==="ok"&&wrong.advice.action==="ignore"&&current===want&&nextValid});
 }finally{await a.shutdown();}
}
async function ordinary(){
 const a=new A({session:"ordinary",epoch:1,python:process.env.PYTHON||"python3"});let b=base("ordinary");
 try{await a.submit(ev(b,"problem_open",1));const d=bindApprovedContent(normal(b,2),"我在听。","c","ordinary_host_approved");const start=performance.now();const r=await a.submit(d);let hostCurrent=2;
 const first=matchesReviewedContent(r,d,"我在听。"),elapsed=performance.now()-start;
 b={...b,turn:2};hostCurrent=3;await a.submit(ev(b,"turn_open",3));const d2=bindApprovedContent(normal(b,4),"先看题目。","c2","ordinary_host_approved");const r2=await a.submit(d2);hostCurrent=4;
 const staleIsIdentityOnly=matchesReviewedContent(r,d,"我在听。");const oldCannotDeliver=!(staleIsIdentityOnly&&r.advice.binding.seq===hostCurrent);
 await a.submit(ev(b,"request_wait",5));hostCurrent=5;
 const newCannotDeliver=!(matchesReviewedContent(r2,d2,"先看题目。")&&r2.advice.binding.seq===hostCurrent);
 results.push({label:"ordinary",first,elapsed_ms:elapsed,second:matchesReviewedContent(r2,d2,"先看题目。"),oldCannotDeliver,newCannotDeliver,pass:first&&matchesReviewedContent(r2,d2,"先看题目。")&&oldCannotDeliver&&newCannotDeliver});
 }finally{await a.shutdown();}
}
async function stopped(){
 if(process.platform==="win32"){results.push({label:"stopped_shutdown",skip:true});return;}
 const a=new A({session:"stopped",epoch:1,python:process.env.PYTHON||"python3"});let didClose=false;a.child.on("close",()=>{didClose=true;});
 try{await a.submit(ev(base("stopped"),"problem_open",1));assert(a.child.kill("SIGSTOP"));const start=performance.now();const status=await a.shutdown();
  const returnTime=performance.now()-start;const closedAtReturn=didClose;const signalAtReturn=a.child.signalCode;
  await Promise.race([a.closedPromise,new Promise(resolve=>setTimeout(resolve,500))]);const afterWait=didClose; await a.shutdown();
  results.push({label:"stopped_shutdown",returnTime_ms:returnTime,closedAtReturn,signalAtReturn,afterWait,signalAfter:a.child.signalCode,shutdownReturn:status??null,pass:closedAtReturn&&afterWait});
 }finally{await a.shutdown();}
}
(async()=>{
 await ordinary();
 await rejectedProbe("bad-turn-open",(b)=>ev(b,"turn_open",4,{turn:2,unexpected:"not allowed"}),true);
 await rejectedProbe("bad-problem-open",(b)=>ev(b,"problem_open",4,{problem:"new",problem_seq:2,unexpected:"not allowed"}),true);
 await rejectedProbe("bad-decision",(b)=>({...normal(b,4),unknown_field:"not allowed"}),true);
 await rejectedProbe("old-scope",(b)=>ev(b,"cancel",4,{problem:"different"}),true);
 await rejectedProbe("renumbered-duplicate",(b,p)=>({...p,seq:4}),true);
 await stopped();
 if(results.some(x=>!x.pass&&!x.skip))process.exitCode=1;
 console.log(JSON.stringify({moduleVersion:lib.VERSION,real_api_calls:0,results},null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
