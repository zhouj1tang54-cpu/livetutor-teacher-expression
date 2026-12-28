# Standalone local Node → Python presentation advisor
Node 18+ and Python 3.8+ standard libraries. Tested on Linux Node24/Python3.12; Windows actual host still needs its own smoke test. No pip/npm package, model, network, or voice provider required.
## Run
    python3 -m unittest discover -s tests -v
    node adapter/test-host.cjs
    node adapter/test-presentation.cjs
    node adapter/test-segments.cjs
    node adapter/test-platform.cjs
    node adapter/stress-ten.cjs
    node adapter/run-local.cjs
The last command is a local two-child-process, two-connection round-trip benchmark (250 turns each), not real provider or teaching latency. Set PYTHON to the chosen Python executable if needed. POSIX-specific simulated child-stall tests skip on Windows.
## Explicitly approved content (host example)
    const {TeacherExpressionAdapter,bindApprovedContent,matchesReviewedContent,adviceRoute}=require("./adapter/index.cjs");
    const a=new TeacherExpressionAdapter({session:"demo",epoch:1,python:"python3",requireReview:true});
    const base={session:"demo",epoch:1,problem:"p",problem_seq:1,turn:1};
    await a.submit({...base,seq:1,kind:"problem_open"});
    // The actual host/teaching model has ALREADY approved the exact spoken bytes.
    const text="题目先读这一行。";
    const d=bindApprovedContent({...base,seq:2,kind:"decision",decision_ref:"approved-read",act:"neutral",signals:[],correctness:"unknown",evidence_ref:null},text,"text-ref","ordinary_host_approved");
    const result=await a.submit(d);
    const route=adviceRoute(result);
    const identityOnly=matchesReviewedContent(result,d,text);
    // identityOnly is NOT permission to speak, teach, or draw.
    // Host MUST compare against actual current turn/generation and its existing live permission gate.
    // Use the exact approved bytes only. If identity fails, never use that advice for changed content.
    await a.submit({...base,seq:3,kind:"close"});
    await a.shutdown();
Wrap await in an async function or ESM. For other teaching actions, include the existing verified review and approval_source=deepseek_approved, and set ordinary neutral source only for already approved normal reading/reply. The helper hashes text locally; raw words never enter the module's JSONL.
## Existing host owns live control
- One process per session/epoch; serialize trusted current IDs and use one host-owned seq generator. Bind exact reviewed content, math and board context at the host. A new expression preference event updates bounded local style state, but cannot grant the floor or a new teaching action. 
- **Interrupt, wait, cancel and speaker authorization must act immediately in the existing host**, independently of Python, which receives corresponding events to retire/synchronize its advisory state. Always recheck the actual active generation, permission, approved content identity and clock before the existing output gate. A valid hash alone is never a playback decision.
- host_review tells the host/teaching model that its expression proposal needs review. It does not choose new math content or set an automatic retry. No forced extra API request: use existing approved/control path; if real rewording needed, only the teaching model can approve it and bind a new current decision/hash. Respect_wait means do not speak, await actual release. Legacy style remains a hint and ordinary read/reply is not blocked by missing new presentation metadata. Advisor unavailable means no advice: host should use existing authorized ordinary neutral only when all existing gates permit it, otherwise hold or re-plan under its own teaching logic.
- Adapter checks closed output structure, version, response binding, exactly matching content identity, and expected route. Queue bounded; timeouts, malformed/foreign response, overflow, disconnect or worker error fail closed and retire the local process. No automatic restart/replay. To recover, the host explicitly opens a new connection epoch, creates a new adapter, and re-establishes its own active problem, authorized text and review. Preferences start at default, stale output cannot match a new epoch.
- Normal end: retire host output, submit close to current advisor, call shutdown. The actual classroom must implement these trusted event mappings through its existing coordinator. No production integration or vendor authentication in this package. Real vendor capability and prosody calibration are a separate concern (see PRESENTATION.md).

## Optional segment and streaming host
See [SEGMENTS.md](SEGMENTS.md). The default live streaming adaptation is independent whole-content advice per already-approved step, so first output does not wait for future steps; assign a new advisor delivery generation for each separately approved step while keeping actual student-turn control in the original host. Scope/answer/step IDs, exact text and final live gates are host-owned. Do not infer teaching classification, correctness or student emotion from raw step words when the real host lacks verified review fields; ordinary verified neutral expression is allowed under existing approval.
For Windows verification, open the target environment and set PYTHON to the python.exe executable path, then node adapter/run-local.cjs. Child spawn uses shell:false, argument arrays and windowsHide. Current tests ran on Linux, including an actual executable path with spaces/normal close; Windows-specific execution remains unverified. SIGSTOP fault tests run only on POSIX.
The standalone stress-ten command measures 10 concurrent local child connections and deliberate isolated overflow/exit probes; its timing is not a voice provider or classroom performance claim.
