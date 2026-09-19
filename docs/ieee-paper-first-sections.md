# A Multi-Agent Vision-Language Framework for Spatio-Temporal Presence Anomaly Detection in Dynamic Built Environments

**Author(s):** [To be completed]  
**Affiliation(s):** [To be completed]  
**Manuscript type:** IEEE-styled first draft (Sections I–VI)  
**Status:** Proposal-grade; no experimental results are claimed

---

## Abstract

Video anomaly detection (VAD) systems typically flag events that *look* unusual—running, fighting, or loitering—relative to a learned visual prior. In operational facilities, however, many high-stakes failures are *contextual presence conflicts*: a person occupies a zone that contradicts role, schedule, access policy, clearance status, or a recently changed layout. Such conflicts can be visually ordinary and therefore invisible to reconstruction, weakly supervised, and even recent vision-language VAD models. This paper proposes a hybrid multi-agent vision-language framework that treats presence conflict as a decision over uncertain occupancy evidence and time-valid building state. A detector–tracker produces spatial continuity; a vision-language model (VLM) emits structured scene descriptions; residual sensors supply complementary occupancy cues; a versioned spatial graph binds observations to zones; and a deterministic policy monitor evaluates the rules that were valid at event time. Hard policy hits never call a language model. Ambiguous cases (unknown authorization, written exceptions, vision–residual disagreement) are adjudicated by a System One decision model (Jev) that returns typed probabilities rather than generated text [33], [34]. A supervisor may request additional evidence when confidence is low, and an explanation component (a generative LLM) cites the observations, policies, and state versions that support each decision; Jev then checks those citations for faithfulness. The study will evaluate the framework on scripted symbolic episodes, labeled image/clip suites, layout-change pairs that reuse the same visual evidence, and an ethics-gated controlled pilot. Primary outcomes are per-conflict precision, recall, and F1, residual-fusion ΔF1, robustness to delayed graph updates, explanation faithfulness, and decision latency. The aim is to establish when policy-aware multi-agent reasoning improves presence monitoring and when a simpler temporal policy monitor is sufficient.

**Keywords:** video anomaly detection, vision-language models, multi-agent systems, occupancy estimation, spatial graphs, access policy, explainable AI, System One models, built environments.

---

## I. Introduction and Research Topic

### A. Research Topic

The research topic is **spatio-temporal presence anomaly detection in dynamic built environments**: the problem of deciding whether observed occupancy in a building is consistent with the spatial, temporal, and policy context that was valid when the observation occurred. The setting includes laboratories, workplaces, campuses, and temporarily reconfigured event spaces that already contain cameras, access-control events, and, in some cases, complementary occupancy sensors.

The topic is *not* generic visual anomaly detection. Reconstruction and prediction models learn a visual regularity prior and treat large reconstruction or prediction error as evidence of abnormality [1]–[3]. Weakly supervised methods trained on UCF-Crime and related corpora detect violent or rare actions such as fighting, burglary, or accidents [4], [5]. Those problems remain important. They do not answer the operational question that facility managers actually ask: *is this person allowed to be here, now, under the current layout and clearance state?*

A presence conflict can be defined, at a high level, as a durable contradiction between observed occupancy evidence and the presence that facility policy authorizes. Let \(z\) denote a zone, \(t\) an event time, \(r\) a role or credential hypothesis, \(\pi_t\) the policy version valid at \(t\), and \(G_t\) the spatial-graph version valid at \(t\). Write \(\hat{O}(z,t)\) for the occupancy estimate (with uncertainty) and \(A(z,t,r,\pi_t,G_t)\) for the authorized-presence set. A **supported presence conflict** exists when occupancy is sufficiently supported *and* authorization is explicitly violated:

\[
\hat{O}(z,t) \nsubseteq A(z,t,r,\pi_t,G_t).
\]

This statement is stricter than “looks unusual in pixels.” A contractor standing quietly in a server room, a staff member remaining after a lab is declared cleared, or a visitor crossing a newly installed event barrier may all look typical. Conversely, an unusual visual pose is not by itself a policy violation. The research therefore sits at the intersection of computer vision, multi-agent reasoning, occupancy sensing, and intelligent infrastructure, rather than inside classical VAD alone.

### B. Motivation and Problem Statement

Modern facilities already collect the raw ingredients of this decision—camera streams, badge events, clearance logs, and layout records—but they rarely bind those sources into a time-consistent world state. Current systems exhibit five recurring limitations.

1. **Missing policy context.** Appearance-based VAD has no representation of schedules, roles, or access rules [4], [5]. Language-based methods can *describe* a scene [12], [13], but they typically score visual abnormality rather than evaluate an external authorization rule.
2. **Static spatial assumptions.** Most benchmarks freeze camera geometry. Temporary partitions, event zones, renovations, and locked corridors change the legal topology while video appearance may remain almost unchanged.
3. **Vision-only occupancy.** Residual occupancy—a person remaining after a zone is marked cleared, or activity behind occlusion—is poorly observed by cameras. Complementary sensors (door contacts, access logs, PIR, vibration, or mmWave) can disagree with vision; that disagreement is itself an operational signal, not a final identity claim.
4. **Opaque alerts.** Operators need to know *which* zone, *which* rule, and *which* evidence produced an alert. Natural-language VAD explanations can be fluent yet unfaithful [14], [15].
5. **Asynchronous state.** Policies, layouts, calibrations, and observations change on different clocks. Using the latest policy to judge an older observation, or a stale graph to judge a new observation, yields a temporally invalid decision even if perception is correct.

These limitations motivate a framework that reasons jointly over visual evidence, residual sensing, a versioned spatial model, and explicit facility policy, and that explains the resulting conflict to an operator.

### C. Presence-Conflict Taxonomy

Table I lists the conflict categories used throughout this manuscript. Categories C1–C4, C6, and C7 are *policy classes* with defined evidence requirements. Category C5 is an *evidence condition*—possible occupancy despite negative or empty visual observation—and becomes a clearance or access conflict only when occupancy evidence and an active rule jointly support that conclusion. Labels are not mutually exclusive: a person remaining after clearance may also violate an after-hours rule.

**TABLE I**  
PRESENCE-CONFLICT TAXONOMY USED IN THIS STUDY

| Code | Conflict type | Operational example | Required evidence (minimum) |
|---|---|---|---|
| C1 | Role–zone conflict | Contractor in a server room without escort | Occupancy in zone + trusted role/credential (or unknown role under a universal closure rule) |
| C2 | Schedule–presence conflict | Staff in a lab outside authorized hours | Occupancy + time-valid schedule |
| C3 | Access-policy conflict | Badge not valid for the current zone | Occupancy or attempted transition + access rule |
| C4 | Residual presence after clearance | Person remains after a zone is declared cleared | Occupancy + authorized clearance event |
| C5 | Vision–residual disagreement | Residual sensor fires; camera reports an empty scene | Disagreement between usable visual and residual streams (not by itself “hidden intruder”) |
| C6 | Dynamic-layout conflict | Person crosses a newly created temporary boundary | Occupancy/path + time-valid graph patch |
| C7 | Cross-zone path conflict | Movement violates connectivity or one-way rules | Tracked transition + directed legal edges |

