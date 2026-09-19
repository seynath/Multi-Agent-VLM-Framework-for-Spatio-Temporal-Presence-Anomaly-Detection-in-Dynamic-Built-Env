"""Stage 2 detector vs VLM count comparison.

Records gold person counts vs three perception modes. Does not compute or claim F1.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from app.agents import detector as detector_agent
from app.agents import perception as perception_agent
from app.config import ROOT, settings

OUT = ROOT / "docs" / "eval" / "stage2-detector.md"
MANIFEST = ROOT / "data" / "stills" / "manifest.json"
MODES = ("detector", "vlm_full", "detector_vlm")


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


def main() -> None:
    items = json.loads(MANIFEST.read_text())
    rows = []
    for item in items:
        path = ROOT / "data" / "stills" / item["file"]
        by_mode = {mode: _count(path, item["camera_id"], mode) for mode in MODES}
        rows.append({"file": item["file"], "gold": item["gold_count"], **by_mode})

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

    def cell(entry: dict) -> str:
        if entry["count"] is None:
            return "—"
        return str(entry["count"])

    lines = [
        "# Stage 2 detector vs VLM person counts",
        "",
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')}",
        "",
        "Synthetic stills with gold **person counts** only. This table is **not** an F1 result.",
        "YOLO on stick figures may count 0 — record that honestly. Missing keys show as skipped.",
        "",
        "| Still | Gold | detector | detector skip | vlm_full | vlm skip | detector_vlm | d+vlm skip |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            "| {file} | {gold} | {d} | {ds} | {v} | {vs} | {dv} | {dvs} |".format(
                file=row["file"],
                gold=row["gold"],
                d=cell(row["detector"]),
                ds=row["detector"]["skipped"],
                v=cell(row["vlm_full"]),
                vs=row["vlm_full"]["skipped"],
                dv=cell(row["detector_vlm"]),
                dvs=row["detector_vlm"]["skipped"],
            )
        )
    lines.extend(
        [
            "",
            "## Counts",
            "",
            f"- Stills: {len(rows)}",
            *[
                f"- Exact count agreement with gold ({mode}): "
                f"{agree[mode]}/{comparable[mode] or 0} comparable"
                for mode in MODES
            ],
            "",
            "Comparable rows exclude skipped modes (missing ultralytics / OpenRouter / parse failure).",
            "Do not report F1 from this table.",
            "",
        ]
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
