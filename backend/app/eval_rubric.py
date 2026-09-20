"""RQ4 human rubric table. Never invents scores. Not an F1 result. No LLM-as-judge."""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from app.config import ROOT, settings
from app.rubric import AXES, display_mean
from app.spatial.graph import load_yaml

OUT = ROOT / "docs" / "eval" / "rq4-rubric.md"


def load_calibration() -> list[str]:
    path = settings.config_dir / "eval" / "rubric.yaml"
    cfg = load_yaml(path)
    return list(cfg.get("calibration") or [])


def collect_from_db() -> tuple[list[dict], list[dict]]:
    from app.db import SessionLocal
    from app.models import Decision, Episode

    calibration = set(load_calibration())
    db = SessionLocal()
    try:
        rows = (
            db.query(Decision, Episode)
            .join(Episode, Decision.episode_id == Episode.id)
            .filter(Decision.rubric.isnot(None))
            .all()
        )
        latest: dict[str, dict] = {}
        extras: list[dict] = []
        for dec, ep in rows:
            rubric = dec.rubric or {}
            if any(axis not in rubric for axis in AXES):
                continue
            citation = dec.citation or {}
            item = {
                "id": ep.scenario_id,
                **{axis: rubric[axis] for axis in AXES},
                "notes": rubric.get("notes") or "",
                "scored_at": str(rubric.get("scored_at") or ""),
                "citation_label": citation.get("label") or "n/a",
                "invents_identity": citation.get("invents_identity"),
            }
            if ep.scenario_id in calibration:
                prev = latest.get(ep.scenario_id)
                if not prev or item["scored_at"] >= prev["scored_at"]:
                    latest[ep.scenario_id] = item
            else:
                extras.append(item)
        return [latest[sid] for sid in load_calibration() if sid in latest], extras
    finally:
        db.close()


def render_markdown(
    calibration: list[str],
    scored: list[dict],
    extras: list[dict] | None = None,
    *,
    note: str = "",
) -> str:
    extras = extras or []
    by_id = {row["id"]: row for row in scored}
    n = len(scored)
    total = len(calibration)
    lines = [
        "# RQ4 explanation rubric",
        "",
        "Human 1–5 scores on the S01–S20 calibration pack. Jev citation-check is **auxiliary** and is not a substitute for the human score. This table is **not** an F1 result. LLM-as-judge is not used until 20 human scores exist.",
        "",
        f"Scored: **{n} / {total}**.",
    ]
    if n == 0:
        lines.append("Empty pack is valid; **not** a paper result. Means are omitted because n = 0. Scores are never invented.")
    if note:
        lines.append(note)
    lines += ["", "| Scenario | zone_time | rule | evidence | identity | action | mean | citation (aux) |", "|---|---|---|---|---|---|---|---|"]
    for sid in calibration:
        row = by_id.get(sid)
        if not row:
            lines.append(f"| {sid} | — | — | — | — | — | — | — |")
            continue
        mean = display_mean(row)
        lines.append(
            f"| {sid} | {row['zone_time']} | {row['rule']} | {row['evidence']} | {row['identity']} | {row['action']} | {mean} | {row.get('citation_label') or 'n/a'} |"
        )
    lines.append("")
    if n > 0:
        lines += ["## Per-axis means (display only, not a paper metric)", ""]
        for axis in AXES:
            mean = round(sum(int(row[axis]) for row in scored) / n, 2)
            lines.append(f"- `{axis}`: {mean}")
        overall = round(sum(display_mean(row) for row in scored) / n, 2)
        lines += ["", f"- mean of five axes (display-only): {overall}", ""]
    labels = Counter(str(row.get("citation_label") or "n/a") for row in scored)
    lines += [
        "## Citation-check (auxiliary)",
        "",
        "Recorded beside the human score. Cannot replace it. Cannot change the decision action.",
        "",
        "| Label | Count on scored calibration |",
        "|---|---|",
        f"| supported | {labels.get('supported', 0)} |",
        f"| unsupported | {labels.get('unsupported', 0)} |",
        f"| review | {labels.get('review', 0)} |",
        f"| other / n/a | {n - labels.get('supported', 0) - labels.get('unsupported', 0) - labels.get('review', 0)} |",
        "",
    ]
    if extras:
        lines += [
            "## Scored outside the calibration pack",
            "",
            "I/T/R/L (and any other IDs) may be scored but **do not count** toward the 20.",
            "",
            "| Scenario | zone_time | rule | evidence | identity | action | citation (aux) |",
            "|---|---|---|---|---|---|---|",
        ]
        for row in extras:
            lines.append(
                f"| {row['id']} | {row['zone_time']} | {row['rule']} | {row['evidence']} | {row['identity']} | {row['action']} | {row.get('citation_label') or 'n/a'} |"
            )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def write_markdown(path: Path | None = None) -> Path:
    out = path or OUT
    calibration = load_calibration()
    note = ""
    try:
        scored, extras = collect_from_db()
    except Exception as exc:  # noqa: BLE001 — empty pack is the honest fallback
        scored, extras = [], []
        note = f"Database unavailable ({type(exc).__name__}); table left empty rather than inventing scores."
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_markdown(calibration, scored, extras, note=note))
    return out


if __name__ == "__main__":
    dest = write_markdown()
    print(f"wrote {dest}")
