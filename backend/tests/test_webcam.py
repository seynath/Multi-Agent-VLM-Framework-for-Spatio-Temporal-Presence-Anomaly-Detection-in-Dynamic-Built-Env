import base64
from io import BytesIO

import pytest
from PIL import Image

from app.agents import perception as perception_agent
from app.webcam import list_cameras, preview_webcam


def tiny_jpeg_b64() -> str:
    buf = BytesIO()
    Image.new("RGB", (8, 8), (20, 20, 20)).save(buf, format="JPEG")
    return base64.b64encode(buf.getvalue()).decode()


def test_unknown_camera_rejected():
    with pytest.raises(ValueError, match="unknown camera_id"):
        preview_webcam("cam_does_not_exist", tiny_jpeg_b64())


def test_zone_from_cameras_yaml(monkeypatch, tmp_path):
    monkeypatch.setattr("app.webcam.WEBCAM_PATH", tmp_path / "webcam_last.jpg")
    monkeypatch.setattr(perception_agent.settings, "openrouter_api_key", "")
    monkeypatch.setattr(perception_agent.settings, "perception_mode", "vlm_full")
    cameras = {row["id"]: row["zone"] for row in list_cameras()}
    assert cameras["cam_lab_a"] == "LAB_A"
    out = preview_webcam("cam_lab_a", tiny_jpeg_b64(), "21:20")
    assert out["zone"] == "LAB_A"
    assert out["perception"]["people"] == []
    assert "missing_openrouter_api_key" in out["perception"]["limitations"]


def test_identity_keys_stripped(monkeypatch, tmp_path):
    monkeypatch.setattr("app.webcam.WEBCAM_PATH", tmp_path / "webcam_last.jpg")
    monkeypatch.setattr(perception_agent.settings, "openrouter_api_key", "test-key")
    monkeypatch.setattr(perception_agent.settings, "perception_mode", "vlm_full")

    def fake(_path, camera_id, timestamp, repair=None):
        return (
            '{"camera_id":"cam_office","timestamp":"11:00","people":[{"local_id":"p1",'
            '"attributes":{"name":"Ada","clothing":"jacket"},"activity":"standing","zone_guess":"LAB_A"}],'
            '"scene_summary":"A person named Ada is standing.","confidence":0.9,"limitations":[]}'
        )

    monkeypatch.setattr(perception_agent, "_call_vlm", fake)
    out = preview_webcam("cam_office", tiny_jpeg_b64(), "11:00")
    person = out["perception"]["people"][0]
    assert "name" not in person["attributes"]
    assert "Ada" not in out["perception"]["scene_summary"]
    assert person["zone_guess"] == "OFFICE"
    assert out["zone"] == "OFFICE"


def test_missing_still_empty_people():
    out = perception_agent.perceive_image("data/stills/does_not_exist.png", camera_id="cam_office", timestamp="11:00")
    assert out["people"] == []
    assert "missing_still" in out["limitations"]
