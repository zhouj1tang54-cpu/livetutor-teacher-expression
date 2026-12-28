"use strict";
// Cross-platform shell-free validation entry. Use PYTHON for an explicit python.exe path.
const path=require("node:path"),{spawnSync}=require("node:child_process");
const cwd=path.resolve(__dirname,".."),python=process.env.PYTHON||(process.platform==="win32"?"python":"python3");
const env={...process.env,PYTHON:python};
const commands=[[python,["-m","unittest","discover","-s","tests"]],
 ...["check_grid.py","check_review_grid.py","check_support_grid.py","check_presentation_grid.py","check_segment_grid.py","check_continuity.py"].map(p=>[python,["examples/"+p]]),
 [python,["examples/build_blind_listening_plan.py","--check"]],
 ...["test-host.cjs","test-presentation.cjs","test-segments.cjs","test-platform.cjs","test-reverse-core.cjs","test-reverse-controls.cjs","test-reverse-queue.cjs","test-reverse-late.cjs","stress-ten.cjs"].map(p=>[process.execPath,["adapter/"+p]])];
for(const [exe,args] of commands){
 const r=spawnSync(exe,args,{cwd,env,stdio:"inherit",shell:false,windowsHide:true});
 if(r.error||r.status!==0){console.error("Local verification failed",r.error||r.status);process.exitCode=1;break;}
}
