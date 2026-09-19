from __future__ import annotations

import base64
import json
import re
from pathlib import Path
from typing import Any

from app.config import ROOT, settings
from app.logging import log
from app.schemas import PerceptionOutput
from app.spatial.graph import load_yaml

ALLOWED_MODES = {"vlm_full", "detector", "detector_vlm"}

IDENTITY_KEYS = {"name", "full_name", "identity", "person_name", "legal_name", "real_name"}
SCHEMA_HINT = """{
  "camera_id": "string",
  "timestamp": "HH:MM",
  "people": [
    {
      "local_id": "p1",
      "attributes": {"clothing": "string"},
      "activity": "string",
      "zone_guess": "ZONE_ID_or_null"
    }
  ],
  "scene_summary": "string",
  "confidence": 0.0,
  "limitations": ["string"]
}"""


def load_cameras() -> dict[str, str]:
    cfg = load_yaml(settings.config_dir / "cameras.yaml")
    out: dict[str, str] = {}
    for cam_id, spec in (cfg.get("cameras") or {}).items():
        out[cam_id] = spec["zone"] if isinstance(spec, dict) else str(spec)
    return out


def zone_for_camera(camera_id: str | None) -> str | None:
    if not camera_id:
        return None
    return load_cameras().get(camera_id)


def fail_safe(camera_id: str | None, timestamp: str | None, reason: str) -> dict[str, Any]:
    """Empty occupancy. Never invent a person."""
    cam = camera_id or "cam_unknown"
    return {
        "camera_id": cam,
        "timestamp": timestamp or "12:00",
        "people": [],
        "scene_summary": "Perception failed; occupancy unsupported.",
        "confidence": 0.0,
        "limitations": [reason],
        "track_ids": [],
        "frame_count": None,
    }


def _strip_identity(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _strip_identity(v) for k, v in value.items() if k.lower() not in IDENTITY_KEYS}
    if isinstance(value, list):
        return [_strip_identity(v) for v in value]
    if isinstance(value, str):
        return re.sub(r"\b(named|name is|called)\s+[A-Z][a-z]+\b", "unspecified", value)
    return value


def _parse_json(raw: str) -> dict | None:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?", "", text, flags=re.I).strip()
        text = re.sub(r"```$", "", text).strip()
    try:
        data = json.loads(text)
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.S)
        if not match:
            return None
        try:
            data = json.loads(match.group(0))
            return data if isinstance(data, dict) else None
        except json.JSONDecodeError:
            return None


def apply_calibration(perception: dict[str, Any], camera_id: str | None = None) -> dict[str, Any]:
    cam = camera_id or perception.get("camera_id") or "cam_unknown"
    perception["camera_id"] = cam
    zone = zone_for_camera(cam)
    if zone:
        for person in perception.get("people") or []:
            if isinstance(person, dict):
                person["zone_guess"] = zone
    return perception


def validate_perception(payload: dict[str, Any], camera_id: str | None, timestamp: str | None) -> dict[str, Any]:
    cleaned = _strip_identity(payload)
    if timestamp and not cleaned.get("timestamp"):
        cleaned["timestamp"] = timestamp
    if camera_id:
        cleaned["camera_id"] = camera_id
    model = PerceptionOutput.model_validate(cleaned)
    return apply_calibration(model.model_dump(), camera_id or model.camera_id)


def resolve_image_path(image_path: str) -> Path:
    path = Path(image_path)
    if not path.is_absolute():
        path = ROOT / path
    return path


def resolve_mode(scenario: dict[str, Any] | None = None, mode: str | None = None) -> str:
    raw = (mode or (scenario or {}).get("perception_mode") or settings.perception_mode or "vlm_full").strip()
    return raw if raw in ALLOWED_MODES else "vlm_full"


def _with_mode(perception: dict[str, Any], mode: str, box_count: int | None = None) -> dict[str, Any]:
    perception["perception_mode"] = mode
    perception["box_count"] = box_count if box_count is not None else len(perception.get("people") or [])
    return perception


def _people_from_boxes(
    boxes: list[dict[str, Any]],
    descriptions: list[dict[str, str]] | None = None,
) -> list[dict[str, Any]]:
    people = []
    for i, box in enumerate(boxes):
        desc = (descriptions or [None] * len(boxes))[i] or {}
        people.append(
            {
                "local_id": f"p{i + 1}",
                "attributes": {
                    "clothing": desc.get("clothing") or "unspecified",
                    "box_conf": box.get("conf"),
                },
                "activity": desc.get("activity") or "present",
                "zone_guess": None,
            }
        )
    return people


def _crop_box(path: Path, xyxy: list[float], pad: int = 12) -> Path | None:
    try:
        import tempfile

        from PIL import Image
    except Exception:  # noqa: BLE001
        return None
    image = Image.open(path).convert("RGB")
    width, height = image.size
    x1, y1, x2, y2 = (int(v) for v in xyxy)
    x1 = max(0, x1 - pad)
    y1 = max(0, y1 - pad)
    x2 = min(width, x2 + pad)
    y2 = min(height, y2 + pad)
    if x2 <= x1 or y2 <= y1:
        return None
    handle = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    image.crop((x1, y1, x2, y2)).save(handle.name, format="PNG")
    handle.close()
    return Path(handle.name)


