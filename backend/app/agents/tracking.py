from __future__ import annotations

from typing import Any

IOU_MIN = 0.3


def iou(a: list[float], b: list[float]) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    if inter <= 0:
        return 0.0
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    denom = area_a + area_b - inter
    return inter / denom if denom else 0.0


def associate(
    frames_of_boxes: list[list[dict[str, Any]]],
    *,
    scenario_role: str = "unknown",
    iou_min: float = IOU_MIN,
) -> dict[str, Any]:
    """Greedy IoU association. Identity is a hypothesis, never a name."""
    next_id = 1
    active: list[tuple[str, list[float]]] = []
    tracks: dict[str, dict[str, Any]] = {}
    last_ids: list[str] = []

    for t, boxes in enumerate(frames_of_boxes):
        used: set[int] = set()
        last_ids = []
        ordered = []
        for i, box in enumerate(boxes):
            xyxy = [float(v) for v in box["xyxy"]]
            best_j, best = None, iou_min
            for j, (_tid, last) in enumerate(active):
                if j in used:
                    continue
                score = iou(xyxy, last)
                if score > best:
                    best, best_j = score, j
            if best_j is not None:
                tid = active[best_j][0]
                used.add(best_j)
            else:
                tid = f"track_{next_id}"
                next_id += 1
                tracks[tid] = {"track_id": tid, "frames_present": [], "last_xyxy": xyxy}
            tracks[tid]["frames_present"].append(t)
            tracks[tid]["last_xyxy"] = xyxy
            last_ids.append(tid)
            ordered.append((tid, xyxy))
        active = ordered

    people = []
    for tid in last_ids:
        rec = tracks[tid]
        persisted = len(rec["frames_present"]) > 1
        if persisted:
            hyp = "same_track_as_before"
        elif scenario_role and scenario_role != "unknown":
            hyp = "role_from_access_log"
        else:
            hyp = "unknown"
        people.append(
            {
                "local_id": tid,
                "attributes": {"role_hypothesis": hyp, "clothing": "unspecified"},
                "activity": "present",
                "zone_guess": None,
            }
        )

    return {
        "tracks": list(tracks.values()),
        "track_ids": last_ids,
        "people": people,
        "frame_count": len(frames_of_boxes),
        "unique_track_count": len(tracks),
    }


def detect_clip_boxes(clip_dir: str) -> tuple[list[list[dict[str, Any]]], list[str]]:
    """Per-frame person boxes. Ultralytics track if available, else detect + later IoU."""
    from pathlib import Path

    from app.agents import detector as detector_agent
    from app.config import ROOT

    path = Path(clip_dir)
    if not path.is_absolute():
        path = ROOT / path
    frames = sorted(p for p in path.glob("*.png") if p.is_file())
    if not frames:
        return [], ["missing_clip_frames"]

    limitations: list[str] = []
    try:
        from ultralytics import YOLO

        from app.config import settings

        model = YOLO(settings.yolo_weights)
        boxed: list[list[dict[str, Any]]] = []
        for frame in frames:
            result = model.track(source=str(frame), persist=True, verbose=False, conf=0.25)
            boxes: list[dict[str, Any]] = []
            if result and result[0].boxes is not None:
                for box in result[0].boxes:
                    cls_id = int(box.cls[0]) if box.cls is not None else -1
                    if cls_id != 0:
                        continue
                    xyxy = [float(v) for v in box.xyxy[0].tolist()]
                    conf = float(box.conf[0]) if box.conf is not None else 0.0
                    boxes.append({"xyxy": xyxy, "conf": conf})
            boxed.append(boxes)
        return boxed, ["ultralytics_track"]
    except Exception as exc:  # noqa: BLE001
        limitations.append(f"track_fallback_iou:{exc.__class__.__name__}")

    boxed = []
    for frame in frames:
        detected = detector_agent.detect_people(frame)
        if detected.get("skipped_reason"):
            limitations.append(str(detected["skipped_reason"]))
        boxed.append(detected.get("boxes") or [])
    return boxed, limitations or ["iou_associate"]