Two further distinctions are required. *Observed presence* is an occupancy hypothesis with uncertainty. *Permitted presence* is authorization given trusted attributes and exceptions. *Expected presence* is a schedule-based prediction of likely occupancy; being unexpected is not automatically a violation. *Unknown authorization* is a first-class outcome: an unidentified track must not be silently equated with “denied.” Clothing, a visible face, or a VLM role guess is not a credential.

### D. Contributions

This first-draft manuscript specifies the scientific claim, related-work gap, architecture, and experimental design. The intended contributions of the completed study are:

1. A **hybrid multi-agent architecture** that separates perception, tracking, spatial state, deterministic policy evaluation, residual fusion, and explanation, with a System One model (Jev) used only to adjudicate unresolved cases and to check explanation citations, under a supervisor that may request additional evidence when confidence is low.
2. A **versioned spatial-graph method** that retrieves the graph, policy, and calibration valid at event time, and that treats announced layout edits as a distinct experimental setting from unannounced physical reconfiguration.
3. A **residual–vision fusion protocol** that treats sensor disagreement as possible occupancy or sensor fault, rather than as Boolean proof of a hidden person.
4. An **evaluation protocol** for presence conflicts—including same-video / two-policy pairs and layout-change pairs—rather than frame-level AUC on UCF-Crime-style labels.
5. An **explanation protocol** that requires evidence identifiers (camera frame, residual event, policy ID, graph version) and is scored by a human rubric.

The remainder of the paper is organized as follows. Section II states the aim, objectives, and research questions. Section III lists expected scientific and practical deliverables. Section IV surveys related work and positions the gap. Section V presents the methodology and system architecture. Section VI specifies the experimental design. Results, discussion, and conclusion are out of scope for this draft.

---

## II. Research Aim, Objectives, and Questions

### A. Research Aim

The aim of this research is to **design and evaluate a multi-agent vision-language framework that detects and explains contextual presence conflicts in reconfigurable indoor environments** by combining visual evidence, complementary occupancy sensing, a versioned spatial model, and explicit facility policies.

The aim is operator decision support, not autonomous enforcement, covert identification, or a claim that a building is “cleared” in a legal or safety-certification sense.

### B. Research Objectives

The objectives, aligned with the original proposal and refined for experimental testability, are as follows.

**O1.** Design a multi-agent architecture that coordinates vision-language reasoning, tracking, spatial knowledge, residual sensing, and anomaly decision-making for presence-conflict detection, and compare it against equally informed single-agent and deterministic baselines.

**O2.** Develop methods for modelling and updating a dynamic spatial representation (spatial graph) of built environments that remains valid under announced layout changes and temporary zones, using event-time version lookup.

**O3.** Integrate VLMs with residual multi-modal sensing for robust detection of residual and unauthorized presence, while preserving occupancy uncertainty and distinguishing sensor disagreement from a supported policy violation.

**O4.** Enable explainable detection of spatio-temporal presence conflicts relative to schedules, roles, and access policies, such that each alert cites the evidence, rule, and state versions that produced it.

**O5.** Evaluate the framework on controlled, held-out, and ethics-gated real-world scenarios in terms of detection accuracy, robustness to environmental and layout change, explanation quality, and decision cost.

### C. Research Questions

The research questions retain the original proposal wording. Each question is operationalized by a specific experiment in Section VI.

**RQ1.** How can multi-agent systems effectively coordinate Vision-Language Models and spatial reasoning to detect contextual presence anomalies in built environments?

*Operationalization.* Compare a vision-only VLM prompt, a detector-and-rule pipeline, a single VLM agent with the same tools, and the proposed supervisor-plus-specialists architecture on conflict types C1–C7, holding evidence and observation budget constant. On the proposed architecture, ablate the adjudicator: rules-only, Jev, and a generative LLM, with equal filtered state.

**RQ2.** What mechanisms allow a spatial model of a built environment to remain accurate and useful under dynamic layout changes (temporary zones, renovations, or reconfigurations)?

*Operationalization.* Compare static-graph, latest-state, and event-time lookup under delayed announced edits. Unannounced physical reconfiguration (camera moved, partition appearing without a supplied edit) is treated as a separate extension, not as the first-study claim.

**RQ3.** To what extent does the fusion of vision-language understanding with residual multi-modal sensing improve the detection of residual and unauthorized presence compared to vision-only approaches?

*Operationalization.* Measure recall of C4/C5-related occupancy at a fixed false-alert budget for vision-only, Boolean XOR fusion, and calibrated probabilistic fusion. Residual-only evidence may trigger *verification of possible occupancy*; it does not by itself establish an intruder.

**RQ4.** How can the system generate human-interpretable explanations for detected presence conflicts that support timely operational decision-making?

*Operationalization.* Score template explanations versus constrained VLM explanations on a 1–5 human rubric (zone/time, violated rule, evidence use, identity restraint, actionability), with a blinded operator-judgement study on a calibrated subset. Jev citation-check labels (`supported` / `unsupported` / `review`, `invents_identity`) are recorded as a cheap auxiliary score, not as a substitute for the human rubric.

**RQ5.** How robust is the proposed framework when applied across different scales and types of built environments (e.g., single-floor facilities, multi-building campuses, or temporarily reconfigured spaces)?

*Operationalization for the first study.* Measure degradation on held-out layouts, recording sessions, lighting, and sensor-fault injections within a single floor of six to eight zones. Campus-scale and multi-facility generalization remain future work; a room-scale pilot cannot validate them.

### D. Testable Hypotheses

The corresponding hypotheses may be rejected; negative results will be retained.

- **H1 (RQ1):** Selective specialist verification, with Jev used only on unresolved cases, improves the accuracy–cost trade-off relative to an equally informed single agent, an LLM adjudicator, and a deterministic policy monitor.
- **H2 (RQ2):** Event-time lookup of graph and policy versions reduces errors near state-change boundaries relative to latest-state lookup.
- **H3 (RQ3):** Calibrated residual–vision fusion increases residual-presence recall at the same false-alert budget relative to vision-only detection.
- **H4 (RQ4):** Evidence-grounded explanations improve operator judgement of alert validity without increasing unsupported identity claims.
- **H5 (RQ5):** Performance degrades gracefully on held-out layouts, sessions, lighting, and injected sensor faults within the one-floor study; campus-scale generalization is not hypothesized.

