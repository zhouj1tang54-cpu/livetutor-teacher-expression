# Local Node host adapter (no external services)
Python 3.8+ standard library, Node 18+ standard library; tested with Python 3.12 and Node 24 on Linux. Nothing to install from npm or pip. A persistent local Python child accepts JSONL. No API credentials or model calls are needed. 
## Run the smoke and failure-path tests
    python3 -m unittest discover -s tests -v
    node adapter/test-host.cjs
On Windows, set PYTHON to the actual python.exe path if python3 is not available; in the Node constructor pass python (one executable path, no shell command). Test-host skips POSIX-specific SIGSTOP cases on Windows; the actual host OS must be tested before production use.
## JavaScript use
    const {TeacherExpressionAdapter}=require("./adapter/index.cjs");
    const advisor=new TeacherExpressionAdapter({
      session:"demo",epoch:1,python:"python3",requireReview:true,
      timeoutMs:1500,maxQueue:8
    });
    const base={session:"demo",epoch:1,problem:"p1",problem_seq:1,turn:1};
    await advisor.submit({...base,seq:1,kind:"problem_open"});
    const decision={...base,seq:2,kind:"decision",decision_ref:"approved-read",
      act:"neutral",signals:[],correctness:"unknown",evidence_ref:null};
    const result=await advisor.submit(decision);
    // If result.status !== 'ok', no expression advice is usable.
    // A style_hint_only is NOT permission to play. Verify the existing host gate
    // and current text/board/turn/speaker again before independently authorized delivery.
    await advisor.submit({...base,seq:3,kind:"close"});
    await advisor.shutdown();
Wrap await in an async function or ESM as appropriate. See adapter/test-host.cjs for full strict reviewed decision, explicitly invited challenge, wait/turn/resume, cancel, close, real child termination, missing executable, queue, stale response injection and timer test. Core CLI remains: python3 -m teacher_expression SESSION EPOCH --require-review. The adapter defaults strict; legacy core callers may choose non-strict if not ready. Reviewed teaching requires an already verified host review with exact for_decision binding. Normal authorized neutral interactions (reading a known problem, ordinary confirmation) are not forced to carry that review. Do not disguise new teaching as neutral.
## Contract with existing real-time coordinator (adapter is not it)
- Start one process per live connection epoch and serialize scoped events. Use reliable monotonically increasing host seq; problem/turn/session/epoch must come from the current owner, not the model. Send problem_open/turn_open before their decisions. The host independently binds approved exact text, math evidence and board timeline. Advisor output contains no spoken text, audio, drawing command or authorization.
- **At interrupt/request_wait, stop the current output/unfinished board locally immediately through existing control plane.** Do not wait for the Python queue. Then submit cancel or request_wait bound to the actual active generation to synchronize the advisor. Preserve explicit wait across turns; only new explicit resume allows help. Guard old and late responses at the real output boundary again. 
- The adapter queues at most maxQueue, checks response binding, version and closed structure. A timeout, malformed/unsolicited response, queue overflow, broken I/O or child disconnect returns status=unavailable, advice=null; stops the worker and never auto-restarts/replays. Use no raw advisor response as permission. Host may hold/replan in background, or independently deliver ordinary already-authorized neutral communication if its existing teaching/math/wait/interrupt gates still allow; do not bypass controls because the advisory module failed.
- When connection ends, host retires output, submits close for that generation if appropriate, calls shutdown and creates a fresh connection epoch only if the host reopens. No persisted private state; the local child owns only bounded ephemeral expression and one-time consent references.
- Adapter and core interface verified with a local substitute, not any existing speech/vision/board provider SDK, not production audio. Real host interface mappings, provider-supported prosody controls, true latency and output timing still require separate integration verification on the target system. Do not send invented prosody fields into the speech API or interpolate them into reviewed text.
