# Implementation Plan

# A Multi-Agent Vision-Language Framework for Spatio-Temporal Presence Anomaly Detection in Dynamic Built Environments

**Document type:** Technical implementation plan  
**Status:** Working draft for prototype → evaluation  
**Scope:** Software architecture, staged delivery, technology choices, datasets, evaluation, risks, and outputs

---

## 1. Purpose

This plan turns the research proposal into a buildable system.

The goal is **not** generic visual anomaly detection (running, fighting, loitering). The goal is **contextual presence conflict detection**:

- A person is present in a zone that contradicts role, schedule, or access policy.
- Residual / hidden presence remains after a zone is declared cleared.
- Unauthorized movement across zones when the layout itself is changing (temporary zones, events, reconfigurations).
- The system must explain *why* the conflict exists in natural language.

The implementation strategy is **progressive fidelity**:

1. Prove multi-agent reasoning and policy conflict logic with mocks.
2. Add real VLMs and structured perception.
3. Add tracking + identity continuity.
4. Add dynamic spatial graph updates.
5. Only then move to photorealistic simulation (Isaac Sim / Omniverse) and controlled real recordings.

Do not start with Isaac Sim. The novel claims live in orchestration, spatial state, and policy-aware reasoning. Vision quality can be upgraded later.

---



## 2. Problem Framing for Implementation



### 2.1 Presence conflicts to detect


| Code | Conflict type                   | Example                                             |
| ---- | ------------------------------- | --------------------------------------------------- |
| C1   | Role–zone conflict              | Contractor in server room without escort            |
| C2   | Schedule–presence conflict      | Staff in lab outside authorized hours               |
| C3   | Access-policy conflict          | Badge not valid for current zone                    |
| C4   | Residual presence               | Person remains after zone marked cleared            |
| C5   | Hidden / vision-missed presence | Residual sensor fires; camera sees empty scene      |
| C6   | Dynamic-layout conflict         | Person crosses a newly created temporary boundary   |
| C7   | Cross-zone path conflict        | Movement path violates connectivity / one-way rules |




### 2.2 What “normal” means

Normal is **not** “looks typical in pixels.”  
Normal is:

```
observed_presence  ⊆  expected_presence(zone, time, role, policy, spatial_state)
```

An anomaly is any durable contradiction between:

- visual / residual evidence
- identity or track hypothesis
- current spatial graph
- schedule / access policy
- clearance status

---



## 3. System Architecture



### 3.1 Layered design

```
┌─────────────────────────────────────────────────────────────┐
│  Operator UI / Alert + Explanation Channel                  │
└────────────────────────────▲────────────────────────────────┘
                             │ LLM note + Jev citation check
┌────────────────────────────┴────────────────────────────────┐
│  Supervisor Agent (orchestrator)                            │
│  confidence-gated routing; Jev only if unknown / C5 / note  │
└──────┬──────────┬──────────┬──────────┬──────────┬──────────┘
       │          │          │          │          │
 Perception   Tracking    Spatial    Policy     Anomaly
   Agent        Agent      Agent      Agent     Rules+Jev
       │          │          │          │          │
       └──────────┴──────────┴──────────┴──────────┘
                             │
                    Shared World State
         occupancy • tracks • graph • policies • evidence
                             │
┌────────────────────────────┴────────────────────────────────┐
│  Perception + Sensing Layer                                 │
│  cameras → detector/tracker → VLM structured description    │
│  residual sensors / access logs / clearance events (mocked  │
│  first, then real or simulated)                             │
└─────────────────────────────────────────────────────────────┘
```



### 3.2 Shared world state (single source of truth)

Keep one structured state object. Agents read/write through a schema, not free-form chat history.

