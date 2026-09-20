from app.agents import vad_baseline
from app.eval_rq1 import load_splits
from app.eval_vad_stress import PACK_IDS, pack_ids, render_markdown
from app.scenarios import load_scenarios


FORBIDDEN = ("policy", "graph", "role", "schedule")


def test_u_ids_are_not_in_rq1_splits():
    splits = load_splits()
    rq1 = set(splits["dev"]) | set(splits["held_out"])
    u_ids = {s["id"] for s in load_scenarios() if s["id"].startswith("U")}
    assert u_ids == {
        "U01_unusual_authorized_run",
        "U02_unusual_visitor_lobby_fight",
        "U03_unusual_contractor_storage_loiter",
    }
    assert u_ids.isdisjoint(rq1)
    pack = {s["id"] for s in load_scenarios() if s["id"].startswith("S")}
    assert len(pack) == 20
    assert set(splits["dev"] + splits["held_out"]) == pack


def test_pack_reuses_s01_s09_without_u_in_splits():
    ids = pack_ids()
    assert ids == PACK_IDS
    assert "U01_unusual_authorized_run" in ids
    assert "S01_after_hours_lab" in ids
    assert "S09_access_denied_lab" in ids
    splits = load_splits()
    for uid in ids:
        if uid.startswith("U"):
            assert uid not in splits["dev"]
            assert uid not in splits["held_out"]


def test_vad_prompt_still_has_no_policy_or_graph():
    text = vad_baseline.INSTRUCTIONS.lower()
    for word in FORBIDDEN:
        assert word not in text, word
    prompt = vad_baseline.build_prompt("A person stands still in a room.")
    head = prompt.split("Scene:", 1)[0].lower()
    for word in FORBIDDEN:
        assert word not in head, word


def test_eval_markdown_omits_f1_and_states_corpora_not_ingested():
    rows = [
        {
            "id": "U01_unusual_authorized_run",
            "kind": "unusual_permitted",
            "expected_conflict": None,
            "expected_action": "no_alert",
            "stack_action": "no_alert",
            "vad_action": "alert",
            "vad_conflict": None,
            "vad_called": True,
            "vad_skipped": "",
        },
        {
            "id": "S01_after_hours_lab",
            "kind": "ordinary_prohibited",
            "expected_conflict": "C2_schedule_presence",
            "expected_action": "alert",
            "stack_action": "alert",
            "vad_action": "no_alert",
            "vad_conflict": None,
            "vad_called": True,
            "vad_skipped": "",
        },
        {
            "id": "S09_access_denied_lab",
            "kind": "ordinary_prohibited",
            "expected_conflict": "C3_access_policy",
            "expected_action": "alert",
            "stack_action": "alert",
            "vad_action": "no_alert",
            "vad_conflict": None,
            "vad_called": True,
            "vad_skipped": "",
        },
    ]
    md = render_markdown(rows)
    assert "**not** an F1" in md
    assert "were not downloaded" in md
    assert "not ingested" in md
    assert "not** frame-level AUC" in md or "**not** frame-level AUC" in md
    assert "IEEE campus-scale RQ5" in md
    assert "Do not report F1" in md
    assert "Do not report AUC" in md
    assert "construct false alert" in md
    assert "VAD `alert` on unusual-but-permitted" in md
    assert "1/1" in md
    assert "2/2" in md
    assert "| U01_unusual_authorized_run |" in md
    assert "UCF-Crime" in md


def test_eval_vad_stress_does_not_write_rq1(tmp_path, monkeypatch):
    from app import eval_vad_stress

    monkeypatch.setattr(eval_vad_stress, "OUT", tmp_path / "vad-perception-stress.md")
    monkeypatch.setattr(
        eval_vad_stress,
        "build_rows",
        lambda scenarios=None: [
            {
                "id": sid,
                "kind": "unusual_permitted" if sid.startswith("U") else "ordinary_prohibited",
                "expected_conflict": None if sid.startswith("U") else "C2_schedule_presence",
                "expected_action": "no_alert" if sid.startswith("U") else "alert",
                "stack_action": "no_alert" if sid.startswith("U") else "alert",
                "vad_action": "needs_review",
                "vad_conflict": None,
                "vad_called": False,
                "vad_skipped": "missing_openrouter_api_key",
            }
            for sid in eval_vad_stress.PACK_IDS
        ],
    )
    dest = eval_vad_stress.write_markdown()
    text = dest.read_text()
    assert dest.name == "vad-perception-stress.md"
    assert "**not** an F1" in text
    assert "were not downloaded" in text
    assert "U01_unusual_authorized_run" in text
    assert "S09_access_denied_lab" in text
    assert "needs_review" in text
    rq1_dev = eval_vad_stress.ROOT / "docs" / "eval" / "rq1-ablation.md"
    rq1_hold = eval_vad_stress.ROOT / "docs" / "eval" / "rq1-heldout.md"
    assert "Keep/drop Jev" in rq1_hold.read_text()
    assert "adjudicator ablation" in rq1_dev.read_text()
