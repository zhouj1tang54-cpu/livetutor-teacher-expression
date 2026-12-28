# Teacher Expression Engine / 教师表达层
**0.1.3-rc.1** — local, standalone expression advice for a trusted teaching host. MIT with upstream attribution in NOTICE.md and LICENSES.
This is not a solver, an emotion detector, a voice generator, or a permission gate. It consumes scoped reviewed teaching actions and facts; it returns expression hints, hold, retire or ignore. The teaching host independently validates exact math, content, speaker, board and playback authorization. No real model or speech endpoint is contacted.
## What's new
- Explicit student feedback (self-critical/frustrated statements, alternate methods, repeated verified errors) can inform reviewed one-step support, exploration or diagnosis. No mind-reading, labels or automatic lesson content.
- Optional challenge needs current explicit invitation and verified prerequisite evidence. The invitation reference is used once; declined/withdrawn refs cannot return across turns. No stored user profile. 
- Reuses original expression modes, values, continuity, strict math evidence gates and wait/cancel controls. Normal already-authorized reading/reply remains available. 
- Includes zero-npm-dependency Node→Python JSONL adapter with actual process lifecycle, response identity and failure safety tests.
## Quick start
    python3 -m teacher_expression demo 3 < examples/synthetic.jsonl
    python3 -m teacher_expression review-example 1 --require-review < examples/reviewed-demo.jsonl
    python3 -m unittest discover -s tests -v
    python3 examples/check_grid.py
    python3 examples/check_review_grid.py
    python3 examples/check_support_grid.py
    node adapter/test-host.cjs
For Windows set the adapter's python executable appropriately. 
- [Host contract](docs/CONTRACT.md)
- [Existing reviewed plan](docs/REVIEW.md)
- [New explicit feedback and Chinese examples](docs/SUPPORT.md)
- [Node adapter and safe integration](docs/NODE-ADAPTER.md)
- [JSON schemas](schemas/input.schema.json)
This is a verified independent candidate; nothing here proves real human voice, student outcomes, a particular provider integration, or a production classroom rollout.
