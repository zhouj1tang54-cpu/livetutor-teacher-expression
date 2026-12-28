# Approved content identity and explicit session delivery preferences (v0.1.5)
## Authority boundaries
The teaching model (e.g. DeepSeek) alone determines the mathematical content, method, teaching action and final approved spoken words. A local trusted host performs or obtains its existing verification and binds exact approved text to the current decision/board generation. This module is a **presentation-only advisor**, not a second teacher, model, solver, text rewriter, voice synthesizer, or play authorizer.
The advisor does not accept teaching text, photographs, raw audio, credentials, personality records, or inferred learner emotion. A hash is not a proof that mathematics or authorization is valid; the trusted host must own both. 
## Optional decision.presentation
JSON shape (additional keys rejected):
- for_decision: equals top-level decision_ref.
- content_ref: opaque approved record ID in the host (not raw words).
- content_sha256: lower-case 64-digit SHA-256 of the **exact approved UTF-8 bytes**, no whitespace/Unicode normalization.
- approval_source: deepseek_approved, or ordinary_host_approved only on act=neutral for already-approved ordinary communication/reading. This is a host assertion, not an authentication token.
The field is optional. Legacy authorized reading/normal interaction needs neither added presentation nor additional teaching review. Reviewed teaching in strict mode still needs its existing review independent of this field. 
An accepted bound decision with presentation returns the same scoped identity and no teaching content. The optional expression_advice contains:
|route|Meaning|
|---|---|
|same_approved_content|Use style_hint_only as a candidate presentation suggestion for the **unchanged independently approved text**. |
|respect_wait|Actual learner/unclear floor, cancellation-related wait conditions: no spoken content; await explicit host release.|
|host_review|The already proposed expression/plan is not acceptable (see reason). Existing teacher/host chooses if and how to re-review or say something else. It must not force another student utterance, auto-retry, wait forever without handling the status, or make an unauthorized API request.|
Discard stale/invalid ignore and retire old output. Legacy hold keeps its existing reason; Node adapter adviceRoute classifies it without inventing speech. Expression advice carries wording (natural_spoken/concise_direct), feedback (specific_if_verified/factual_restraint), tone (default/plain/light); all null on hold. These are finite descriptors, **not generated sentences**. rewrite_requires_deepseek_confirmation=true, automatic_retry=false, playback_authorization=false. If actual wording changes even one sign, use the host's original approval path to get a fresh DeepSeek-confirmed content identity and current generation; never move an old style response onto different math. This does not mandate another model call for unchanged approved words or for ordinary local control.
## Current session expression preferences
Trusted current scope event kind=preference with usual session/epoch/problem/problem_seq/turn/seq plus preference_ref (opaque explicit user feedback record) and updates (one or more of closed enum fields):
|Field|Values|Effect|
|---|---|---|
|pace|default, slower|Existing symbolic pace candidate; not a numeric API speed.|
|phrasing|default, direct|Suggest concise/direct wording, without changing actual mathematical question or explanation.|
|praise|default, restrained|Suggest brief factual feedback instead of embellishment; original correctness/independence guard remains.|
|tone|default, plain, light|Explicit plain returns neutral expression; light is only a preference descriptor and does not automatically permit jokes or challenges.|
Each default resets that field upon explicit withdrawal/change. Only four current settings, no personal history, expires with the connection; keeps current preferences over topic changes within the same open connection. No inference from silence, errors, age, voice or personality. Stale/invalid/scope-mismatched feedback cannot alter active settings. Preferences never release wait/cancel or generate a new decision. If explicit student request actually concerns **teaching method** rather than expression (e.g., “just show me the mathematical next step”), the teaching model alone must choose and approve the teaching action. Do not translate that request into an unapproved answer by changing the expression descriptor.
## Same approved mathematical sentence, different presentation
Artificial example only, not program-generated or real voice:
> 把等式两边同时减去3。
|Trusted expressed style preference|Advisor suggestion (symbolic)|Approved text|
|---|---|---|
|自然讲|patient, natural_spoken|把等式两边同时减去3。|
|直接慢一点、别夸|patient, concise_direct, slightly_slower, factual_restraint|把等式两边同时减去3。|
|普通平稳就行|neutral, plain|把等式两边同时减去3。|
Same content hash in all three. If the host wants to change the sentence to “我们先把3移过去” or provide a different analogy, it must obtain DeepSeek-confirmed exact phrasing and new identity; the advisor does not produce those words itself.
## Provider presentation (no unverified parameters)
The adapter sends no speech, instructions, call IDs, speed, emotion labels or vendor requests. For a supported real-time voice provider, inspect its actual negotiated capability and current official API contract before mapping symbolic pace/prosody into any provider field. If speed is supported, honor only an agreed runtime-verified mapping, never the module's warmth/energy values as an acoustic percentage. For MOSS-style requests, speech / instructions / call_ids are mutually exclusive alternatives where defined by the verified deployment contract; do not combine them. Never append “slow”, an emotion label, control tag, or numeric warmth to the approved mathematical sentence. If provider support/parameter semantics are unclear, retain the unchanged authorized content with the original supported presentation path; if original authorization is unclear, hold. No extra speech provider or model to implement this fallback.

## 0.1.5 optional extensions
See [SEGMENTS.md](SEGMENTS.md) for pre-approved segment plans and feedback_seq. The original whole-content path stays available immediately for each independently approved streaming text/step; do not wait for a full response.

## 0.1.7 continuity and anti-repetition
Observable trusted controls, not a learner-psychology estimate. An actual deliberate teacher wait or trusted unreleased learner floor resets the previous vocal momentum; original waiting/consent state is unchanged. The same recent immutable verified recognition reference, if accepted in a separate current decision, can keep its unchanged approved sentence with neutral target and existing smoothing plus factual_restraint. Only the most recent 32 references for the actual topic/connection are remembered, not speech delivery or learner history; new verified evidence still receives specific recognition. Do not infer template repetition from a raw phrase or unstable reference. Do not use this descriptor to alter or regenerate the sentence. All initial values and smoothing coefficients remain unchanged.
