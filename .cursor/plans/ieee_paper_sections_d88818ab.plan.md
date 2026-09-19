---
name: IEEE Paper Sections
overview: Write an IEEE-styled Markdown first-draft of the research paper covering research topic/aim/objectives/questions, expected outcomes, a survey-style literature review, methodology/architecture, and experimental design—grounded in the existing implementation plan and current related work.
todos:
  - id: extract-proposal
    content: Extract original .docx proposal text if possible and freeze aim/objective/RQ wording against the implementation plan
    status: completed
  - id: collect-citations
    content: Retrieve metadata for ~25–40 papers across VAD, VLM-VAD, multi-agent surveillance, occupancy, spatial graphs, residual sensing, and XAI
    status: completed
  - id: write-ieee-md
    content: Write docs/ieee-paper-first-sections.md with IEEE front matter and Sections I–VI plus bibliography
    status: completed
  - id: consistency-pass
    content: Align conflict types, RQs, architecture, suites, baselines, and metrics across all sections
    status: completed
isProject: false
---

# IEEE First-Draft Paper Sections

Create a new Markdown manuscript at [`docs/ieee-paper-first-sections.md`](docs/ieee-paper-first-sections.md). Style it as an IEEE conference/journal first draft (numbered headings, IEEE in-text citations `[1]`, comparison tables, formal academic prose), not as a project wiki. Keep iterating in Markdown as requested.

Source of truth for claims: [`docs/presence-anomaly-implementation-plan.md`](docs/presence-anomaly-implementation-plan.md). During writing, also extract text from the original `.docx` proposal if the file is readable, and reconcile any aim/RQ wording with that document. Do not invent results; these sections are proposal-grade (methods and design, not experimental findings).

## Document skeleton (IEEE numbering)

**Front matter**
- Title: *A Multi-Agent Vision-Language Framework for Spatio-Temporal Presence Anomaly Detection in Dynamic Built Environments*
- Author/affiliation placeholders
- Abstract (150–200 words): problem (contextual presence conflict, not generic VAD), method (supervisor multi-agent stack + live spatial graph + residual fusion + evidence-grounded explanation), evaluation plan
- Keywords: video anomaly detection, vision-language models, multi-agent systems, occupancy, spatial graphs, explainable AI

**I. Introduction / Research Topic**
- Frame the topic as **contextual presence-conflict detection** in dynamic built environments
- Contrast with pixel-level VAD (running, fighting, loitering)
- Formalize normality as `observed_presence ⊆ expected_presence(zone, time, role, policy, spatial_state)`
- Introduce conflict types C1–C7 from the implementation plan
- End with contributions list (architecture, dynamic graph, residual fusion, presence-conflict eval suite, explanation protocol)

**II. Research Aim, Objectives, and Questions**
Reconstruct and freeze wording from the implementation plan (and the `.docx` if extractable):

- **Aim:** design and evaluate a multi-agent VLM system that detects policy-aware spatio-temporal presence conflicts, including residual presence and layout change, and explains them to an operator
- **Objectives:** (1) multi-agent orchestration with shared world state; (2) dynamic zone graph; (3) residual–vision fusion; (4) evidence-cited NL explanations; (5) presence-conflict evaluation protocol
- **Questions (mapped to plan RQs):**
  - RQ1: Does policy-aware multi-agent reasoning outperform vision-only VLM / detector+rules on C1–C7?
  - RQ2: Can a versioned spatial graph keep decisions consistent after live layout edits?
  - RQ3: Does residual evidence improve hidden/residual presence (C4–C5) over vision-only?
  - RQ4: Are explanations correct, evidence-grounded, and actionable under a human rubric?
  - RQ5: Does the same stack transfer from scripted scenes to higher-fidelity simulation / ethics-gated pilot?

**III. Expected Outcomes / Deliverables**
Split scientific vs practical, taken from plan §14:
- Architecture, graph-update method, fusion protocol, evaluation suite, explanation rubric
- Stage-4 demo, labeled scenario pack, schemas, optional Isaac Sim adapter
- Paper-ready figures: architecture, graph before/after, sample alert, ablation table, failure cases

**IV. Literature Review (survey-style, longest section)**
Write a real survey, not a heading list. Target ~25–40 citations with IEEE numbered references. Organize thematically, then synthesize a gap. During execution, pull abstracts/metadata from arXiv/IEEE pages and cite conservatively (no fabricated page numbers or venues).

Proposed subsections:

