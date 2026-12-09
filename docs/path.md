# Correct path

Do **not** send image captions to Jev to pick C1–C7. Occupancy is JSON; conflict type is code; Jev is leftovers only.

```
frames / stills / V01–V03  →  YOLO boxes  →  VLM JSON occupancy (no names)
     →  versioned graph  →  evaluate_policy + anomaly_rules  →  C1–C7
     →  Jev only if unknown / C5  →  LLM note  →  Jev citation check
```

Hard `prohibited` / `permitted` **never** call Jev. Citation check cannot change the action. C5 is verification, not a hidden-intruder claim. Role is a hypothesis, not legal identity.

Wrong path: webcam or Omniverse → VLM paragraph → Jev classifies C1–C7.

## Run

```bash
make start
```

UI http://localhost:5173 · API http://localhost:8000/health

- `.env`: `OPENROUTER_API_KEY` (VLM + notes), `TYPESAFE_API_KEY` (Jev), `PERCEPTION_MODE=detector_vlm` (YOLO then VLM on crops). Default weights `yolov8n.pt`.
- Scenarios: S01–S20 (policy + Jev gating), I01–I04 stills, T01–T03 clips, **V01, V02, V03** multi-cam sim.
- Webcam: overwrite `webcam_last.jpg` only. Same tick. See [ethics.md](ethics.md). Not a Stage 6 recording.
- Live graph: close CORRIDOR_1→LOBBY then L01/V03 (C7), or clear LAB_A then L02 (C4).

Eval (not F1; do not retune RQ1): `make eval-rq1` `eval-stage2` `eval-count50` `eval-baseline2` `eval-baseline3` `eval-stage5`.

## Simulation

**Now (Stage 5A):** V01, V02, and V03 are the current simulation — known zone map, same stack, no Omniverse. [eval/stage5-sequences.md](eval/stage5-sequences.md). `make sequences` regenerates frames.

**Later (Stage 5B):** Isaac Sim is NVIDIA Omniverse + OpenUSD. Cameras only. Same YOLO → VLM JSON → **policy** → Jev-if-ambiguous. Do not start until Appendix B in the [implementation plan](presence-anomaly-implementation-plan.md): RTX for days, someone owns the USD scene, photoreal that V01–V03 cannot provide. Residual sensors stay mocked. Adapter ingest only; do not rewrite policy or Jev. Do not use Isaac labels as VAD gold.

Public VAD corpora are not presence-conflict gold.