def perceive_from_fixture(fixture: dict[str, Any], camera_id: str | None, timestamp: str | None) -> dict[str, Any]:
    try:
        out = validate_perception(fixture, camera_id, timestamp)
        return _with_mode(out, "fixture")
    except Exception as exc:  # noqa: BLE001
        log.warning("perception_fixture_invalid", error=str(exc))
        return _with_mode(fail_safe(camera_id, timestamp, f"invalid_perception_fixture:{exc}"), "fixture", 0)


def perceive_detector(path: Path, camera_id: str | None, timestamp: str | None) -> dict[str, Any]:
    from app.agents import detector as detector_agent

    detected = detector_agent.detect_people(path)
    boxes = detected.get("boxes") or []
    skipped = detected.get("skipped_reason") or ""
    limitations = ["detector_count"]
    if skipped:
        limitations.append(skipped)
        return _with_mode(
            fail_safe(camera_id, timestamp, skipped),
            "detector",
            0,
        )
    people = _people_from_boxes(boxes)
    summary = f"{len(people)} person box(es) from detector." if people else "Detector found no person boxes."
    payload = {
        "camera_id": camera_id or "cam_unknown",
        "timestamp": timestamp or "12:00",
        "people": people,
        "scene_summary": summary,
        "confidence": min((b.get("conf") or 0.0) for b in boxes) if boxes else 0.0,
        "limitations": limitations,
    }
    return _with_mode(validate_perception(payload, camera_id, timestamp), "detector", len(boxes))


def perceive_detector_vlm(path: Path, camera_id: str | None, timestamp: str | None) -> dict[str, Any]:
    from app.agents import detector as detector_agent

    detected = detector_agent.detect_people(path)
    boxes = detected.get("boxes") or []
    skipped = detected.get("skipped_reason") or ""
    limitations = ["detector_vlm"]
    if skipped:
        limitations.append(skipped)
        return _with_mode(fail_safe(camera_id, timestamp, skipped), "detector_vlm", 0)

    descriptions: list[dict[str, str]] = []
    if boxes and not settings.openrouter_api_key:
        limitations.append("missing_openrouter_api_key")
        descriptions = [{} for _ in boxes]
    else:
        for box in boxes:
            crop = _crop_box(path, box["xyxy"])
            desc: dict[str, str] = {}
            if crop is None:
                limitations.append("crop_failed")
            else:
                raw = _call_vlm(
                    crop,
                    camera_id,
                    timestamp,
                    repair=None,
                    crop=True,
                )
                parsed = _parse_json(raw) if raw else None
                if isinstance(parsed, dict):
                    desc = {
                        "clothing": str(parsed.get("clothing") or "unspecified"),
                        "activity": str(parsed.get("activity") or "present"),
                    }
                else:
                    limitations.append("crop_vlm_unparsed")
                try:
                    crop.unlink(missing_ok=True)
                except OSError:
                    pass
            descriptions.append(desc)

    people = _people_from_boxes(boxes, descriptions)
    summary = (
        f"{len(people)} person box(es); clothing from VLM crops."
        if people
        else "Detector found no person boxes."
    )
    payload = {
        "camera_id": camera_id or "cam_unknown",
        "timestamp": timestamp or "12:00",
        "people": people,
        "scene_summary": summary,
        "confidence": min((b.get("conf") or 0.0) for b in boxes) if boxes else 0.0,
        "limitations": limitations,
    }
    return _with_mode(validate_perception(payload, camera_id, timestamp), "detector_vlm", len(boxes))


def perceive_image(
    image_path: str,
    camera_id: str | None = None,
    timestamp: str | None = None,
    mode: str | None = None,
) -> dict[str, Any]:
    """Live still perception. Fail-safe is empty people, not an invented occupant."""
    from app.agents.explanation import configure_langsmith

    configure_langsmith()
    path = resolve_image_path(image_path)
    resolved = resolve_mode(mode=mode)
    if not path.is_file():
        return _with_mode(fail_safe(camera_id, timestamp, "missing_still"), resolved, 0)
    if resolved == "detector":
        return perceive_detector(path, camera_id, timestamp)
    if resolved == "detector_vlm":
        return perceive_detector_vlm(path, camera_id, timestamp)
    if not settings.openrouter_api_key:
        return _with_mode(fail_safe(camera_id, timestamp, "missing_openrouter_api_key"), "vlm_full", 0)

    raw = _call_vlm(path, camera_id, timestamp, repair=None)
    parsed = _parse_json(raw) if raw else None
    if parsed is None:
        raw = _call_vlm(path, camera_id, timestamp, repair=raw or "")
        parsed = _parse_json(raw) if raw else None
    if parsed is None:
        return _with_mode(fail_safe(camera_id, timestamp, "unparsed_perception_json"), "vlm_full", 0)
    try:
        return _with_mode(validate_perception(parsed, camera_id, timestamp), "vlm_full")
    except Exception as exc:  # noqa: BLE001
        log.warning("perception_invalid", error=str(exc))
        return _with_mode(fail_safe(camera_id, timestamp, f"invalid_perception_json:{exc}"), "vlm_full", 0)