---

## III. Expected Outcomes and Deliverables

### A. Scientific Outcomes

1. A documented multi-agent architecture for contextual presence-conflict detection, with explicit authority limits on each component (perception must not mint legal identity; the VLM must not write authoritative geometry or policy).
2. A versioned spatial-graph update method with valid-time and recorded-time axes, zone lineage under split/merge, and replay of “what the system believed at time \(t\).”
3. Empirical evidence—positive or negative—on residual–vision fusion for residual and occluded occupancy, including calibration and false-alert cost.
4. An evaluation suite and metrics tailored to presence conflicts rather than generic visual anomalies, including same-observable / different-policy pairs.
5. An explanation-quality protocol that scores faithfulness to evidence identifiers rather than linguistic fluency alone.

### B. Practical Deliverables

1. A running prototype through a Stage-4 operator demo: live graph edits, alerts with evidence, accept/dismiss logging.
2. A gold-labeled scenario pack covering C1–C7 plus negative controls (authorized overtime, escort exceptions, sensor false positives).
3. Technical schemas for world state, perception output, and anomaly records.
4. Optional higher-fidelity simulation adapter (Isaac Sim or cheaper multi-camera sequences) used only after scripted and image-level tests pass.
5. Paper-ready figures produced early: architecture diagram; spatial graph before and after a temporary zone; an example alert with evidence; an ablation table; and failure cases (occlusion, authorized exception, sensor noise).

### C. What This Draft Does Not Claim

No detection accuracy, latency, or explanation score is reported here. Thresholds mentioned later (for example, a planning target of \(\geq 90\%\) on scripted Stage-1 conflicts) are **design gates**, not measured results.

---

## IV. Literature Review

Presence-conflict detection sits across several literatures that have developed largely in parallel: classical and weakly supervised VAD, VLM-based VAD and explanation, multi-agent video understanding, indoor occupancy measurement, multi-camera tracking and scene graphs, and access-control / residual sensing. This section surveys those clusters and then states the gap that the proposed study investigates. Overlap with recent multi-agent VAD work is acknowledged explicitly: a supervisor-plus-specialists pattern is no longer novel by itself [20], [21].

### A. Classical and Weakly Supervised Video Anomaly Detection

Early deep VAD learned a model of visual normality from videos that contain only ordinary motion. Hasan *et al.* trained autoencoders on temporal regularity and treated reconstruction residual as an anomaly score [1]. Luo *et al.* combined convolutional LSTMs with reconstruction to remember appearance and motion history, and introduced the ShanghaiTech campus sequences that remain a standard benchmark [2]. Liu *et al.* argued that reconstruction error is an unreliable proxy because a powerful model can reconstruct abnormal frames as well, and instead predicted future frames under spatial and optical-flow constraints [3]. These methods detect deviations from pixel-level or motion-level regularity. They have no access to schedules, credentials, or layout policy.

Weakly supervised VAD shifted the problem toward real surveillance corpora with video-level labels. Sultani, Chen, and Shah formulated multiple-instance ranking on UCF-Crime, a 1,900-video, 13-category corpus of fighting, burglary, accidents, and related events [4]. Tian *et al.* improved MIL robustness with temporal feature-magnitude learning (RTFM) on UCF-Crime, XD-Violence, ShanghaiTech, and UCSD Pedestrian [5]. Wu *et al.* released XD-Violence, a 217-hour audio-visual violence set [6]. Crowd-scene datasets such as UCSD Pedestrian [8] and CUHK Avenue [9] further standardized frame-level AUC as the headline metric. UBnormal later enabled supervised open-set comparison on virtual scenes with disjoint anomaly types in train and test [7].

Two conclusions follow. First, the field has made substantial progress on *visually rare events* in public video. Second, the standard labels and metrics do not encode facility policy. A person walking normally through a restricted doorway is not an UCF-Crime anomaly. Reporting only AUC on those benchmarks would therefore not test the present research questions.

### B. Vision-Language Models for Video Anomaly Detection

Contrastive vision-language pretraining (CLIP) showed that natural language can index visual concepts without task-specific heads [10]. Instruction-tuned multimodal models such as LLaVA then made open-ended visual questioning practical [11]. VAD researchers adapted both ideas.

VadCLIP transfers frozen CLIP to weakly supervised VAD with a dual branch for coarse visual classification and fine-grained language–image alignment, reporting strong AP/AUC on XD-Violence and UCF-Crime [12]. LAVAD (Zanella *et al.*) is training-free: a captioner describes frames, an LLM aggregates temporal context and scores anomalies, and a modality-aligned VLM cleans noisy captions [13]. Direct zero-shot prompting of CLIP or LLaVA is a weak baseline in that work, which is an important caution for any “ask the VLM if this is unusual” system.

A second wave emphasizes *rules and explanation*. AnomalyRuler induces normality rules from few-shot normal references and deducts anomalies with smoothing and rechecking; it is a reasoning method for one-class VAD, not an interface to institutional access policy [14]. VERA verbalizes guiding questions for a frozen VLM and produces explainable scores without parameter updates [15]. Holmes-VAU targets long-term anomaly understanding at clip, event, and video granularity [16]. Cerberus cascades VLMs for real-time detection and allows supervisors to add natural-language constraints such as time-of-day or direction rules [17]. CSI-VAD decomposes environment, object, and time *visual* contexts [18]. CoReVAD performs training-free scoring and description with a single frozen VLM [19].

These methods are the closest vision-language neighbours. Cerberus in particular admits user-defined linguistic constraints, which overlaps the policy idea. The remaining gap is that the “rules” are still predominantly visual regularities or free-text constraints over appearance and motion. They are not time-valid RBAC/ABAC objects bound to a versioned building graph, clearance events, or residual occupancy. A language rule such as “cycling is forbidden at night” is still a statement about visible activity. “This badge is invalid for LAB_A after 18:00 under policy version 12” is a different kind of fact.

### C. Multi-Agent VLM Surveillance and Video Understanding

Multi-agent organization has recently been applied to video anomaly understanding. CoAT (Chain-of-Anomaly Thoughts) maintains a Witness VLM, a Detective LLM, and a Supervisor LLM over a state-of-thoughts graph, then applies an anomaly-focused classification layer [20]. AgenticVAU casts video anomaly understanding as explore–verify among four agents that share an evidence registry [21]. Rehman *et al.* cascade YOLO, a reconstruction autoencoder, and a VLM so that cheap modules handle routine frames and expensive semantic reasoning is invoked only on ambiguous cases [22]. Qaisar *et al.* use LLM refinement on top of YOLOv8 tracking to stabilize indoor occupancy counts for HVAC control [23].

