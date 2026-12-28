"use strict";
const {performance}=require("node:perf_hooks");
const assert=require("node:assert/strict");
const os=require("node:os");
const {TeacherExpressionAdapter,bindApprovedContent,matchesReviewedContent}=require("./index.cjs");
const PY=process.env.PYTHON||"python3", TEXT="核对等式的这一步。";
async function flow(name,slow) {
 const a=new TeacherExpressionAdapter({session:name,epoch:1,python:PY,requireReview:true,timeoutMs:5000}),lat=[];
 const begin=performance.now();let count=0,seq=0;
 async function send(x,expected){const t=performance.now();const o=await a.submit(x);lat.push(performance.now()-t);count++;assert.equal(o.status,"ok");assert.equal(o.advice.action,expected);return o;}
 try {
  let b={session:name,epoch:1,problem:"p",problem_seq:1,turn:1};
  await send({...b,seq:++seq,kind:"problem_open"},"ignore");
  await send({...b,seq:++seq,kind:"preference",preference_ref:"p1",updates:{pace:slow?"slower":"default"}},"ignore");
  for(let t=1;t<=250;t++){
   b={...b,turn:t};
   if(t>1)await send({...b,seq:++seq,kind:"turn_open"},"ignore");
   const e=bindApprovedContent({...b,seq:++seq,kind:"decision",decision_ref:"d"+t,act:"neutral",signals:[],correctness:"unknown",evidence_ref:null},TEXT,"r"+t,"ordinary_host_approved");
   const o=await send(e,"style_hint_only");assert(matchesReviewedContent(o,e,TEXT));assert.equal(o.advice.prosody_hint.pace,slow?"slightly_slower":"natural");
  }
  await send({...b,seq:++seq,kind:"close"},"retire");
 }finally{await a.shutdown();}
 lat.sort((x,y)=>x-y);return {name,turns:250,events:count,elapsed_ms:performance.now()-begin,p50_ms:lat[Math.floor((lat.length-1)*.5)],p95_ms:lat[Math.floor((lat.length-1)*.95)],max_ms:lat[lat.length-1]};
}
(async()=>{
 const start=performance.now();const children=await Promise.all([flow("bench-A",true),flow("bench-B",false)]);
 console.log(JSON.stringify({status:"PASS",kind:"local_Node_Python_JSONL_only",real_api_calls:0,node:process.version,platform:process.platform,arch:process.arch,cpu_cores:os.cpus().length,python:PY,wall_ms:performance.now()-start,connections:children.length,children,total_events:children.reduce((a,b)=>a+b.events,0)},null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