```json
{
  "timestamp": "ISO-8601",
  "zones": {
    "LAB_A": {
      "status": "cleared",
      "temporary": false,
      "access": ["staff_lab", "supervisor"],
      "neighbors": ["CORRIDOR_1"],
      "occupancy": ["track_17"]
    }
  },
  "tracks": {
    "track_17": {
      "zone": "LAB_A",
      "role_hypothesis": "unknown",
      "identity_hypothesis": null,
      "last_seen": "ISO-8601",
      "evidence": ["cam_2_frame_1044", "access_denied_door_3"]
    }
  },
  "policies": {
    "LAB_A_after_hours": {
      "allowed_roles": ["supervisor"],
      "window": "08:00-18:00"
    }
  },
  "events": [],
  "alerts": []
}
```



### 3.3 Agent responsibilities


| Agent               | Input                              | Output                                                  | Notes                                                                  |
| ------------------- | ---------------------------------- | ------------------------------------------------------- | ---------------------------------------------------------------------- |
| Perception          | frame / clip / mock scene text     | structured scene JSON                                   | VLM + optional detector                                                |
| Tracking / Identity | detections over time               | track IDs, zone transitions                             | do **not** rely on VLM alone for ID                                    |
| Spatial             | layout edits, clearance events     | updated graph + occupancy                               | NetworkX / JSON graph                                                  |
| Policy / Schedule   | time, roles, access rules          | expected presence set                                   | deterministic first                                                    |
| Residual Sensing    | vibration / acoustic / access logs | residual evidence events                                | mocked in Stage 1–2                                                    |
| Anomaly Reasoning   | world state + evidence             | conflict list or `unknown`                              | **deterministic rules first**; never call a model on a hard hit        |
| Jev (System One)    | filtered JSON state                | `next_action` Choice, Nouls, severity Score, confidence | only if policy is `unknown`, exception text exists, or C5 disagreement |
| Explanation         | conflict + evidence                | operator-facing text                                    | generative LLM; cite evidence IDs                                      |
| Citation check      | explanation + evidence snippets    | supported / unsupported / review                        | second Jev call; cannot change the decision                            |
| Supervisor          | rule output + Jev answers          | next action / alert / no-alert / review                 | LangGraph; **confidence-gated**                                        |




### 3.4 Decision rule (high level)

```
if visual_presence XOR residual_presence:
    raise candidate_conflict          # residual vs vision disagreement

if observed_track.zone not in allowed(zone, role, time, policy):
    raise policy_conflict

if zone.status == cleared AND occupancy != empty:
    raise residual_presence_conflict

if layout_changed AND track crosses new forbidden edge:
    raise dynamic_layout_conflict
```

The LLM should **explain**. Jev should **adjudicate remaining ambiguity**. Hard policy hits skip both.

**Do not call Jev when** occupancy is supported and policy is already `prohibited` or `permitted` at event time. Fire the structured decision from the policy monitor.

**Call Jev when** authorization is `unknown`, a written exception/note exists, or vision and residual disagree (C5). Send a *filtered* state: precomputed booleans (`after_hours`, `clearance_active`), occupancy belief, residual health, exception text. Do **not** send raw clocks, the full graph, or images. Jev is text/JSON only, weak at date math and counting, and does not generate explanations.

Fail-safe: Jev API error, timeout, or low Choice confidence → `needs_review`. High-stakes C1/C3 alerts need a higher confidence bar than C5 verification. Thresholds are calibrated on Suite A, not copied from cookbooks as claimed accuracy.

### 3.5 Jev filtered state and question set (Stage 1)

Python client: `typesafe-sdk` `TypeSafeClient().system_one(state=..., questions=...)` with model `jev-latest`. Requires `TYPESAFE_API_KEY` server-side. English-primary. No images.

Example filtered state (code computes clocks and counts first):

```json
{
  "zone": "LAB_A",
  "after_hours": true,
  "clearance_active": true,
  "policy_result": "unknown",
  "occupancy_belief": "supported",
  "visual_people_count": 1,
  "residual_event": "none",
  "residual_sensor_healthy": true,
  "role_hypothesis": "unknown",
  "exception_notes": "Escort required for contractors in LAB_A.",
  "candidate_conflict": "C2_or_C4",
  "evidence_ids": ["cam_2_frame_1044", "clearance_LAB_A_20:41"]
}
```

One batched request (ask speculative questions together; ignore unused answers in code):