1. **Classical and weakly supervised VAD** — reconstruction/prediction, MIL (UCF-Crime lineage), ShanghaiTech / Ped2 / Avenue / XD-Violence / UBnormal; argue that “looks unusual” ≠ policy conflict
2. **VLM/LLM reasoning for VAD** — VadCLIP; AnomalyRuler (rule induction/deduction); VERA; Cerberus (cascaded VLMs + user-defined rules); CSI-VAD; CoReVAD; language-defined open-world VAD. Note: most still score visual abnormality, not access/schedule/clearance state
3. **Multi-agent VLM surveillance** — cascading YOLO + autoencoder + VLM agents; CoAT-style Witness/Detective/Supervisor; occupancy LLM refinement (YOLOv8+LLM HVAC occupancy). Note: agents usually escalate visual suspicion, they do not maintain a policy world-state
4. **Indoor occupancy and occupant-centric buildings** — detection/tracking occupancy pipelines; OCC/HVAC use; privacy limits. Occupancy count ≠ authorized presence
5. **Multi-camera tracking and spatial-temporal graphs** — ByteTrack/BoT-SORT; ReST; indoor GIS+AI MTMCT; non-overlapping camera Re-ID. Graphs are used for association, not for live temporary-zone policy
6. **Access policy, digital twins, and residual sensing** — RBAC/ABAC; building twins; PIR/vibration/door/access-log occupancy; vision–sensor disagreement as a first-class conflict (C5)
7. **Explainable VAD** — natural-language rationales vs evidence-ID grounding; hallucination risk
8. **Gap table and positioning** — one comparison table with columns such as: visual VAD, policy/role/schedule, dynamic layout, residual fusion, multi-agent world state, NL explanation, presence-conflict metrics. This work is the only row intending to cover all of them

Close Section IV with an explicit gap statement that the methodology then answers.

**V. Methodology and System Architecture**
Rewrite plan §§3–6 as IEEE methods prose (not a build log):

- Layered architecture: sensing → specialized agents → supervisor → operator channel
- Shared world-state schema (zones, tracks, policies, evidence, alerts)
- Agent roles: Perception, Tracking/Identity-hypothesis, Spatial, Policy, Residual, Anomaly, Explanation, Supervisor
- Decision rule: expected vs observed presence; XOR residual/vision; cleared-zone occupancy; illegal graph edges
- VLM vs classical CV split (detector/tracker for where/who-continuity; VLM for structured scene + explanation; deterministic policy engine for allowed set)
- Dynamic spatial graph (versioned snapshots, temporary zones, camera rebinding)
- Ethics constraints in methods (no persistent biometrics; track IDs; fail-safe `needs_review`)

Include one architecture figure (Mermaid in Markdown; caption as Fig. 1) and a compact agent-responsibility table.

```mermaid
flowchart TB
  ingest[Cameras_Sensors_Mocks] --> perception[Perception_Agent]
  ingest --> residual[Residual_Agent]
  perception --> tracking[Tracking_Agent]
  tracking --> spatial[Spatial_Agent]
  residual --> world[Shared_World_State]
  spatial --> world
  policy[Policy_Agent] --> world
  world --> anomaly[Anomaly_Reasoning]
  anomaly --> supervisor[Supervisor_Agent]
  supervisor --> explanation[Explanation_Agent]
  explanation --> operator[Operator_UI]
```

**VI. Experimental Design**
Rewrite plan §§7–8 as a replicable study design (no fake scores):

- Independent variables: perception fidelity (text / VLM / detector+VLM), residual on/off, dynamic graph on/off, multi-agent vs single-prompt
- Conflict taxonomy C1–C7 as classes
- Four suites: A scripted symbolic; B image/clip; C same video two graph versions; D optional sim/pilot
- Baselines: (1) vision-only VLM “is this unusual?”; (2) detector+rules, no VLM; (3) VLM+rules, no supervisor; (4) full system
- Metrics: per-type P/R/F1; ΔF1 residual; F1 before/after layout edit; explanation rubric 1–5; latency; JSON validity / ID switches
- Staged fidelity: Stage 1 is the scientific core; Isaac Sim only after Stages 1–4
- Ethics gate for any real capture

**References**
IEEE numbered bibliography for every cited work. Prefer arXiv/IEEE/ACM papers actually retrieved during writing. Mark any citation that could not be fully verified (year/venue) rather than guessing.

## Writing rules
- IEEE voice: third person, numbered sections I–VI, `Fig. 1`, `Table I`
- Literature review synthesizes and contrasts; no paper-by-paper dump
- Keep presence-conflict definition consistent everywhere
- Do not implement code in this pass
- After the draft exists, do a pass for internal consistency (RQ numbering vs later mentions, C1–C7 vs metrics)

## Out of scope for this pass
- Results, discussion, conclusion
- LaTeX/IEEEtran conversion
- Filling author names/affiliations unless already in the `.docx`
