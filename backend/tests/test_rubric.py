import pytest
from pydantic import ValidationError

from app.agents.supervisor import run_tick
from app.eval_rubric import load_calibration, render_markdown
from app.rubric import AXES, attach_rubric, persist_payload, validate_rubric, RubricRequest
from app.scenarios import get_scenario, load_scenarios


VALID = {"zone_time": 4, "rule": 5, "evidence": 3, "identity": 5, "action": 4, "notes": ""}


def test_schema_rejects_zero_and_six():
    with pytest.raises(ValidationError):
        RubricRequest.model_validate({**VALID, "zone_time": 0})
    with pytest.raises(ValidationError):
        RubricRequest.model_validate({**VALID, "rule": 6})
    with pytest.raises(ValueError, match="1–5"):
        validate_rubric({**VALID, "identity": 0})
    with pytest.raises(ValueError, match="1–5"):
        validate_rubric({**VALID, "action": 6})


def test_schema_rejects_missing_axes():
    for axis in AXES:
        raw = {k: v for k, v in VALID.items() if k != axis}
        with pytest.raises(ValidationError):
            RubricRequest.model_validate(raw)
        with pytest.raises(ValueError, match="missing"):
            validate_rubric(raw)


def test_schema_accepts_one_to_five():
    payload = persist_payload(VALID)
    assert payload["zone_time"] == 4
    assert payload["scored_at"]
    parsed = RubricRequest.model_validate(VALID)
    assert parsed.identity == 5


def test_saving_rubric_does_not_mutate_action_or_citation():
    decision = {
        "action": "alert",
        "conflict_type": "C1_after_hours",
        "citation": {"label": "unsupported", "invents_identity": False},
    }
    out = attach_rubric(decision, VALID)
    assert out["action"] == "alert"
    assert out["citation"] == {"label": "unsupported", "invents_identity": False}
    assert decision["action"] == "alert"
    assert "rubric" not in decision
    assert out["rubric"]["rule"] == 5


def test_citation_check_cannot_change_decision(monkeypatch):
    monkeypatch.setattr(
        "app.agents.jev.citation_check",
        lambda *args, **kwargs: {"called": True, "label": "unsupported", "invents_identity": True},
    )
    result = run_tick(get_scenario("S01_after_hours_lab"), adjudicator="jev")
    assert result["decision"]["action"] == "alert"
    assert result["decision"]["citation"]["label"] == "unsupported"
    assert result["decision"]["citation"]["invents_identity"] is True


def test_calibration_pack_is_s01_s20():
    pack = load_calibration()
    suite = {s["id"] for s in load_scenarios() if s["id"].startswith("S")}
    assert len(pack) == 20
    assert set(pack) == suite
    assert pack[0] == "S01_after_hours_lab"
    assert pack[-1] == "S20_contractor_server_after_hours"
    assert all(not sid.startswith(("I", "T", "R", "L")) for sid in pack)


def test_empty_pack_markdown_omits_means_and_is_not_f1():
    md = render_markdown(load_calibration(), [], [])
    assert "0 / 20" in md
    assert "**not** a paper result" in md
    assert "**not** an F1" in md
    assert "Per-axis means" not in md
    assert "| S01_after_hours_lab | — |" in md
    assert "LLM-as-judge is not used" in md
    assert "auxiliary" in md.lower()


def test_means_only_when_n_positive():
    scored = [
        {
            "id": "S01_after_hours_lab",
            "zone_time": 5,
            "rule": 5,
            "evidence": 5,
            "identity": 5,
            "action": 5,
            "citation_label": "supported",
        }
    ]
    md = render_markdown(load_calibration(), scored, [])
    assert "1 / 20" in md
    assert "## Per-axis means" in md
    assert "`zone_time`: 5.0" in md
    assert "| supported | 1 |" in md
    extras_md = render_markdown(
        load_calibration(),
        scored,
        [
            {
                "id": "L01_legal_corridor_to_lobby",
                "zone_time": 3,
                "rule": 3,
                "evidence": 3,
                "identity": 3,
                "action": 3,
                "citation_label": "review",
            }
        ],
    )
    assert "do not count" in extras_md
    assert "L01_legal_corridor_to_lobby" in extras_md
    assert "1 / 20" in extras_md