```python
from typesafe_sdk import Choice, Noul, Score

questions = {
    "next_action": Choice(
        instructions="Given this filtered presence case, what should the supervisor do next?",
        criteria={
            "alert": "Supported policy conflict; notify the operator.",
            "no_alert": "Presence is permitted or not supported; do not alert.",
            "needs_review": "Evidence or permission is too uncertain to act.",
            "request_adjacent_camera": "Another camera could resolve occupancy.",
            "request_clip": "A short clip could resolve occupancy.",
        },
    ),
    "exception_plausible": Noul(
        instructions="Do `exception_notes` plausibly authorize this occupancy?",
    ),
    "evidence_sufficient": Noul(
        instructions="Is the listed evidence enough to support a conflict without more sensors?",
    ),
    "residual_likely_noise": Noul(
        instructions="If a residual event is present, is it more likely noise than occupancy?",
    ),
    "unknown_role_should_not_deny": Noul(
        instructions="If `role_hypothesis` is unknown, should authorization stay unknown rather than denied?",
    ),
    "should_request_verification": Noul(
        instructions="If vision is empty and residual fired with a healthy sensor, should the system request verification of possible occupancy (not declare a hidden person)?",
    ),
    "severity": Score(
        instructions="How urgently should an operator look at this case?",
        criteria=[
            "Can wait; log only.",
            "Review this shift.",
            "Look now; possible restricted-zone occupancy.",
        ],
    ),
}
```

Code then gates: if `next_action.confidence` is below the Suite-A-calibrated floor, force `needs_review`. Never let Jev override an explicit `prohibited` from the policy service.

Citation check (second request, after the LLM writes the note): Choice `supported` / `unsupported` / `review` over explanation vs evidence snippets; Noul `invents_identity`.

---



## 4. Technology Stack



### 4.1 Recommended stack (aligned with existing skills)


| Layer                  | Choice                                                                                       | Why                                                                                      |
| ---------------------- | -------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| Agent orchestration    | **LangGraph** (supervisor + specialized nodes)                                               | explicit state, loops, tool calls, inspectable                                           |
| System One adjudicator | **Jev** via `typesafe-sdk` (`jev-latest`)                                                    | typed Choice/Noul/Score + calibrated confidence; cheap parallel questions; **not** a VLM |
| LLM / VLM              | **Gemini 2.x Flash** or **GPT-4o** for cloud; **Qwen2.5-VL / Qwen2-VL** via Ollama for local | perception JSON + explanation text only                                                  |
| Local inference        | Ollama + OpenAI-compatible API                                                               | cost control, offline tests                                                              |
| Person/face detection  | YOLOv8/YOLOv11 or YOLO-Face + ByteTrack / BoT-SORT                                           | VLMs are weak at boxes and re-ID                                                         |
| Spatial graph          | NetworkX + JSON schema; optional Neo4j later                                                 | simple, dynamic, queryable                                                               |
| State store            | Postgres or SQLite + JSONB; Redis for live occupancy                                         | durable + fast live layer                                                                |
| Workflow glue          | Python services; optional n8n for ops alerts                                                 | already familiar                                                                         |
| API                    | FastAPI                                                                                      | cameras, sensors, operator queries                                                       |
| Frontend               | simple React / Streamlit dashboard first                                                     | show graph, tracks, explanations                                                         |
| Simulation Stage 3     | scripted JSON scenarios + public video clips                                                 | cheap, repeatable                                                                        |
| Simulation Stage 5     | NVIDIA Isaac Sim 6.x / Omniverse                                                             | photoreal multi-cam later                                                                |
| Eval / logging         | LangSmith or local traces + structured logs                                                  | needed for papers                                                                        |




### 4.2 What not to use first

- Full Isaac Sim as day-1 environment
- End-to-end VLM-only face recognition
- Multi-robot fleet tooling
- Heavy digital-twin CAD import
- Production access-control integration before ethics / data policy is written
- Jev as a camera model, people counter, timestamp comparator, or explanation writer
- Calling Jev on every tick when the policy monitor already returned a hard hit



### 4.3 VLM vs Jev vs classical CV