This cluster establishes that (i) specialist agents plus a supervisor can improve video reasoning, (ii) shared evidence memory is a recurring design, and (iii) VLMs can refine occupancy estimates. It does **not** establish that adding agents is automatically a scientific contribution. If C1–C7 can be solved from perfect symbolic inputs by a few deterministic rules, a large agent graph may only add latency and hallucination. The present study therefore treats multi-agent coordination as **RQ1**, to be measured against equally informed baselines, rather than as a novelty slogan.

### D. Indoor Occupancy and Occupant-Centric Buildings

Occupant-centric control (OCC) uses occupancy and preference data to operate HVAC and lighting [29]. Field implementations remain fewer than conceptual studies, and they raise privacy, sensing, and integration issues [29], [30]. Classic occupancy estimation fuses environmental proxies (CO\(_2\), temperature, light) [31]. Vision-based counting is increasingly used for closed-loop HVAC: Qaisar *et al.* show that tracking plus LLM refinement reduces false-unoccupied predictions relative to detection-only pipelines [23].

Occupancy count is not authorized presence. HVAC needs “is the room occupied?” Security and laboratory operations need “is the occupancy permitted under the current rule?” A perfectly accurate people-counter can still miss every C1–C7 conflict. Conversely, a VAD detector that fires on running will miss a quiet unauthorized occupant. The occupancy literature supplies sensing and fusion practice; it does not supply policy-conflict semantics.

### E. Multi-Camera Tracking and Spatial-Temporal Graphs

Reliable zone assignment requires identity continuity over time, which VLMs do not provide. ByteTrack associates almost every detection box, including low-score occluded boxes, and remains a strong tracking baseline [24]. BoT-SORT adds camera-motion compensation and a richer Kalman state [25]. For multi-camera settings, ReST reconfigures spatial and temporal graphs to associate objects across views and frames [26]. Indoor non-overlapping camera systems further couple appearance Re-ID with stochastic transition matrices over building topology [32].

On the mapping side, Hydra constructs and optimizes hierarchical 3D scene graphs online for robot perception [27]. Scene graphs are therefore an established spatial representation. The present work does not claim to invent dynamic graphs. It uses a much thinner structure—zones, directed legal transitions, camera/sensor coverage, clearance status, and valid-time versions—because the decision of interest is policy consistency, not dense semantic reconstruction. A graph used for track association (ReST) or robot navigation (Hydra) is not automatically a graph used for *authorization at event time*.

### F. Access Policy, Digital Twins, and Residual Sensing

Role-based access control (RBAC) is the classical model for mapping roles to permissions [28]. Building operations already maintain schedules, badge rights, and temporary exceptions; they rarely expose those objects to a vision pipeline as first-class, versioned state. Digital-twin and BIM research maintains geometric correspondence, but a complete twin is not required for the first study and should not be claimed unless a maintained physical correspondence is actually implemented.

Residual sensing—PIR, door contacts, badge logs, vibration, acoustic, or mmWave—provides occupancy cues that cameras miss [23], [31]. These signals are noisy. A vibration event in a cleared lab is *possible occupancy or machinery*; a badge-denied event at a door is *an access attempt*, not proof of entry; a missing camera stream is *sensor health*, not “no person.” Fusion rules that treat vision XOR residual as a final anomaly label are therefore invalid as decision rules, though they can be useful as triggers for verification.

### G. Explainable Video Anomaly Detection

AnomalyRuler, VERA, Holmes-VAU, CoReVAD, CoAT, and AgenticVAU all produce natural-language rationales [14]–[16], [19]–[21]. Fluency is not faithfulness. A VLM can name the wrong zone, invent an identity, or cite a policy that was not in force. The relevant evaluation is whether explanations (i) name the correct zone and time, (ii) name the violated rule, (iii) point to stored evidence identifiers, (iv) refrain from inventing identity, and (v) suggest a sane next action. LLM-as-judge is acceptable only after calibration against a human set.

### H. Calibrated Structured Decision Models

Recent System One models such as Jev are trained to return typed answers and calibrated probabilities over a caller-defined question set, rather than generated text [33], [34]. They accept text or JSON state only (not images or video), evaluate Choice, Score, and Noul questions in parallel, and expose confidence that software can use to act or escalate. This is complementary to VLM-based VAD: it does not detect people in pixels, and it does not write operator notes. It is a candidate for *routing and verification* after occupancy and policy have already been computed in code. Using a generative LLM for every next-action decision is therefore not required, and would be a poorer fit for latency, cost, and auditability. Jev remains an empirical component: it is retained only if it improves the accuracy–cost frontier against rules-only and LLM adjudicators on held-out Suite A.

### I. Synthesis, Comparison, and Research Gap

Table II summarizes representative systems against the capabilities required by presence-conflict detection. A filled cell means the cited work *targets* that capability as a first-class design goal, not that the present authors have re-implemented it.

**TABLE II**  
POSITIONING AGAINST REPRESENTATIVE RELATED WORK

| Method | Visual VAD | Policy / role / schedule | Dynamic layout (valid-time) | Residual fusion | Multi-agent world state | NL explanation | Presence-conflict metrics |
|---|---|---|---|---|---|---|---|
| Reconstruction / prediction [1]–[3] | Yes | No | No | No | No | No | No (frame AUC) |
| Weakly supervised VAD [4]–[6] | Yes | No | No | No | No | No | No (AUC/AP) |
| LAVAD [13] | Yes | No | No | No | No | Partial | No |
| AnomalyRuler [14] | Yes | Visual rules only | No | No | No | Yes | No |
| VERA / Holmes-VAU [15], [16] | Yes | No | No | No | No | Yes | No |
| Cerberus [17] | Yes | Linguistic constraints | No | No | No | Partial | No |
| CSI-VAD [18] | Yes | Visual context only | No | No | No | Partial | No |
| CoAT [20] | Yes | No | No | No | Reasoning graph | Yes | No |
| AgenticVAU [21] | Yes | No | No | No | Shared evidence | Yes | No |
| Cascading VLM agents [22] | Yes | No | No | No | Cascade | Partial | No |
| Occupancy + LLM [23] | Count | No | No | Limited | No | No | Occupancy F1 |
| ReST / Hydra [26], [27] | Tracking / mapping | No | Geometric / association | No | No | No | MOT / mapping |
| **This work (intended)** | Support | **Yes** | **Yes (announced edits)** | **Yes** | **Yes (policy world state)** | **Evidence-cited** | **C1–C7 event F1** |

