"use strict";
const assert=require("node:assert/strict");
const {performance}=require("node:perf_hooks"),os=require("node:os"),fs=require("node:fs");
const {TeacherExpressionAdapter,bindApprovedContent,matchesReviewedContent}=require("./index.cjs");
const PY=process.env.PYTHON||(process.platform==="win32"?"python":"python3"),TEXT="这一步核对完了。";
function rss(pid){
 if(process.platform!=="linux")return null;
 try{const m=fs.readFileSync("/proc/"+pid+"/status","utf8").match(/^VmRSS:\s+(\d+)\s+kB/m);return m?Number(m[1]):null;}catch{return null;}
}
function event(b,kind,seq,extra={}){return {...b,kind,seq,...extra};}
async function flow(i){
 const session="stress-"+i,slow=i%2===0,epoch=1,a=new TeacherExpressionAdapter({session,epoch,python:PY,requireReview:true,timeoutMs:10000,maxQueue:8});
 let seq=0,b={session,epoch,problem:"p",problem_seq:1,turn:1},count=0,bursts=0,cancels=0,upperRss=0,lat=[];
 const began=performance.now();let shutdownResult;
 async function send(x,action){
  const t=performance.now();const o=await a.submit(x);lat.push(performance.now()-t);count++;assert.equal(o.status,"ok");assert.equal(o.advice.action,action);
  return o;
 }
 try{
  await send(event(b,"problem_open",++seq),"ignore");await send(event(b,"preference",++seq,{updates:{pace:slow?"slower":"default"},preference_ref:"p",feedback_seq:seq}),"ignore");
  for(let t=1;t<=250;){
   const batch=[];
   for(let n=0;n<2&&t<=250;n++,t++){
    b={...b,turn:t};
    if(t>1){const op=event(b,"turn_open",++seq);batch.push({event:op,action:"ignore"});}
    const d=bindApprovedContent(event(b,"decision",++seq,{act:"neutral",signals:[],correctness:"unknown",evidence_ref:null,decision_ref:"d"+t}),TEXT,"content-"+t,"ordinary_host_approved");
    batch.push({event:d,action:"style_hint_only"});
   }
   const start=performance.now();
   const output=await Promise.all(batch.map(x=>a.submit(x.event)));
   const elapsed=performance.now()-start;bursts++;
   output.forEach((o,j)=>{
    count++;lat.push(elapsed);assert.equal(o.status,"ok");assert.equal(o.advice.action,batch[j].action);
    if(o.advice.action==="style_hint_only"){
     assert(matchesReviewedContent(o,batch[j].event,TEXT));assert.equal(o.advice.prosody_hint.pace,slow?"slightly_slower":"natural");
    }
   });
   if((t-1)%50===0 && t<=250){await send(event(b,"cancel",++seq),"retire");cancels++;}
   if((t-1)%50===0){const v=rss(a.child.pid);if(v!==null)upperRss=Math.max(upperRss,v);}
  }
  await send(event(b,"close",++seq),"retire");
 }finally{shutdownResult=await a.shutdown();assert.equal(shutdownResult.status,"closed");assert(a.childClosed);}
 lat.sort((x,y)=>x-y);
 return {session,turns:250,events:count,bursts,cancels,elapsed_ms:performance.now()-began,
    burst_completion_p50_ms:lat[Math.floor((lat.length-1)*.5)],burst_completion_p95_ms:lat[Math.floor((lat.length-1)*.95)],
    sampled_child_rss_kib:upperRss||null,shutdown:shutdownResult.status,child_exit_code:a.child.exitCode,child_exit_signal:a.child.signalCode};
}
async function faults(){
 const a=new TeacherExpressionAdapter({session:"fault",epoch:1,python:PY,maxQueue:2,timeoutMs:3000});
 try{
  const b={session:"fault",epoch:1,problem:"p",problem_seq:1,turn:1};
  // Queue count rises synchronously; third deliberate overflow retires only this child.
  const p1=a.submit(event(b,"problem_open",1)),p2=a.submit(event(b,"turn_open",2,{turn:2})),p3=a.submit(event(b,"close",3));
  const r=await Promise.all([p1,p2,p3]);assert(r.every(x=>x.status==="unavailable"&&x.advice===null));assert.equal(r[2].reason,"adapter_queue_limit");
 }finally{assert.equal((await a.shutdown()).status,"closed");assert(a.childClosed);}
 const b=new TeacherExpressionAdapter({session:"fault-two",epoch:1,python:PY,timeoutMs:3000});
 try{
  const z={session:"fault-two",epoch:1,problem:"p",problem_seq:1,turn:1};
  assert.equal((await b.submit(event(z,"problem_open",1))).status,"ok");
  b.child.kill("SIGKILL");const o=await b.submit(event(z,"close",2));assert.equal(o.status,"unavailable");assert.equal(o.advice,null);
 }finally{assert.equal((await b.shutdown()).status,"closed");assert(b.childClosed);}
 return ["intentional queue burst overflow: failed closed, all three pending unavailable","intentional actual subprocess kill: no advice"];
}
(async()=>{
 const start=performance.now(),cpu=process.cpuUsage();
 const [children,faultResults]=await Promise.all([Promise.all(Array.from({length:10},(_,i)=>flow(i))),faults()]);
 assert.equal(children.length,10);assert(children.every(x=>x.turns===250&&x.cancels===4));
 console.log(JSON.stringify({status:"PASS",local_only:true,real_api_calls:0,platform:process.platform,arch:process.arch,node:process.version,
 cpu_cores:os.cpus().length,total_memory_bytes:os.totalmem(),node_parent_peak_rss_kib:process.resourceUsage().maxRSS,
 node_parent_cpu_microseconds:process.cpuUsage(cpu),wall_ms:performance.now()-start,normal_connections:10,
 normal_turns:children.reduce((a,b)=>a+b.turns,0),normal_events:children.reduce((a,b)=>a+b.events,0),
 fault_probe_connections:2,confirmed_child_closes:children.filter(x=>x.shutdown==="closed").length+2,faults:faultResults,children,latency_definition:"queue-burst completion; local JSONL only, no MOSS/DeepSeek"},null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
