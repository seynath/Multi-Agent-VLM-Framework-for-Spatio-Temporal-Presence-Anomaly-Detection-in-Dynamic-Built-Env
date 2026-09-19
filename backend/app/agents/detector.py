from __future__ import annotations

from pathlib import Path
from typing import Any

from app.config import settings
from app.logging import log

COCO_PERSON = 0
_MODEL = None


def detect_people(image_path: str | Path, conf_min: float = 0.25) -> dict[str, Any]:
    """Person boxes only. Fail-safe is zero boxes, never an invented occupant."""
    path = Path(image_path)
    if not path.is_file():
        return {"boxes": [], "skipped_reason": "missing_still"}
    try:
        from ultralytics import YOLO
    except Exception as exc:  # noqa: BLE001
        log.warning("detector_import_failed", error=str(exc))
        return {"boxes": [], "skipped_reason": "missing_ultralytics"}

    global _MODEL
    try:
        if _MODEL is None:
            _MODEL = YOLO(settings.yolo_weights)
        results = _MODEL.predict(source=str(path), verbose=False, conf=conf_min)
    except Exception as exc:  # noqa: BLE001
        log.warning("detector_failed", error=str(exc))
        return {"boxes": [], "skipped_reason": f"detector_error:{exc}"}

    boxes: list[dict[str, Any]] = []
    for result in results:
        if result.boxes is None:
            continue
        for box in result.boxes:
            cls_id = int(box.cls[0]) if box.cls is not None else -1
            if cls_id != COCO_PERSON:
                continue
            xyxy = [float(v) for v in box.xyxy[0].tolist()]
            conf = float(box.conf[0]) if box.conf is not None else 0.0
            boxes.append({"xyxy": xyxy, "conf": conf})
    log.info("detector_boxes", path=path.name, n=len(boxes))
    return {"boxes": boxes, "skipped_reason": ""}