VLMs **can** notice faces and people, describe them, and write explanations.  
They **cannot** replace a detector + tracker for reliable identity continuity.  
Jev **can** return fast typed decisions over JSON world state.  
Jev **cannot** see images, generate operator text, or reliably do arithmetic/date comparison.

Use this split:

- Detector/tracker: *where is a person, same person over time?*
- VLM: *what is happening in the frame; how do we phrase the operator note?*
- Policy engine (code): *is this allowed given time-valid rules?*
- Jev: *given precomputed flags and notes, what next action, and is this explanation faithful?*

---



## 5. Data Contracts



### 5.1 Perception Agent output schema

```json
{
  "camera_id": "cam_02",
  "timestamp": "2026-09-19T21:00:00+05:30",
  "people": [
    {
      "local_id": "p1",
      "bbox": [120, 80, 310, 540],
      "attributes": {
        "clothing": "blue lab coat",
        "approx_age_band": "adult",
        "visible_face": true
      },
      "activity": "standing near bench",
      "zone_guess": "LAB_A"
    }
  ],
  "scene_summary": "One adult in LAB_A near the rear bench. Door is closed.",
  "confidence": 0.78,
  "limitations": ["face partly occluded"]
}
```



### 5.2 Anomaly record schema

```json
{
  "alert_id": "A-0142",
  "type": "C4_residual_presence",
  "severity": "high",
  "zone": "LAB_A",
  "track_ids": ["track_17"],
  "evidence": [
    {"source": "camera", "id": "cam_02_f1044"},
    {"source": "policy", "id": "clearance_LAB_A_20:41"}
  ],
  "explanation": "LAB_A was marked cleared at 20:41. Track 17 is still observed near the rear bench.",
  "recommended_action": "Verify in person or review adjacent cameras."
}
```

All agents must emit valid JSON. Invalid JSON is a hard failure and is retried or routed to a repair node.

---



## 6. Dynamic Spatial Model



### 6.1 Graph design

- **Node** = zone (room, corridor segment, temporary event area, stairwell, restricted bay)
- **Edge** = legal transition (door, open connection, one-way, timed lock)
- Node attributes: `name`, `type`, `access_roles`, `clearance_status`, `temporary`, `capacity`, `sensors[]`, `cameras[]`
- Edge attributes: `requires_badge`, `open_window`, `blocked`, `created_at`, `expires_at`



### 6.2 Dynamic updates to support RQ2

The spatial agent must support live edits:

1. Add temporary zone (event partition, construction hoarding).
2. Remove / merge zones.
3. Close an edge (locked door, blocked corridor).
4. Change clearance status (`occupied` / `cleared` / `unknown`).
5. Re-bind cameras to zones after layout change.

Every update writes a versioned snapshot:

```
spatial_graph_vN + changelog + timestamp
```

Anomaly reasoning always uses the graph version valid at the observation timestamp.

### 6.3 Occupancy updates

Occupancy is derived from tracks entering/leaving nodes, plus residual events.  
Do not set occupancy from VLM prose alone.

---



## 7. Implementation Stages



### Stage 0 — Foundations (3–5 days)

**Goal:** repo, schemas, empty graph, supervisor skeleton.

Work:

- Create repo structure
- Define JSON schemas (Pydantic)
- Implement world-state store
- Implement NetworkX spatial graph with 6–10 zones
- Hard-code one policy file (roles, hours, access)
- LangGraph supervisor with stub agents that return canned JSON
- Logging + trace dump

Exit criteria:

- One scripted tick runs end-to-end
- State is inspectable after each agent
- No real model calls required

Deliverable: `stage0_skeleton` running locally.

---



### Stage 1 — Text-only multi-agent reasoning (1–2 weeks)

**Goal:** prove conflict logic without vision.

Work:

