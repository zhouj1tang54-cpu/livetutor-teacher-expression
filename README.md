# Teacher Expression Engine / 教师表达层
**0.1.4-rc.1** — standalone local advice for expression of already approved teaching content. MIT, original upstream attribution retained.
The teaching model alone decides math, teaching method, explanation, next action and exact approved words. The advisor only suggests symbolic presentation, hold or review. It is not a solver, rewriter, voice/psychology detector, model, TTS, or playback authorization. No actual provider calls.
## What's new
- Optional exact UTF-8 approved-content identity, matched to the current decision. The Node host helper checks bytes/identifiers; never accepts changed math as the same approved sentence. Any rewrite needs the teaching model's confirmation through the host.
- Distinguishes a learner's wait from a proposal needing host review. Neither generates unauthorized speech nor starts an automatic retry or other API call.
- Explicit session preferences for slower/direct/restrained praise/plain/light delivery. Four bounded settings, individually reversible, no personality inference and no cross-connection persistence. No new teaching act, affect label or warmth/energy target change.
- Retains 0.1.3's guarded acknowledgment, exploration, evidence-backed challenge and once-only invitation references. Ordinary authorized read/reply remains compatible without new metadata.
- Standalone Node standard-library child-process bridge, content identity verification, live scope binding, fail closed, explicit fresh epoch recovery and local multi-connection benchmark.
## Try it
    python3 -m teacher_expression demo 3 < examples/synthetic.jsonl
    python3 -m unittest discover -s tests -v
    python3 examples/check_grid.py
    python3 examples/check_review_grid.py
    python3 examples/check_support_grid.py
    python3 examples/check_presentation_grid.py
    node adapter/test-host.cjs
    node adapter/test-presentation.cjs
    node adapter/benchmark-local.cjs
No Python/npm dependencies for runtime. See [PRESENTATION.md](docs/PRESENTATION.md), [NODE-ADAPTER.md](docs/NODE-ADAPTER.md), [CONTRACT.md](docs/CONTRACT.md), [SUPPORT.md](docs/SUPPORT.md), [REVIEW.md](docs/REVIEW.md) and JSON schemas. Tested independently on a local process substitute, no real classroom or speech provider. Real audio, semantic correctness of host-approved content and learning effectiveness remain to be validated independently.