The candidate gap is therefore not “no one has used VLMs, agents, or graphs for video.” Those ingredients exist. The gap is a **temporal, uncertainty-aware presence-conflict decision**: given asynchronous cameras, residual sensors, credentials, and layout/policy updates, retrieve the state that was valid at the observation time, estimate occupancy without collapsing uncertainty, evaluate an explicit authorization rule, request extra evidence only when needed, and explain the result with provenance. Whether multiple VLM agents improve that decision over a deterministic policy monitor with the same inputs is an empirical question (RQ1), not a premise.

---

## V. Methodology and System Architecture

### A. Design Principles

Four principles govern the architecture.

1. **Separate occupancy, identity hypothesis, authorization, and operator action.** A vibration event does not prove a person. A track is not a legal identity. Unknown permission is not denial. An alert is decision support, not enforcement.
2. **Deterministic components own authoritative state.** Graph patches, time-window tests, and policy evaluation are validated services. A System One model (Jev) may adjudicate *ambiguous* cases and check explanation citations [33], [34]. A generative LLM may phrase explanations. Neither model may rewrite geometry or permissions, compare raw clocks, or count occupants.
3. **Event-time consistency.** Every graph, policy, clearance, and calibration record has `valid_from` / `valid_to` (when it applies) and `recorded_at` (when the system learned it). Every observation has `event_time` and `received_at`. Live decisions use only records already received and valid for the event. Later corrections amend; they do not overwrite history.
4. **Fail safe.** Low Jev confidence, a Jev API error, or invalid VLM JSON yields `needs_review` or `unresolved`, not a hard alert. Identity output is restricted to track IDs and trusted credential associations.

### B. Layered Architecture

Fig. 1 shows the processing path. Sensing feeds a perception service and a residual-event bus. Tracking maintains identity *hypotheses*. The spatial service assigns tracks to zones on the current graph version. The policy service computes the authorized-presence set. An occupancy estimator fuses usable visual and residual evidence. Deterministic anomaly rules emit a hard decision when occupancy is supported and authorization is explicitly prohibited or permitted. Only unknown, exception, or vision–residual disagreement cases are sent to Jev. The supervisor applies confidence-gated routing. Explanations are rendered by a generative LLM and cannot change the structured decision; Jev then checks citation faithfulness.

**Fig. 1.** System architecture for policy-aware presence-conflict detection. Jev is invoked only after occupancy and policy flags have been computed in code.

```mermaid
flowchart TB
  ingest[Cameras_Sensors_Mocks] --> perception[Perception_Agent]
  ingest --> residual[Residual_Agent]
  perception --> tracking[Tracking_Agent]
  tracking --> spatial[Spatial_Agent]
  residual --> occupancy[Occupancy_Estimator]
  spatial --> world[Shared_World_State]
  occupancy --> world
  policy[Policy_Agent] --> world
  world --> anomaly[Anomaly_Rules]
  anomaly -->|hard_decision| supervisor[Supervisor_Agent]
  anomaly -->|unknown_or_ambiguous| jev[Jev_Decision]
  jev --> supervisor
  supervisor --> explanation[Explanation_Agent]
  explanation --> citeCheck[Jev_Citation_Check]
  citeCheck --> operator[Operator_UI]
  supervisor -->|request_evidence| perception
  supervisor -->|request_evidence| residual
```

The shared world state is a structured object, not a free-form chat log. It stores zone attributes (status, temporary flag, access roles, neighbors, occupancy tracks), track hypotheses (zone, role/credential hypothesis, last seen, evidence IDs), policy objects with valid-time windows, an append-only event log, and alerts. Agents read and write through a schema. Invalid writes are rejected.

### C. Agent and Service Responsibilities

Table III distinguishes *services* (deterministic, no observation–action loop) from *agents* (bounded goal, tools, and loop). Calling a tracker an “agent” in code does not make it one in the research claim.

**TABLE III**  
COMPONENT ROLES AND AUTHORITY LIMITS

| Component | Kind | Input | Output | Authority limit |
|---|---|---|---|---|
| Perception | Agent | Frame, clip, or mock scene | Structured scene JSON (count, clothing, activity, zone guess, limitations) | No legal names; no role as credential |
| Tracking | Service | Detections over time | Track IDs, zone transitions | Identity is a hypothesis (`unknown`, `role_from_access_log`, `same_track`) |
| Spatial | Service | Layout edits, tracks | Versioned graph + occupancy assignment | Only validated patches modify geometry |
| Policy / schedule | Service | Time, roles, access rules | Authorized-presence set; `{permitted, prohibited, unknown}` | Cannot invent exceptions |
| Residual sensing | Service / mock | Vibration, acoustic, door, badge | Residual events + sensor health | Event \(\neq\) identity or entry proof |
| Occupancy estimator | Service | Visual tracks + residual + health | Occupancy belief and uncertainty | No permission judgement |
| Anomaly rules | Service | World state + time-valid policy flags | Hard `supported conflict` / `permitted` / `no presence`, or `unknown` | Owns explicit authorization; never calls Jev on a hard hit |
| Jev (System One) | Service call | Filtered JSON (precomputed `after_hours`, clearance, occupancy, residual health, exception notes) | Choice `next_action`, Nouls, Score `severity`, confidence | Text/JSON only; no images; no generated text; cannot write policy or graph |
| Supervisor | Agent | Rule output + Jev answers + budgets | Alert, no-alert, `needs_review`, or evidence request | Confidence-gated; cannot overrule an explicit `prohibited` without new trusted evidence |
| Explanation | Agent | Structured decision + evidence IDs | Operator-facing text | Generative LLM may rephrase, not add facts |
| Citation check | Jev call | Explanation + evidence snippets | `supported` / `unsupported` / `review`; Noul `invents_identity` | May flag the note; may not change the decision |

Perception uses a detector (YOLOv8/YOLOv11-class) for boxes, optionally followed by a VLM on crops for structured description [11], [23]. The VLM is asked for JSON conforming to a schema: people list, scene summary, confidence, and limitations. Tracking uses ByteTrack or BoT-SORT [24], [25]. Face crops, if used at all, are appearance attributes (visible/occluded), not a biometric gallery.

### D. Dynamic Spatial Model

A **node** is a zone (room, corridor segment, temporary event area, restricted bay). An **edge** is a legal transition (door, open connection, one-way, timed lock). Node attributes include type, access roles, clearance status, temporary flag, capacity, and attached sensors/cameras. Edge attributes include badge requirement, open window, blocked flag, and expiry.

Physical connectivity is stored separately from permitted movement. A door can be physically open and still forbidden to a role; mixing the two would make a forbidden transition disappear from the model instead of remaining observable and evaluable.

The spatial agent supports live edits required by RQ2:

1. add a temporary zone;
2. remove or merge zones, preserving lineage;
3. close an edge;
4. change clearance status (`occupied` / `cleared` / `unknown`);
5. re-bind cameras after layout change.