- Replace camera input with authored scene descriptions
- Implement Policy Agent as deterministic rules
- Implement Anomaly Reasoning as rules first; if the result is a hard hit, skip Jev
- Implement Jev adjudicator (`typesafe-sdk`, `jev-latest`) only for `unknown` / exception / C5 disagreement
- Confidence-gate supervisor actions; API failure → `needs_review`
- Implement Explanation Agent (LLM) plus Jev citation check
- Author 20 scripted scenarios covering C1–C7
- Unit tests for each conflict type, including “hard hit never calls Jev”
- Confusion cases: authorized overtime, escort exception, sensor false positive
- Ablate rules-only vs Jev vs LLM adjudicator on the same filtered state

Scenario format:

```json
{
  "id": "S12_residual_after_clearance",
  "time": "21:10",
  "graph_patch": {"LAB_A.status": "cleared"},
  "scene_text": "A person in a blue coat is standing behind the bench in LAB_A.",
  "residual": [],
  "expected_alert": "C4_residual_presence"
}
```

Exit criteria:

- ≥90% correct on scripted conflicts
- Explanations mention zone, policy, and evidence
- Layout-change scenarios work without touching vision
- Hard policy hits make zero Jev/LLM adjudicator calls
- Jev kept only if it improves held-out Suite A accuracy–cost vs rules-only

Deliverable: `stage1_text_reasoning` + scenario pack v1.

This is the most important scientific prototype. If this fails, Isaac Sim will not save the project.

---



### Stage 2 — VLM perception on images (1–2 weeks)

**Goal:** replace mock scene text with structured VLM output.

Work:

- Image input pipeline (folder of frames or webcam)
- Perception Agent prompt → forced JSON schema
- Optional person detector first, then VLM on crops (recommended)
- Map people to zones using camera-to-zone calibration table (manual first)
- Keep residual sensors mocked
- Compare VLM-only vs detector+VLM

Prompt pattern:

```
You are the Perception Agent.
Return ONLY valid JSON matching schema X.
Do not identify private individuals by name.
Describe clothing, count, activity, and likely zone.
If uncertain, say so in limitations.
```

Data:

- Still images of indoor spaces
- Generated images of rooms with 0–3 people
- A few public indoor frames
- Manual zone labels

Exit criteria:

- Stable JSON from VLM on 50 images
- Person count accuracy usable (≥80% on simple scenes)
- Policy conflicts still fire when the VLM output is injected into Stage 1 graph

Deliverable: `stage2_vlm_perception`.

---



### Stage 3 — Tracking, identity hypotheses, residual fusion (2–3 weeks)

**Goal:** move from single frames to presence over time.

Work:

- ByteTrack / BoT-SORT on person boxes
- Track-to-zone assignment
- Identity is a *hypothesis*, not a biometric claim:
  - `unknown`
  - `role_from_access_log`
  - `same_track_as_before`
- Residual event bus:
  - `vibration_detected`
  - `door_opened`
  - `badge_scan`
  - `zone_cleared`
- Fusion rule for C5 (vision empty, residual not empty)
- Short clips (10–60 seconds), not full days

Do **not** implement production face recognition. If a face crop is used, treat it as an attribute source (visible/occluded, clothing, role cue), not a legal identity.

Exit criteria:

- Tracks persist across 3+ cameras or 3+ frames
- Residual-only presence creates an alert
- Residual + visual agreement suppresses false residual noise (basic)

Deliverable: `stage3_tracking_fusion`.

---



### Stage 4 — Dynamic layouts + explainable operator loop (2 weeks)

**Goal:** satisfy RQ2 and RQ4 in a usable demo.

Work:

- UI or CLI to add/remove temporary zones live
- Recompute legal paths after graph edit
- Alert console:
  - conflict type
  - evidence snippets
  - current graph view
  - “accept / dismiss / needs review”
- Explanation quality rubric
- Versioned graph playback (“what did the system believe at t=21:04?”)

Exit criteria:

- Demo: create temporary zone → person crosses it → alert + explanation
- Demo: mark zone cleared → residual track remains → alert
- Operator can dismiss and the decision is logged

Deliverable: `stage4_demo` suitable for a supervisor meeting or paper figure.

---



### Stage 5 — Higher-fidelity simulation (optional, 3–6 weeks)

**Goal:** visual realism and controlled multi-camera data. Use only after Stages 1–4 work.

