"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),os=require("node:os"),path=require("node:path"),{spawnSync}=require("node:child_process");
const {TeacherExpressionAdapter}=require("./index.cjs");
const PY=process.env.PYTHON||(process.platform==="win32"?"python":"python3");
(async()=>{
 const py=spawnSync(PY,["-c","import sys; print(sys.executable)"],{shell:false,encoding:"utf8"});assert.equal(py.status,0);
 const exe=py.stdout.trim();let executable=PY,tmp=null,pathSpaceTest="not_run_on_windows";
 try{
  if(process.platform!=="win32"){
   tmp=fs.mkdtempSync(path.join(os.tmpdir(),"teacher expression "));
   executable=path.join(tmp,"python executable");fs.symlinkSync(exe,executable);pathSpaceTest="linux_actual_executable_with_spaces";
  }
  const a=new TeacherExpressionAdapter({session:"platform",epoch:1,python:executable});
  try{
   const b={session:"platform",epoch:1,problem:"p",problem_seq:1,turn:1};
   assert.equal((await a.submit({...b,kind:"problem_open",seq:1})).status,"ok");
   assert.equal((await a.submit({...b,kind:"close",seq:2})).advice.action,"retire");
  }finally{await a.shutdown();}
  assert.equal((await a.submit({})).status,"unavailable");assert.equal(a.child.exitCode,0);
 }finally{if(tmp)fs.rmSync(tmp,{recursive:true,force:true});}
 console.log(JSON.stringify({status:"PASS",platform:process.platform,pathSpaceTest,normalChildExit:true,
    windowsActuallyTested:process.platform==="win32",windowsIfNotTested:"Run on Windows with PYTHON pointing to python.exe; spawn uses shell:false and windowsHide; POSIX-only SIGSTOP tests intentionally skip."},null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