Each update writes `spatial_graph_vN` plus a changelog. Anomaly reasoning always uses the graph version valid at the observation timestamp. Three experimental settings are distinguished: **policy change** (geometry fixed, permissions change—the same video can be scored under two policies); **announced geometric change** (an approved polygon or connectivity patch is supplied); and **unannounced physical change** (a partition appears without an edit). Only the first two are in scope for the first study.

A camera-to-room lookup table cannot split two temporary zones inside one view. When calibration allows, person location is projected into floor coordinates; otherwise annotated image polygons are used and their limits reported. Ambiguous assignments remain ambiguous.

### E. Decision Procedure

The core path is:

1. timestamp and ingest observations;
2. detect and track;
3. map tracks to candidate zones on \(G_t\);
4. update occupancy beliefs, including residual evidence and sensor health;
5. retrieve \(\pi_t\) and evaluate authorization in three values: permitted, prohibited, unknown;
6. if occupancy is supported and authorization is explicitly **prohibited** or **permitted**, emit that structured decision **without calling Jev**;
7. if the case is `unknown`, cites a written exception, or is a C5 vision–residual disagreement, send a *filtered* JSON state to Jev (precomputed booleans such as `after_hours`, not raw clocks);
8. apply confidence-gated routing: high-confidence `alert` or `no_alert` is acted on; low confidence or API failure becomes `needs_review`; `request_adjacent_camera` / `request_clip` consume the evidence budget;
9. render an explanation from the structured decision with a generative LLM;
10. run a Jev citation check on the explanation (supported / unsupported / review, plus `invents_identity`).

Jev is not asked to compare timestamps, count people, or invent a policy. Those operations remain in code because System One models are unreliable at arithmetic and date ordering [33]. Time windows are evaluated first; the model sees the result as `after_hours: true`.

One batched Jev request (speculative fan-out) is the default for an ambiguous case:

- **Choice** `next_action`: `alert`, `no_alert`, `needs_review`, `request_adjacent_camera`, `request_clip`.
- **Nouls** (in the same call): `exception_plausible`, `evidence_sufficient`, `residual_likely_noise`, `unknown_role_should_not_deny`, and for C5 `should_request_verification`.
- **Score** `severity`: operator-priority levels (not the authorization verdict).

Confidence thresholds (for example, a higher bar for C1/C3 alerts than for C5 verification) will be **calibrated on Suite A**; they are not claimed accuracy. A C5 Noul may only trigger verification of possible occupancy; it does not establish a hidden person.

High-level rules (not Boolean proofs) include:

- if visual occupancy and residual occupancy disagree and both streams are marked healthy, raise a *verification* candidate (C5 evidence condition);
- if a track’s zone is not in the authorized set for its trusted attributes at time \(t\), raise a policy conflict (C1–C3);
- if zone status is `cleared` and occupancy is supported, raise C4;
- if a track crosses an edge that is forbidden in \(G_t\), raise C6/C7.

Persistence and grace periods are rule-specific. A sustained-occupancy rule may require several observations; a clearly observed prohibited boundary crossing may be instantaneous. Onset and termination conditions are defined before annotation.

The LLM’s job is to **explain**. Jev’s job is to **adjudicate remaining ambiguity and check citations**. Neither is the detector for hard policy hits.

### F. Residual Fusion

The first complementary sensor is chosen after a placement-specific calibration, not by stacking PIR, vibration, acoustic, and mmWave at once. Door contacts and delayed badge logs are the cheapest transition context; PIR is motion-only; vibration/acoustic can fire on machinery; mmWave can track movement independent of appearance but must be tested for stationary people.

A small hidden-state occupancy model (empty vs occupied, with explicit observation reliability) is the baseline fusion method. Missing streams are masked as missing, not as “no person.” Two agreeing cameras are not independent if they share lighting failure modes. VLM prose and detector boxes from the same image are not independent sensors. Synthetic residual events are permitted in Stages 1–3 to test software logic; physical sensing claims require measured data in Stage 6.

### G. Implementation Strategy and Technology Choices

Implementation is staged by fidelity, because the novel claims live in orchestration, spatial state, and policy-aware reasoning rather than in photorealism.

- **Stage 0:** schemas, empty graph, supervisor skeleton, no model calls.
- **Stage 1:** text-only scenes, deterministic policy, and Jev only on `unknown` / exception / C5 disagreement—the scientific prototype. If conflict logic fails here, simulation will not rescue it.
- **Stage 2:** VLM JSON perception on stills, optional detector-first crops.
- **Stage 3:** tracking, identity hypotheses, residual fusion on short clips.
- **Stage 4:** live layout edits and operator loop (RQ2, RQ4).
- **Stage 5 (optional):** higher-fidelity multi-camera simulation.
- **Stage 6 (ethics-gated):** controlled real recordings.

Recommended stack: Python services; LangGraph-style supervisor with inspectable state; Pydantic schemas; NetworkX spatial graph; YOLO-class detector plus ByteTrack/BoT-SORT; TypeSafe `typesafe-sdk` with model `jev-latest` for System One adjudication [33], [34]; cloud or local VLM (Gemini / GPT-4o class, or Qwen2.5-VL via Ollama) for perception JSON and explanation text; FastAPI ingest; SQLite/Postgres world state; a simple operator UI. Isaac Sim is a Stage-5 option, not a day-one environment. Jev requires a server-side API key, is English-primary, and does not accept images.

### H. Ethics and Dual Use

This is a monitoring research system. Required practices: no scraped public-face gallery; no covert recording; minimize stored video in favor of metadata and sampled evidence frames; no persistent biometric templates unless separately approved; institutional ethics approval before Stage 6; dual-use disclosure (presence-conflict detection can be misused for intrusive workplace surveillance). Research framing emphasizes operational safety and policy consistency, not identification of strangers. Perception prompts forbid real names unless an approved ID source already attached that name.

---

## VI. Experimental Design

This section specifies how the research questions will be tested. All numeric targets below are **planning gates**, not achieved results.

### A. Independent Variables and Controls

Independent variables:

- perception fidelity: authored text; VLM on frames; detector + VLM;
- residual stream: off; Boolean disagreement flag; calibrated fusion;
- spatial state: static graph; latest-state lookup; event-time lookup, with optional delay on announced edits;
- architecture: vision-only VLM; detector + rules (no VLM); VLM + rules (single agent, same tools); full supervisor system;
- adjudicator (on the same evidence, after deterministic policy): **rules-only** (never call a model on `unknown`); **Jev**; **generative LLM adjudicator**.

Controls: identical evidence, identical tool access, and a shared maximum observation budget for architecture comparisons (RQ1). The adjudicator factor is the fair test of whether Jev improves the accuracy–cost frontier relative to rules-only and an equally informed LLM. The same video under two policies tests contextual reasoning without confounding appearance (RQ2). Held-out episodes are annotated independently of system development.

