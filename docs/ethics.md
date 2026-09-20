# Ethics and data policy

Protocol appendix for this research prototype. **Not** a submitted IRB form. **Not** institutional approval.

This is a **research monitoring** system for contextual presence conflicts. It is not a production access-control product. Role is a hypothesis (`unknown` / `role_from_access_log` / `same_track_as_before`), not a biometric or legal identity.

## Status: no capture has started

**No capture has started.** Stage 6 recordings have not begun.

The operator Webcam view is a **local overwrite** of `data/stills/webcam_last.jpg` only (`backend/app/webcam.py`). That file is gitignored. An operator may delete it (`DELETE /perception/webcam`). It is **not** a Stage 6 recording, not a public stream, and not a face gallery.

## Required practices

- No scraped public-face gallery.
- No covert recording.
- No persistent biometric templates unless separately approved.
- No face recognition or legal identity.
- Minimize stored video in favor of metadata and sampled evidence frames.
- Perception forbids real names unless an approved ID source already attached that name.
- Access logs in any future pilot are mocked or delayed, not live production identity.

## Dual-use

**Dual-use:** presence-conflict detection can be misused for intrusive workplace surveillance. Research framing is operational safety and policy consistency, not identification of strangers.

## Gate before Stage 6 recording

Institutional ethics / **IRB** / **institutional approval** is required **before** any Stage 6 recording. This file is not that approval. Do not start Isaac Sim until Appendix B in the implementation plan.

Minimum future pilot (do **not** run it here): one corridor and one room; one or two institution-owned cameras; consented or empty-building tests; mocked or delayed access logs; retention limits. Campus-scale claims are out of scope.

## Deletion policy

**Current (preview still only):**

- At most one overwrite file: `data/stills/webcam_last.jpg`.
- Capture overwrites that file; it does not append a gallery.
- The operator may delete the still at any time (`DELETE /perception/webcam`).
- If the file is already gone, the delete is empty (no-op).

**If a future capture is IRB-approved:**

- Prefer metadata and sampled evidence frames over full video.
- Delete source video after sampled frames are taken, unless the approval names a longer hold.
- No public gallery. No name publishing. No persistent biometric templates unless separately approved.
- Default retention for sampled frames: delete on request, or at the end of the approved study window, whichever is sooner.

## Consent template (copy-paste)

Use this text only after institutional ethics / IRB / institutional approval. Edit the bracketed fields. This template is not consent until signed under an approved protocol.

---

**Study title:** Contextual presence-conflict detection (research prototype)

**Purpose.** We are testing whether a computer system can flag when a person is in a zone that policy, schedule, or layout says they should not occupy. This is research, not workplace monitoring of you as an employee.

**What you will do.** You may walk through [corridor / room] while [1–2] institution-owned cameras record for up to [duration]. You may decline any take.

**Voluntary.** Participation is voluntary. You may stop at any time without penalty.

**No identification.** We will not run face recognition. We will not publish your name. Role labels in the system are hypotheses, not legal identity. Perception output must not invent real names.

**Retention / deletion.** Source video is deleted after sampled evidence frames, unless the approved protocol says otherwise. You may request deletion of your session’s stills and frames. There is no public-face gallery.

**Risks.** Being on camera; discomfort. Dual-use: similar systems can be misused for intrusive surveillance. This study is limited to consented or empty-building tests.

**Contact.** [researcher name, email]. For complaints: [institutional ethics / IRB office].

**Consent.** I have read this text. I agree to take part.

Name: ______________  Date: ______________  Signature: ______________

---

## Out of this pack

- This file does not start capture.
- This file is not IRB submission.
- 50-image ≥80% person-count is a separate Stage 2 gate and is not claimed here.
- Do not report F1. Do not retune RQ1.
