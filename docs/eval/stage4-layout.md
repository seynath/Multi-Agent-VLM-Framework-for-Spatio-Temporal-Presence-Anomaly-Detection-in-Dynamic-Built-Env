# Stage 4 layout demo (RQ2)

Same occupancy / hop, different graph version. This table is **not** an F1 result.

Gold labels for L01 and L02 assume the **seed** graph (`zones.yaml`). Operator live edits write `GraphVersion` rows; `POST /runs` uses the latest snapshot as the spatial base.

| Scenario | Graph | Conflict | Action |
|---|---|---|---|
| L01 visitor CORRIDOR_1 → LOBBY | seed (edge open) | none | no_alert |
| L01 same hop | live `close_edge` already applied (not this tick) | C7_path_conflict | alert |
| S03 visitor CORRIDOR_1 → LOBBY | scenario announces `close_edge` this tick | C6_dynamic_layout | alert |
| L02 staff_lab in LAB_A (clip) | seed (not cleared) | none | no_alert |
| L02 same occupancy | live `LAB_A` cleared | C4_residual_presence | alert |

C6 is an **announced** layout patch on the same tick. C7 is a blocked hop on the graph the system already believes. C5 is still verification, not a hidden person.