### B. Scenario Suites

**Suite A — Scripted symbolic (Stage 1; RQ1, RQ2).**  
Twenty to forty authored episodes with gold labels, covering C1–C7 plus negatives (authorized overtime, escort exception, sensor false positive). Input is scene text, residual events, and graph patches. This suite tests conflict logic without vision. A planning gate is \(\geq 90\%\) exact-type agreement on the development pack; the reported result will use a held-out symbolic pack.

**Suite B — Image / short-clip (Stages 2–3; RQ1, RQ3).**  
Fifty to two hundred samples with manual zone and conflict labels. Compare VLM-only versus detector + VLM. Residual sensors may still be mocked. Planning gates include stable JSON validity and usable person-count accuracy on simple 0–3 person scenes.

**Suite C — Layout and policy pairs (Stage 4; RQ2).**  
The *same* visual episode is evaluated under two graph or policy versions. The system must change its decision when the valid-time state changes, and must not change it under a nuisance edit that does not affect the applicable rule. A delayed-update condition injects the patch after the observation to measure boundary errors and recovery time.

**Suite D — Simulation / ethics-gated pilot (Stages 5–6; RQ5).**  
Smaller, higher-realism set. Minimum real pilot: one corridor and one room, one or two institution-owned cameras, consented or empty-building tests, mocked or delayed access logs, retention limits. Campus-scale claims are out of scope.

Explanations for RQ4 are scored on alerts drawn from Suites A–C (and D if collected), not on a separate unconstrained captioning task. Each scored explanation must be traceable to a structured decision record.

Public VAD footage (UCF-Crime, XD-Violence, ShanghaiTech) may be used only as a perception stress test. It does not supply presence-conflict labels and will not be the primary metric source [4], [6].

### C. Baselines

1. **Vision-only VLM:** “Is anything unusual in this scene?” No policy or graph.
2. **Detector + rules:** boxes, tracks, and a deterministic policy monitor; no VLM.
3. **Single agent:** one VLM/LLM with the *same* tools, graph, residual events, and budget as the proposed system.
4. **Proposed multi-agent system** (rules + Jev on ambiguous cases + LLM explanations + Jev citation check).

Adjudicator ablations of Baseline 4, holding evidence fixed: (4a) rules-only with `unknown` → `needs_review`; (4b) Jev; (4c) LLM adjudicator. Jev is **conditional**: it is kept in the recommended system only if it improves event F1, false alerts, or cost/latency on held-out Suite A. Cookbook confidence cut-offs are examples to calibrate, not claimed operating points.

Baseline 1 shows that generic visual abnormality is the wrong task. Baseline 2 is the strongest engineering alternative and may win; that outcome is scientifically useful. Baseline 3 isolates whether specialization and a supervisor add value beyond tool access (RQ1). Comparing against a generic VLM that cannot see the policy would not be a fair test.

### D. Metrics

Detection is evaluated at **episode / event level**, not only frame-level AUC.

- Precision, recall, and F1 **per conflict type** C1–C7 (multi-label allowed).
- False alerts per monitored hour on naturalistic negatives.
- Residual fusion: ΔF1 (and recall at fixed false-alert rate) when the residual stream is added (RQ3); calibration of occupancy scores (reliability diagrams / ECE).
- Dynamic layout: F1 before versus after graph edit; error rate in a window around the change; recovery time after a delayed patch (RQ2).
- Architecture cost: decision latency, VLM calls, Jev calls, JSON validity rate, track ID switches (RQ1).
- Explanation rubric, scored 1–5 (RQ4):
  1. names the correct zone and time;
  2. names the violated rule;
  3. points to evidence IDs (camera / residual / clearance / graph version);
  4. does not invent identity;
  5. suggests a sane next action.
- Operator study (subset of 20 calibrated explanations, then a blinded set): operator accuracy and decision time for template versus constrained VLM text. LLM-as-judge is used only after human calibration.

Online decisions (using only information received by time \(t\)) are reported separately from retrospective replay with corrected state.

### E. Annotation Semantics

Each episode has onset, offset, policy version, spatial version, evidence references, and one or more conflict labels. Annotators label occupancy, permission, and clearance independently so that C5 disagreement is not force-mapped to “hidden intruder.” Unresolved ground truth is allowed when cameras cannot see a region. Two annotators will label a reliability subset; disagreements go to adjudication.

### F. Staged Fidelity and Stopping Rules

Stage 1 is the scientific core. Isaac Sim or other photoreal simulation starts only if Stage-1 conflict tests pass, Stage-2 JSON perception is stable, GPU time is actually available, and cheaper multi-view data cannot provide the needed ground truth. Stage 6 does not start without ethics approval, consent text, and a deletion policy.

If specialist agents do not improve the accuracy–cost frontier over Baseline 2 or 3, the paper will report a **temporal policy monitor** as the recommended system and retain multi-agent verification as a negative or conditional result. If Jev does not beat rules-only or the LLM adjudicator on held-out Suite A, the paper will report that result and drop Jev from the recommended stack. Either outcome still answers RQ1.

### G. Threats to Validity

- **Construct:** using UCF-Crime-style labels would measure the wrong construct; primary metrics are presence-conflict events.
- **Internal:** leaking future layout knowledge into online decisions; comparing a tool-rich proposed system with a tool-poor baseline.
- **External:** scripted suites overestimate performance; a one-floor pilot does not generalize to campuses (RQ5).
- **Ethics:** residual sensing and cameras are dual-use; results will not be framed as a deployment recommendation.

---

## References

[1] M. Hasan, J. Choi, J. Neumann, A. K. Roy-Chowdhury, and L. S. Davis, “Learning temporal regularity in video sequences,” in *Proc. IEEE Conf. Comput. Vis. Pattern Recognit. (CVPR)*, 2016, pp. 733–742.

[2] W. Luo, W. Liu, and S. Gao, “Remembering history with convolutional LSTM for anomaly detection,” in *Proc. IEEE Int. Conf. Multimedia Expo (ICME)*, 2017, pp. 439–444.

[3] W. Liu, W. Luo, D. Lian, and S. Gao, “Future frame prediction for anomaly detection—A new baseline,” in *Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR)*, 2018, pp. 6536–6545.

[4] W. Sultani, C. Chen, and M. Shah, “Real-world anomaly detection in surveillance videos,” in *Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR)*, 2018, pp. 6479–6488.

[5] Y. Tian, G. Pang, Y. Chen, R. Singh, J. W. Verjans, and G. Carneiro, “Weakly-supervised video anomaly detection with robust temporal feature magnitude learning,” in *Proc. IEEE/CVF Int. Conf. Comput. Vis. (ICCV)*, 2021, pp. 4955–4966.