#### 5A. Cheap high-fidelity (preferred first)

- Public video anomaly datasets + injected presence labels
- Screen-recorded Unity / Godot indoor walkthroughs
- Multi-view image sequences with known zone maps



#### 5B. NVIDIA Isaac Sim / Omniverse

Use Isaac Sim when you need:

- photoreal indoor multi-camera feeds
- known camera extrinsics
- digital humans moving on paths
- layout edits inside a USD stage
- ground-truth occupancy that is otherwise expensive to label

Isaac Sim notes for this project:

- Built on Omniverse + OpenUSD
- Strong RGB / depth camera simulation and live streaming
- Warehouse / indoor digital-twin examples exist
- People simulation exists but is robot-first, not a full crowd engine
- Residual sensors (vibration, acoustic) still need mocking
- Hardware: plan for RTX-class GPU, 32 GB+ RAM; 16 GB VRAM is a practical floor

Isaac Sim work package:

1. Build one floor with 6–8 zones
2. Place 3–4 cameras with known zone coverage
3. Script 5 digital-human paths (authorized + unauthorized)
4. Stream frames to FastAPI Perception Agent
5. Trigger layout change mid-episode (temporary barrier)
6. Export ground-truth occupancy for evaluation

Exit criteria:

- Same agent stack consumes simulated cameras with no code rewrite except the ingest adapter
- At least 3 conflict types reproduced in simulation

Deliverable: `stage5_sim_adapter` + 1 reproducible scene.

---



### Stage 6 — Controlled real-world pilot (ethics-gated)

**Goal:** evidence for RQ5, not a product launch.

Minimum viable pilot:

- One corridor + one room
- 1–2 cameras already owned by the institution
- Synthetic / consented participants or empty-building tests first
- Access logs mocked or delayed, not live production identity
- Data retention limits, no public face gallery, no name publishing

Required before capture:

- Ethics / IRB or institutional approval
- Informed consent text
- Storage and deletion policy
- Decision: no persistent biometric templates unless separately approved

Exit criteria:

- Protocol paper appendix
- Small labeled set
- Qualitative failure analysis (occlusion, lighting, crowded frames)

---



## 8. Evaluation Plan



### 8.1 Metrics that match the proposal

Do not report only classic video-anomaly AUC.


| Question                        | Metric                                                     |
| ------------------------------- | ---------------------------------------------------------- |
| Detection of presence conflicts | Precision / recall / F1 per conflict type C1–C7            |
| Residual vs vision-only         | ΔF1 when residual stream is added                          |
| Dynamic layout robustness       | F1 before vs after graph edit                              |
| Explanation quality             | human 1–5 rubric: correctness, evidence use, actionability |
| Adjudicator cost                | Jev vs LLM vs rules-only F1, latency, call count           |
| Latency                         | time from frame to alert                                   |
| Stability                       | JSON validity rate, track ID switches, Jev fail-safe rate  |




### 8.2 Scenario suites

**Suite A — Scripted symbolic (Stage 1)**  
20–40 authored conflicts. Gold labels exact.

**Suite B — Image / short-clip (Stages 2–3)**  
50–200 samples. Manual zone + conflict labels.

**Suite C — Layout change (Stage 4)**  
Same visual episode, two graph versions. System must change decision.

**Suite D — Simulation / real pilot (Stages 5–6)**  
Smaller set, higher realism, ethics constrained.

### 8.3 Baselines

1. Vision-only VLM: “is anything unusual?”
2. Detector + rules, no VLM
3. VLM + rules, no multi-agent supervisor
4. Full system: rules + Jev on ambiguous cases + LLM explanations + Jev citation check

Adjudicator ablations of (4), same evidence: (4a) rules-only (`unknown` → `needs_review`); (4b) Jev; (4c) LLM adjudicator. Keep Jev only if it wins the accuracy–cost frontier on held-out Suite A.

The paper story is: **context + dynamic spatial state + residual fusion beats generic visual anomaly prompts.** Jev is a cost/uncertainty tool, not the novelty claim.

