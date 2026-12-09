# Stage 5A multi-camera sequences

**Current simulation.** Known zone map, no Isaac/Omniverse. Same stack as [path.md](../path.md): YOLO/VLM JSON occupancy, then policy names C1–C7; Jev only on unknown/C5. Isaac is Stage 5B after Appendix B (ingest only).

Same agent stack, last-frame occupancy per camera, zones from `cameras.yaml`. This table is **not** an F1 result. Public VAD datasets are not used as a metric source. C5 is verification, not a hidden person.

Gold labels assume the **seed** graph. A live `close_edge` (pytest `apply_patch`, not an announced `graph_patch`) turns V03 into C7.

| Scenario | Graph | Cameras | Ingest | Conflict | Action |
|---|---|---|---|---|---|
| V01_sequence_after_hours_lab | seed | 2 | sequence | C2_schedule_presence | alert |
| V02_sequence_empty_residual | seed | 2 | sequence | C5_vision_residual_disagreement | needs_review |
| V03_sequence_corridor_to_lobby | seed | 2 | sequence | none | no_alert |
| V03_sequence_corridor_to_lobby | close_edge CORRIDOR_1→LOBBY (not this tick) | 2 | sequence | C7_path_conflict | alert |

V01 is a hard policy hit (C2). V02 is Jev-eligible C5. V03 on seed is a legal hop; the same occupancy after a blocked edge is C7, not announced C6.
