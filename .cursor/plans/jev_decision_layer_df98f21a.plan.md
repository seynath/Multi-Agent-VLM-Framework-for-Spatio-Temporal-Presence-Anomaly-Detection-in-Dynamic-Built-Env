---
name: Jev Decision Layer
overview: Use Jev as the cheap, calibrated decision layer for ambiguous routing and verification—not as a VLM, policy engine, or explanation writer. Update the IEEE draft and implementation plan to place it in the supervisor/adjudicator path, with hard policy still in code.
todos:
  - id: paper-jev-arch
    content: Update IEEE draft architecture, Fig. 1, Table III, experimental adjudicator factor, and conservative Jev citations
    status: completed
  - id: plan-jev-stage1
    content: Update implementation plan stack, Stage-1 decision path, filtered Jev state/questions, and fail-safe routing
    status: completed
isProject: false
---

# Use Jev as the System One decision layer

**Yes, we can use it**—in a specific slice of the stack. Jev is TypeSafe’s System One model: it judges **text/JSON state** and returns **typed probabilities**, not images, not generated explanations ([TypeSafe System One](https://docs.typesafe.ai/concepts/system-one.md), [LangChain + Jev](https://www.langchain.com/blog/building-a-harness-with-jev)). That matches our existing split: **code owns policy and time; a model only adjudicates ambiguity.**

## What Jev cannot replace

Keep these off Jev (also documented as `jev-1.13` jaggedness: no images, weak math/dates, no generation):

- **Perception / VLM** — Jev is text-only; cameras still need detector + VLM.
- **Policy arithmetic** — after-hours windows, graph version lookup, zone membership stay in code.
- **Occupancy counting / tracking** — count in code; Jev does not count reliably.
- **Explanation text** — Jev does not generate operator notes.
- **Authoritative graph/policy writes** — still deterministic services.

If a conflict is already a hard rule hit (occupancy supported **and** policy `prohibited` at event time), **do not call Jev**. Fire the structured decision from the policy monitor.

## Where it should go (recommended)

Insert Jev **after** occupancy + policy evaluation, **before** explanation:

```mermaid
flowchart LR
  world[World_State] --> policy[Deterministic_Policy]
  policy -->|hard_prohibited| alert[Supported_Conflict]
  policy -->|hard_permitted| clear[Permitted_Presence]
  policy -->|unknown_or_ambiguous| jev[Jev_SystemOne]
  jev -->|high_confidence| action[Alert_or_Clear]
  jev -->|low_confidence| review[Needs_Review]
  jev -->|verify| extra[Request_Evidence]
  action --> explain[LLM_Explanation]
  review --> explain
  explain --> check[Jev_Citation_Check]
```

**1. Supervisor / next-action (primary, Stage 1)**  
One batched request over a **filtered** JSON state (zone, computed `after_hours` boolean, clearance, occupancy belief, residual health, exception notes—not raw clocks or full graph).

- **Choice** `next_action`: `alert` | `no_alert` | `needs_review` | `request_adjacent_camera` | `request_clip`
- Parallel **Nouls**: `exception_plausible`, `evidence_sufficient`, `residual_likely_noise`, `unknown_role_should_not_deny`
- **Score** `severity`: operator-priority levels (not the authorization verdict)

Use **confidence-gated routing** ([pattern](https://docs.typesafe.ai/patterns/confidence-routing.md)): e.g. `alert` only if Choice confidence is high; otherwise `needs_review`. High-stakes C1/C3 get a higher bar than C5 verification.

**2. C5 verification trigger (not “hidden person”)**  
Noul: given empty vision + residual fire + sensor health, should the system **request verification**? Code still owns the occupancy belief; Jev only ranks whether disagreement is worth a look.

**3. Explanation faithfulness (after the LLM writes text)**  
Citation-check style Choice: claim supported / unsupported / review, plus Noul `invents_identity`. This is RQ4-aligned and cheap.

**4. Optional later (Stage 2)**  
Route “skip VLM vs run VLM” on detector metadata only. Not needed for Stage 1.

Python API: `typesafe-sdk`, `TypeSafeClient().system_one(state=..., questions=...)`, model `jev-latest` ([Python SDK](https://docs.typesafe.ai/sdk/python.md)). LangChain `TypeSafeClassifier` is optional glue if we already use LangGraph; the native SDK is enough.

## Why this is the right scientific use

It strengthens RQ1 instead of inflating “multi-agent VLM” claims:

- Calibrated probabilities are a better uncertainty signal than a VLM’s self-reported `0.78`.
- Cost/latency of adjudication becomes measurable (Jev vs LLM adjudicator vs rules-only).
- Hard constraints stay auditable; Jev cannot invent a policy.
- Matches TypeSafe’s own rule: **arithmetic and time in code; semantic judgment in Jev**.

Treat Jev as **conditional**: keep it only if it improves the accuracy–cost frontier on held-out Suite A. If rules-only wins, report that.

## Edits after you approve (docs only this pass)

1. [`docs/ieee-paper-first-sections.md`](docs/ieee-paper-first-sections.md)
   - Abstract / Section V: Jev as System One adjudicator; LLM only for explanations.
   - Table III: Anomaly/Supervisor use Jev; policy remains a service.
   - Fig. 1: `Jev_Decision` node between anomaly rules and supervisor action.
   - Section VI: add adjudicator factor `{rules, Jev, LLM}` under equal evidence; keep cost/latency metrics.
   - Short related-work note + citations: TypeSafe docs + LangChain Jev post (mark as technical report/blog, not a CVPR paper).
2. [`docs/presence-anomaly-implementation-plan.md`](docs/presence-anomaly-implementation-plan.md)
   - Stack table: `typesafe-sdk` / `jev-latest`.
   - Stage 1: deterministic rules first; Jev only on `unknown` / exception / C5 disagreement.
   - Example filtered `state` + question set (Noul/Choice/Score in one call).
   - Fail-safe: API error or low confidence → `needs_review`.
   - Note: English-primary, cloud API key, no images.

No prototype code in this pass unless you ask next. Thresholds (e.g. 0.6 / 0.85) will be labeled as **to be calibrated on Suite A**, not as claimed accuracy.
