# Explicit learning feedback review (v0.1.3-rc.1)
This layer is a **local expression advisor, not a math solver, emotion classifier, audio generator, or playback authorization system**. It accepts one trusted review of a host-approved teaching action. The host must verify all actual text, mathematical facts, student requests, current speaker/board authorization, and evidence references. It must not accept untrusted model claims as verified facts.
## Optional review.support
The existing reviewed decision format and output stay compatible; the optional support object is strict, closed, and contains all six fields below. See schemas/input.schema.json. Do not put raw transcripts, names, credentials, psychological labels, photos or audio in IDs.
|Field|Allowed values/effect|
|---|---|
|observation|none, self_blame_said, frustration_said, alternate_method_proposed, repeated_error_verified. Only an explicit statement/observable math review from the host; never infer from voice, facial expression, age, silence or grades.|
|observation_ref|opaque referenced record, required when observation is not none, otherwise null. The host verifies the specific fact belongs to the current decision.|
|strategy|ordinary, acknowledge_and_one_step, explore_alternate, diagnose_one_blocker, optional_challenge. These are reviewed action descriptors, not emotions.|
|challenge_permission|none, invited, declined, withdrawn. The host must obtain a current explicit choice, not infer invitation from success.|
|permission_ref|opaque current consent/revocation record, required for non-none permission, otherwise null. |
|prerequisites|not_applicable, unknown, verified. For optional challenge, must be verified and the main decision evidence_ref must point to the applicable prerequisite validation.|
The existing review.for_decision must match the decision_ref. Actual identity of the referenced record is a host responsibility. On an accepted optional challenge, the module consumes the reference; an explicitly declined/withdrawn valid current reference is sealed too. A sealed reference cannot be reused on a later turn/problem; fresh explicit consent needs a fresh current reference. Per-connection ephemeral set max256; at capacity further challenges without accepted fresh capacity hold, ordinary interaction is unaffected. No personal profile, persistent consent, multi-connection state sharing or automatic new question.
## Behavior, not additional affect labels
- An explicit self-critical or frustrated remark plus an approved acknowledgment/one-step plan uses existing patient style where appropriate. Do not invent reassurance, claim mastery, or ask more probing questions against a request for help. Confirmed teacher error is still admitted and corrected by the original rule.
- When the learner offers a different method, ask about a specific step only if its reason isn't already given; comparison/discovery still needs the original visible relation evidence. Wrong math still gets the original verified correction, not praise.
- Repeated verified error warrants a new single-blocker diagnostic plan; simply repeating the old prompt/correction is held. If the evidence is uncertain, do not give authoritative correction.
- An optional challenge is a reviewed ask_method action with move=optional_challenge and support.strategy=optional_challenge. It needs the learner's **current invitation, fresh permission ref, verified prerequisites and decision evidence**. Declined/withdrawn, unclear readiness, contradictory feedback, explicit confusion or a request to rephrase prevent the challenge. No new mode or automatic difficulty change. The host remains free to ask the learner whether to continue ordinarily using already authorized prose.
- Concrete recognition and discovery retain original verified independent-step and relation guards, rather than generic surprise. Between turns the existing bounded color continuity remains; no percentages changed. An explicit plain-tone request resets output to neutral after lawful review. Real-time wait and cancellation always take priority.
## 自然中文表达示例（人工示意，非程序或真人名师输出）
|明确的学生反馈/可信复核|由宿主拟并独立审查的一句|候选表达|
|---|---|---|
|“我怎么这么笨，又把负号写错了。” 核实卡点确为符号|“先把这一步放慢。咱们就圈出这个负号，看它从哪来的。”|耐心，明确承接；不评价人的能力|
|“又错了，我有点烦。” 明确没入口|“那咱不往下赶。先把这两行摆在一起，只找出哪一项变了。”|耐心/定位一个卡点，非机械安慰|
|“我不用展开，直接先除行不行？”|“可以说说你的第一步依据吗？我们按你的办法来看。”|好奇/探索异法，待数学核对，不强制原解法|
|同一个乘法错误经核对重复出现|“这次我们换个看法：先把括号里的两项分别圈出来。”|耐心或认真纠错，先找卡点|
|局部独立发现合法且有验证|“你先去掉两条边多出的那一段，就看见了两段一样长。这个关系找对了。”|具体肯定，不下整题掌握结论|
|明确想试更难的且前置已核|“那就换一个条件。你先看看刚才的关系还成立吗？”|好奇/一次自愿挑战，不自动解下一题|
|“不想挑战了，我先自己做。”|（不读垫话；实时控制停止）|静默，旧授权不复活|
|“普通一点，不要夸我。”|“好，接着核对这一行。”|合法内容回普通语气|
These examples are editorial host prompts, not generated/validated mathematical speech and not voice samples. No claim about human-like acoustic quality or learning outcomes.