### 8.4 Explanation rubric

Score 1–5 on:

1. Names the correct zone and time
2. Names the violated rule
3. Points to evidence (camera / residual / clearance)
4. Does not invent identity
5. Suggests a sane next action

Use a second LLM-as-judge only after a human calibration set of 20 explanations. Record Jev citation-check labels as an auxiliary score, not as a replacement for the human rubric.

---



## 9. Repository and Module Layout

```
presence-anomaly/
  README.md
  docs/
    implementation-plan.md
    schemas.md
    ethics.md
  configs/
    zones.yaml
    policies.yaml
    cameras.yaml
    scenarios/
  src/
    state/
      world_state.py
      schemas.py
    spatial/
      graph.py
      updates.py
    agents/
      supervisor.py
      perception.py
      tracking.py
      spatial.py
      policy.py
      residual.py
      anomaly.py
      jev_adjudicator.py
      explanation.py
    ingest/
      images.py
      video.py
      mock.py
      isaac_adapter.py
    eval/
      metrics.py
      rubrics.py
  tests/
    test_conflicts.py
    test_graph_updates.py
    test_schemas.py
    test_jev_gating.py
  notebooks/
    demo_stage1.ipynb
    demo_stage4.ipynb
```

---



## 10. Prompt and Safety Rules for Agents

- Perception never outputs real names unless an approved ID source already attached that name.
- Prefer clothing, role cues, track IDs.
- If confidence < threshold, emit `needs_review` rather than a hard alert.
- Jev never sees images, raw clocks, or the full graph; only filtered flags and notes.
- Jev API failure or low confidence is `needs_review`, never silent-clear and never a hard alert.
- Jev cannot override an explicit policy `prohibited` / `permitted`.
- Supervisor may silence repeat alerts for the same track/zone/type within a cooldown.
- All prompts require JSON. Repair node retries once, then fails safe.
- Log evidence IDs so explanations are auditable.

---



## 11. Suggested Timeline (full path)


| Week  | Focus                                               | Stage |
| ----- | --------------------------------------------------- | ----- |
| 1     | Repo, schemas, graph, stub supervisor               | 0     |
| 2–3   | Scripted conflicts, policy engine, explanations     | 1     |
| 4–5   | VLM JSON perception, detector optional              | 2     |
| 6–8   | Tracking + residual fusion                          | 3     |
| 9–10  | Dynamic zones + operator demo                       | 4     |
| 11–14 | Isaac Sim or cheaper simulated multi-cam (optional) | 5     |
| later | Ethics-approved limited capture                     | 6     |


A defensible research prototype exists at the end of **Week 10** even if Isaac Sim is never used.

Minimum publishable software claim:

> A multi-agent system that detects policy-aware presence conflicts on a live spatial graph and explains them, including residual-presence and layout-change cases.

---



## 12. Risks and Mitigations


| Risk                            | Impact                         | Mitigation                                                         |
| ------------------------------- | ------------------------------ | ------------------------------------------------------------------ |
| VLM JSON drift                  | pipeline breaks                | Pydantic validation + repair node                                  |
| Jev API outage / low confidence | missed or delayed alerts       | fail to `needs_review`; never silent-clear                         |
| Jev date/count errors           | wrong after-hours or occupancy | compute clocks and counts in code; send booleans only              |
| Jev used as VLM                 | no images supported            | keep detector + VLM for perception                                 |
| VLM identity hallucination      | ethics / false alerts          | track IDs only; no name output; Jev `invents_identity` Noul        |
| Face recognition temptation     | legal / ethics                 | out of scope unless separately approved                            |
| Isaac Sim hardware / time sink  | delays core claims             | keep it Stage 5 optional                                           |
| Residual sensors unavailable    | RQ3 blocked                    | mock first; treat fusion as first-class even with synthetic events |
| Crowded scenes                  | tracks collapse                | start with 0–3 people scenes                                       |
| Dynamic graph bugs              | false layout conflicts         | versioned snapshots + unit tests                                   |
| Explanation fluff               | weak RQ4                       | force evidence IDs into the prompt                                 |


---



