"""Stage 2 leftover: 50-still person-count eval.

Gold is occupancy count, not C1–C7. Does not download public VAD or Kaggle sets.
Does not compute or claim F1. ≥80% is claimed only when a mode has ≥50 comparable rows
and exact-count agreement ≥80%.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from app.agents import detector as detector_agent
from app.agents import perception as perception_agent
from app.config import ROOT, settings

OUT = ROOT / "docs" / "eval" / "count50-detector.md"
PACK = ROOT / "data" / "stills" / "count50"
MANIFEST = PACK / "manifest.json"
MODES = ("detector", "vlm_full", "detector_vlm")
GATE_N = 50
GATE_RATE = 0.80


def load_manifest(path: Path | None = None) -> list[dict]:
    return json.loads((path or MANIFEST).read_text())


def _count(image_path: Path, camera_id: str, mode: str) -> dict:
    if mode == "detector":
        detected = detector_agent.detect_people(image_path)
        skipped = detected.get("skipped_reason") or ""
        n = len(detected.get("boxes") or [])
        return {"count": None if skipped else n, "skipped": skipped or "—"}
    if not settings.openrouter_api_key and mode == "vlm_full":
        return {"count": None, "skipped": "missing_openrouter_api_key"}
    out = perception_agent.perceive_image(
        str(image_path),
        camera_id=camera_id,
        timestamp="12:00",
        mode=mode,
    )
    limitations = out.get("limitations") or []
    skip = next(
        (
            item
            for item in limitations
            if item.startswith("missing_") or "unparsed" in item or item.startswith("detector_error")
        ),
        "",
    )
    if mode == "vlm_full" and skip:
        return {"count": None, "skipped": skip}
    box_count = out.get("box_count")
    n = box_count if box_count is not None else len(out.get("people") or [])
    if mode == "detector_vlm" and skip and n == 0:
        return {"count": None, "skipped": skip}
    return {"count": n, "skipped": skip or "—"}


def build_rows(items: list[dict] | None = None) -> list[dict]:
    rows = []
    for item in items or load_manifest():
        path = PACK / item["file"]
        by_mode = {mode: _count(path, item["camera_id"], mode) for mode in MODES}
        rows.append(
            {
                "file": item["file"],
                "gold": item["gold_count"],
                "camera_id": item["camera_id"],
                **by_mode,
            }
        )
    return rows


def _tallies(rows: list[dict]) -> tuple[dict[str, int], dict[str, int]]:
    agree = {mode: 0 for mode in MODES}
    comparable = {mode: 0 for mode in MODES}
    for row in rows:
        for mode in MODES:
            got = row[mode]["count"]
            if got is None:
                continue
            comparable[mode] += 1
            if got == row["gold"]:
                agree[mode] += 1
    return agree, comparable


def gate_met(agree: dict[str, int], comparable: dict[str, int]) -> bool:
    for mode in MODES:
        n = comparable[mode]
        if n >= GATE_N and agree[mode] / n >= GATE_RATE:
            return True
    return False


def render_markdown(rows: list[dict]) -> str:
    agree, comparable = _tallies(rows)

    def cell(entry: dict) -> str:
        if entry["count"] is None:
            return "—"
        return str(entry["count"])

    lines = [
        "# 50-image person-count pack (Stage 2 leftover)",
        "",
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')}",
        "",
        "Local occupancy stills under `data/stills/count50/`. Gold is person **count** (0–3), not C1–C7. "
        "This table is **not** an F1 result. This is **not** IEEE campus-scale RQ5. "
        "UCF-Crime, XD-Violence, ShanghaiTech, and Kaggle crowd sets **were not downloaded** and are **not** gold.",
        "",
        "These stills are locally authored occupancy figures (featureless heads, no names). "
        "They are **not** a Stage 6 recording. Stick-figure packs cannot support the ≥80% claim; "
        "this table claims ≥80% only when a mode has ≥50 comparable rows and exact-count agreement ≥80%.",
        "",
        "| Still | Camera | Gold | detector | detector skip | vlm_full | vlm skip | detector_vlm | d+vlm skip |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            "| {file} | {cam} | {gold} | {d} | {ds} | {v} | {vs} | {dv} | {dvs} |".format(
                file=row["file"],
                cam=row["camera_id"],
                gold=row["gold"],
                d=cell(row["detector"]),
                ds=row["detector"]["skipped"],
                v=cell(row["vlm_full"]),
                vs=row["vlm_full"]["skipped"],
                dv=cell(row["detector_vlm"]),
                dvs=row["detector_vlm"]["skipped"],
            )
        )
    lines += [
        "",
        "## Counts",
        "",
        f"- Stills: {len(rows)}",
    ]
    for mode in MODES:
        n = comparable[mode]
        hit = n >= GATE_N and n > 0 and agree[mode] / n >= GATE_RATE
        if hit:
            lines.append(
                f"- Exact count agreement with gold ({mode}): {agree[mode]}/{n} comparable — ≥80% **met**"
            )
        else:
            lines.append(
                f"- Exact count agreement with gold ({mode}): {agree[mode]}/{comparable[mode]} comparable"
            )
    detector_gate = any(
        comparable[mode] >= GATE_N
        and comparable[mode] > 0
        and agree[mode] / comparable[mode] >= GATE_RATE
        for mode in ("detector", "detector_vlm")
    )
    if detector_gate:
        lines.append(
            f"- Stage 2 detector count gate: **met** "
            f"(need {GATE_N} comparable rows and ≥{int(GATE_RATE * 100)}% exact count on detector or detector_vlm)."
        )
    else:
        lines.append(
            f"- Stage 2 detector/photograph count gate: **not** claimed "
            f"(need {GATE_N} comparable rows and ≥{int(GATE_RATE * 100)}% on detector or detector_vlm). "
            "vlm_full on synthetic figures is recorded and is not a substitute."
        )
    lines += [
        "",
        "Comparable rows exclude skipped modes (missing ultralytics / OpenRouter / parse failure). "
        "Do not report F1. Do not treat count accuracy as presence-conflict performance.",
        "",
    ]
    return "\n".join(lines)


def write_markdown(path: Path | None = None) -> Path:
    out = path or OUT
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_markdown(build_rows()))
    return out


if __name__ == "__main__":
    dest = write_markdown()
    print(f"wrote {dest}")