[6] P. Wu, J. Liu, Y. Shi, Y. Sun, F. Shao, Z. Wu, and Z. Yang, “Not only look, but also listen: Learning multimodal violence detection under weak supervision,” in *Proc. Eur. Conf. Comput. Vis. (ECCV)*, 2020.

[7] A. Acsintoae *et al.*, “UBnormal: New benchmark for supervised open-set video anomaly detection,” in *Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR)*, 2022, pp. 20143–20153.

[8] W. Li, V. Mahadevan, and N. Vasconcelos, “Anomaly detection and localization in crowded scenes,” *IEEE Trans. Pattern Anal. Mach. Intell.*, vol. 36, no. 1, pp. 18–32, Jan. 2014.

[9] C. Lu, J. Shi, and J. Jia, “Abnormal event detection at 150 FPS in MATLAB,” in *Proc. IEEE Int. Conf. Comput. Vis. (ICCV)*, 2013, pp. 2720–2727.

[10] A. Radford *et al.*, “Learning transferable visual models from natural language supervision,” in *Proc. Int. Conf. Mach. Learn. (ICML)*, 2021.

[11] H. Liu, C. Li, Q. Wu, and Y. J. Lee, “Visual instruction tuning,” in *Adv. Neural Inf. Process. Syst. (NeurIPS)*, 2023.

[12] P. Wu, X. Zhou, G. Pang, L. Zhou, Q. Yan, P. Wang, and Y. Zhang, “VadCLIP: Adapting vision-language models for weakly supervised video anomaly detection,” in *Proc. AAAI Conf. Artif. Intell.*, vol. 38, no. 6, 2024, pp. 6074–6082.

[13] L. Zanella, W. Menapace, M. Mancini, Y. Wang, and E. Ricci, “Harnessing large language models for training-free video anomaly detection,” in *Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR)*, 2024, pp. 18527–18536.

[14] Y. Yang, K. Lee, B. Dariush, Y. Cao, and S.-Y. Lo, “Follow the rules: Reasoning for video anomaly detection with large language models,” in *Proc. Eur. Conf. Comput. Vis. (ECCV)*, 2024.

[15] M. Ye, W. Liu, and P. He, “VERA: Explainable video anomaly detection via verbalized learning of vision-language models,” in *Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR)*, 2025, pp. 8679–8688.

[16] H. Zhang *et al.*, “Holmes-VAU: Towards long-term video anomaly understanding at any granularity,” in *Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR)*, 2025.

[17] Y. Zheng, X. Shi, J. Chen, and Y. Shu, “Cerberus: Real-time video anomaly detection via cascaded vision-language models,” arXiv:2510.16290, 2025.

[18] D. Kim, C. Oh, A. Cavallaro, and J. Mo, “Context-structured video anomaly detection with large vision-language models,” arXiv:2607.19077, 2026.

[19] H. Lim and Y. Hur, “CoReVAD: A contextual reasoning framework for training-free video anomaly detection,” arXiv:2605.23116, 2026.

[20] P. Domingos, J. Pereira, V. Lopes, J. Neves, and D. Semedo, “Chain-of-anomaly thoughts with large vision-language models,” arXiv:2512.20417, 2025.

[21] Y. Duan *et al.*, “AgenticVAU: Multi-agent explore–verify reasoning for video anomaly understanding,” arXiv:2608.03779, 2026.

[22] T. Rehman, G. De Gasperis, and A. Shmahell, “Cascading multi-agent anomaly detection in surveillance systems via vision-language models and embedding-based classification,” arXiv:2601.06204, 2026.

[23] I. Qaisar, K. Sun, Q. Jia, and Q. Zhao, “Experimental study on surveillance video-based indoor occupancy measurement for occupant-centric control,” arXiv:2603.26081, 2026.

[24] Y. Zhang *et al.*, “ByteTrack: Multi-object tracking by associating every detection box,” in *Proc. Eur. Conf. Comput. Vis. (ECCV)*, 2022, pp. 1–21.

[25] N. Aharon, R. Orfaig, and B.-Z. Bobrovsky, “BoT-SORT: Robust associations multi-pedestrian tracking,” arXiv:2206.14651, 2022.

[26] C.-C. Cheng, M.-X. Qiu, C.-K. Chiang, and S.-H. Lai, “ReST: A reconfigurable spatial-temporal graph model for multi-camera multi-object tracking,” in *Proc. IEEE/CVF Int. Conf. Comput. Vis. (ICCV)*, 2023.

[27] N. Hughes, Y. Chang, and L. Carlone, “Hydra: A real-time spatial perception system for 3D scene graph construction and optimization,” in *Proc. Robot.: Sci. Syst. (RSS)*, 2022.

[28] R. S. Sandhu, E. J. Coyne, H. L. Feinstein, and C. E. Youman, “Role-based access control models,” *Computer*, vol. 29, no. 2, pp. 38–47, Feb. 1996.

[29] J. Y. Park *et al.*, “A critical review of field implementations of occupant-centric building controls,” *Building and Environment*, vol. 165, Art. no. 106351, Nov. 2019.

[30] W. O’Brien *et al.*, “Introducing IEA EBC Annex 79: Key challenges and opportunities in the field of occupant-centric building design and operation,” *Building and Environment*, vol. 178, Art. no. 106738, 2020.

[31] L. M. Candanedo and V. Feldheim, “Accurate occupancy detection of an office room from light, temperature, humidity and CO2 measurements using statistical learning models,” *Energy and Buildings*, vol. 112, pp. 28–39, Jan. 2016.

[32] P. Zhang, Z. Tao, W. Yang, M. Chen, S. Ding, X. Liu, R. Yang, and H. Zhang, “Unveiling personnel movement in a larger indoor area with a non-overlapping multi-camera system,” arXiv:2104.04662, 2021.

[33] TypeSafe AI, “System One,” TypeSafe documentation, 2026. [Online]. Available: https://docs.typesafe.ai/concepts/system-one

[34] S. Runkle and H. Lovell, “Building a harness with Jev,” LangChain Blog, Sep. 17, 2026. [Online]. Available: https://www.langchain.com/blog/building-a-harness-with-jev

---

*Note on citations.* Conference and journal items [1]–[16], [24], and [26]–[31] were verified against publisher or official open-access pages. Items [17]–[23], [25], and [32] are arXiv records (including 2025–2026 preprints); they are included because they are the closest multi-agent, VLM, occupancy, and indoor multi-camera neighbours, but they should be re-checked in IEEE Xplore and institutional databases before submission. Items [33] and [34] are vendor documentation and a product blog, cited only to identify the System One/Jev interface; they are not peer-reviewed computer-vision results. This literature review is targeted, not a PRISMA systematic review.