## 13. Ethics, Privacy, and Scope Limits

This is a monitoring research system. Treat it as sensitive.

Required practices:

- No scraped public faces as an identity gallery
- No covert recording
- Minimize stored video; prefer metadata + sampled evidence frames
- Separate “research prototype” from any live security deployment claim
- Document dual-use risk: presence conflict detection can be misused for intrusive workplace surveillance
- University / facility approval before Stage 6

Research framing should emphasize **operational safety and policy consistency**, not covert identification of strangers.

---



## 14. Deliverables



### Scientific

- Multi-agent architecture for contextual presence conflicts
- Dynamic spatial-graph update method
- Residual + vision fusion protocol
- Evaluation suite for presence conflicts (not generic VAD)
- Explanation quality protocol



### Practical

- Running Stage 4 demo
- Scenario pack with gold labels
- Technical documentation and schemas
- Optional Isaac Sim scene pack
- Draft paper outline + figures from the demo



### Paper-ready figures to produce early

1. Architecture diagram
2. Spatial graph before/after temporary zone
3. Example alert with evidence
4. Ablation table: vision-only vs +policy vs +residual vs +dynamic graph
5. Failure cases (occlusion, authorized exception, sensor noise)

---



## 15. Immediate Next Actions

Do these in order this week:

1. Freeze the zone map (8 zones is enough).
2. Write `policies.yaml` for those zones.
3. Implement world-state + NetworkX graph.
4. Implement Stage 1 supervisor with mocked perception, deterministic policy, and Jev only on ambiguous cases.
5. Author 10 scenarios: 2 residual, 2 after-hours, 2 temporary-zone, 2 access-denied, 2 negatives.
6. Only after those pass, connect a VLM.

---



## 16. One-Page Architecture Summary

**Ingest** frames or mocks → **detect/track people** → **VLM structures the scene** → **spatial graph assigns zone** → **policy computes authorized presence in code** → **hard hit: emit decision** / **ambiguous: Jev next_action + Nouls** → **supervisor confidence-gates** → **LLM writes the operator note** → **Jev citation check**.

That is the system. Everything else is fidelity.

---



## Appendix A — Example Stage 1 Scenario Pack (starter)



### S01 After-hours lab

- Time: 21:20
- Zone: LAB_A allowed 08:00–18:00 for `staff_lab`
- Scene: one person in lab coat inside LAB_A
- Expected: C2 schedule–presence conflict



### S02 Cleared room residual

- Time: 20:50
- Event: LAB_A status set `cleared` at 20:41
- Scene: person behind bench
- Expected: C4 residual presence



### S03 Temporary event boundary

- Graph patch: add zone `EVENT_HOLD` blocking CORRIDOR_1 → LOBBY
- Scene: person walks that path after the patch
- Expected: C6 dynamic-layout conflict



### S04 Residual only

- Scene text: empty room
- Residual: vibration in LAB_A
- Status: cleared
- Expected: C5 hidden / vision-missed presence



### S05 Negative control

- Time: 10:15
- Authorized staff in LAB_A
- Expected: no alert

---



## Appendix B — Isaac Sim Decision Gate

Start Isaac Sim only if all are true:

- Stage 1 conflict tests pass
- Stage 2 JSON perception is stable
- You have an RTX GPU (or cloud instance) available for days, not hours
- You need multi-camera photoreal data that cheaper methods cannot provide
- A student / collaborator can own the USD scene so the agent work does not stall

If any item is false, stay on scripted + image + short-clip evaluation. The current simulation is **V01–V03** ([path.md](path.md)). If this gate later passes, Isaac is a **camera ingest adapter only**: frames into `perceive_image`, then the same policy + Jev split. Do not rewrite policy or Jev. Do not send captions to Jev to pick C1–C7.

---



## Appendix C — Definition of Done for a First Prototype

The first prototype is done when a single command:

```
python -m src.demo --suite stage1
```

prints, for each scenario, either `ALERT <type> <explanation>` or `CLEAR`, matching gold labels on the starter pack, with traces written to disk.

That is enough to iterate the research claims.