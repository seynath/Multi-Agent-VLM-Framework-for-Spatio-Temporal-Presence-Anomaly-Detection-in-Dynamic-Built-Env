from app.agents import jev as jev_agent
from app.agents import perception as perception_agent
from app.agents.supervisor import _filtered_state, run_tick
from app.config import ROOT, settings
from app.scenarios import get_scenario


FORBIDDEN = jev_agent.FORBIDDEN_JEV_KEYS


def test_default_perception_mode_is_detector_vlm():
    assert settings.perception_mode == "detector_vlm"
    assert perception_agent.resolve_mode() == "detector_vlm"
    assert perception_agent.resolve_mode(mode="not_a_mode") == "detector_vlm"
    out = perception_agent.perceive_image(
        "data/stills/lab_a_occupied.png",
        camera_id="cam_lab_a",
        timestamp="21:20",
    )
    assert out["perception_mode"] == "detector_vlm"


def test_jev_filtered_state_has_no_captions_or_pixels():
    for sid in (
        "S01_after_hours_lab",
        "S04_residual_only",
        "V01_sequence_after_hours_lab",
        "V02_sequence_empty_residual",
        "V03_sequence_corridor_to_lobby",
    ):
        result = run_tick(get_scenario(sid), adjudicator="jev")
        filtered = _filtered_state(result)
        for key in FORBIDDEN:
            assert key not in filtered, f"{sid} leaked {key}"
        assert "scene_text" not in filtered
        sanitized = jev_agent.sanitize_filtered({**filtered, "scene_text": "a visitor is fighting", "caption": "run"})
        assert "scene_text" not in sanitized
        assert "caption" not in sanitized


def test_path_md_forbids_caption_to_jev():
    text = (ROOT / "docs" / "path.md").read_text().lower()
    assert "do **not** send image captions to jev" in text or "do not send image captions to jev" in text
    assert "current simulation" in text
    assert "v01" in text and "v02" in text and "v03" in text
    assert "appendix b" in text
    assert "evaluate_policy" in text
    assert "detector_vlm" in text
    assert "isaac" in text
    assert "omniverse" in text
    assert "ingest" in text
    assert "do not start until appendix b" in text or "do not start until" in text


def test_stage5_eval_markdown_names_v01_as_current_sim():
    from app.eval_stage5 import render_markdown

    text = render_markdown([]).lower()
    assert "current simulation" in text
    assert "path.md" in text
    assert "isaac" in text
    assert "appendix b" in text