def perceive_clip(scenario: dict[str, Any]) -> dict[str, Any]:
    """Last-frame occupancy from associated tracks. Jev never sees the images."""
    from app.agents.tracking import associate, detect_clip_boxes

    camera_id = scenario.get("camera_id")
    timestamp = scenario.get("time")
    role = scenario.get("role") or "unknown"
    fixture = scenario.get("tracks_fixture")
    if fixture:
        frames = fixture.get("frame_boxes") or []
        assoc = associate(frames, scenario_role=role)
        mode = "tracks_fixture"
        limitations = ["last_frame_occupancy", "tracks_fixture"]
    elif scenario.get("clip_dir"):
        boxed, limits = detect_clip_boxes(scenario["clip_dir"])
        assoc = associate(boxed, scenario_role=role)
        mode = "clip"
        limitations = ["last_frame_occupancy", *limits]
    else:
        raise ValueError("scenario has neither tracks_fixture nor clip_dir")

    people = assoc["people"]
    payload = {
        "camera_id": camera_id or "cam_unknown",
        "timestamp": timestamp or "12:00",
        "people": people,
        "scene_summary": (
            f"{len(people)} track(s) on last of {assoc['frame_count']} frames."
            if people
            else f"No tracks on last of {assoc['frame_count']} frames."
        ),
        "confidence": 1.0 if fixture else 0.5,
        "limitations": limitations,
        "track_ids": assoc["track_ids"],
        "frame_count": assoc["frame_count"],
    }
    try:
        return _with_mode(validate_perception(payload, camera_id, timestamp), mode, len(people))
    except Exception as exc:  # noqa: BLE001
        log.warning("perception_clip_invalid", error=str(exc))
        out = fail_safe(camera_id, timestamp, f"invalid_tracks:{exc}")
        out["frame_count"] = assoc.get("frame_count")
        return _with_mode(out, mode, 0)


def perceive(scenario: dict[str, Any]) -> dict[str, Any]:
    camera_id = scenario.get("camera_id")
    timestamp = scenario.get("time")
    if scenario.get("tracks_fixture") or scenario.get("clip_dir"):
        return perceive_clip(scenario)
    fixture = scenario.get("perception_fixture")
    if fixture:
        return perceive_from_fixture(fixture, camera_id, timestamp)
    image_path = scenario.get("image_path")
    if image_path:
        return perceive_image(
            image_path,
            camera_id=camera_id,
            timestamp=timestamp,
            mode=resolve_mode(scenario),
        )
    raise ValueError("scenario has neither perception_fixture, tracks_fixture/clip_dir, nor image_path")


def _call_vlm(
    path: Path,
    camera_id: str | None,
    timestamp: str | None,
    repair: str | None,
    crop: bool = False,
) -> str:
    try:
        from langchain_core.messages import HumanMessage
        from langchain_openai import ChatOpenAI
    except Exception as exc:  # noqa: BLE001
        log.warning("perception_vlm_import_failed", error=str(exc))
        return ""

    llm = ChatOpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=settings.openrouter_api_key,
        model=settings.openrouter_vision_model or settings.openrouter_model,
        temperature=0,
    )
    if crop:
        prompt = (
            "This crop should contain one person. Return ONLY JSON: "
            '{"clothing":"string","activity":"string"}. '
            "No names. If uncertain, use unspecified.\n"
        )
    else:
        prompt = (
            "You are the Perception Agent.\n"
            "Return ONLY valid JSON matching this schema. No markdown.\n"
            f"{SCHEMA_HINT}\n"
            "Do not identify private individuals by name.\n"
            "Describe clothing, count, activity. Do not guess a legal identity.\n"
            "If uncertain, say so in limitations. If no person is visible, people must be [].\n"
            f"camera_id={camera_id or 'unknown'} timestamp={timestamp or 'unknown'}\n"
        )
    if repair is not None:
        prompt = (
            "Fix this into ONLY valid JSON matching the PerceptionOutput schema. "
            "No markdown. people=[] if occupancy is uncertain.\n"
            f"schema={SCHEMA_HINT}\nbroken={repair[:2000]}"
        )
        msg = llm.invoke(prompt)
        return msg.content if isinstance(msg.content, str) else ""

    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    b64 = base64.b64encode(path.read_bytes()).decode()
    msg = llm.invoke(
        [
            HumanMessage(
                content=[
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
                ]
            )
        ]
    )
    text = msg.content if isinstance(msg.content, str) else ""
    log.info("perception_vlm", chars=len(text), camera=camera_id)
    return text
