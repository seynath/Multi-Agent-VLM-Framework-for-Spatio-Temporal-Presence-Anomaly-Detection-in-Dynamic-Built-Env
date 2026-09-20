"""Local webcam still ingest. One overwrite file. Never invents occupancy."""
from __future__ import annotations

import base64
from io import BytesIO
from pathlib import Path
from typing import Any

from app.agents import perception as perception_agent
from app.config import ROOT

MAX_BYTES = 2_000_000
WEBCAM_NAME = "webcam_last.jpg"
WEBCAM_PATH = ROOT / "data" / "stills" / WEBCAM_NAME
JPEG_MAGIC = b"\xff\xd8\xff"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def list_cameras() -> list[dict[str, str]]:
    return [{"id": cam_id, "zone": zone} for cam_id, zone in perception_agent.load_cameras().items()]


def decode_image_base64(raw: str) -> bytes:
    text = (raw or "").strip()
    if not text:
        raise ValueError("missing image_base64")
    if text.lower().startswith("data:") and "," in text:
        text = text.split(",", 1)[1]
    try:
        data = base64.b64decode(text)
    except Exception as exc:  # noqa: BLE001
        raise ValueError("invalid image_base64") from exc
    if len(data) > MAX_BYTES:
        raise ValueError("image too large")
    if not (data.startswith(JPEG_MAGIC) or data.startswith(PNG_MAGIC)):
        raise ValueError("image must be jpeg or png")
    return data


def write_webcam_still(data: bytes, dest: Path | None = None) -> Path:
    path = dest or WEBCAM_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    from PIL import Image

    image = Image.open(BytesIO(data)).convert("RGB")
    image.save(path, format="JPEG", quality=85)
    return path


def delete_webcam_still(dest: Path | None = None) -> dict[str, Any]:
    """Remove the overwrite still. Empty no-op if already gone. Not a Stage 6 recording."""
    path = dest or WEBCAM_PATH
    existed = path.is_file()
    if existed:
        path.unlink()
    return {"deleted": existed, "still": WEBCAM_NAME}


def preview_webcam(camera_id: str, image_base64: str, timestamp: str | None = None) -> dict[str, Any]:
    cameras = perception_agent.load_cameras()
    if camera_id not in cameras:
        raise ValueError("unknown camera_id")
    data = decode_image_base64(image_base64)
    path = write_webcam_still(data)
    perception = perception_agent.perceive_image(
        str(path),
        camera_id=camera_id,
        timestamp=timestamp or "12:00",
    )
    return {
        "perception": perception,
        "zone": cameras[camera_id],
        "still": WEBCAM_NAME,
    }
