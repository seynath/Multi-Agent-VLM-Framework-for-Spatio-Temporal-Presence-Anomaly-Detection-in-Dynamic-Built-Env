from app.config import ROOT
from app.eval_count50 import GATE_N, PACK, gate_met, load_manifest, render_markdown
from app.eval_rq1 import load_splits
from app.scenarios import load_scenarios
from app.spatial.graph import load_yaml


def test_count50_pack_is_local_fifty():
    items = load_manifest()
    assert len(items) == 50
    cameras = set(load_yaml(ROOT / "configs" / "cameras.yaml")["cameras"])
    counts = {0: 0, 1: 0, 2: 0, 3: 0}
    for item in items:
        assert item["gold_count"] in (0, 1, 2, 3)
        assert item["camera_id"] in cameras
        assert item.get("source") == "local_synthetic"
        assert (PACK / item["file"]).is_file()
        counts[item["gold_count"]] += 1
    assert sum(counts.values()) == 50
    assert counts[0] >= 12
    src = (ROOT / "backend" / "scripts" / "make_count50.py").read_text().lower()
    assert "http://" not in src
    assert "https://" not in src
    assert "kaggle.com" not in src
    assert "huggingface.co" not in src


def test_u_ids_still_out_of_rq1():
    splits = load_splits()
    rq1 = set(splits["dev"]) | set(splits["held_out"])
    u_ids = {s["id"] for s in load_scenarios() if s["id"].startswith("U")}
    assert u_ids.isdisjoint(rq1)
    pack = {s["id"] for s in load_scenarios() if s["id"].startswith("S")}
    assert len(pack) == 20


def test_eval_markdown_omits_f1_and_forbids_public_corpora():
    rows = [
        {
            "file": "c50_00_cam_lab_a_n0.png",
            "camera_id": "cam_lab_a",
            "gold": 0,
            "detector": {"count": 0, "skipped": "—"},
            "vlm_full": {"count": None, "skipped": "missing_openrouter_api_key"},
            "detector_vlm": {"count": 0, "skipped": "—"},
        }
    ]
    md = render_markdown(rows)
    assert "**not** an F1" in md
    assert "were not downloaded" in md
    assert "UCF-Crime" in md
    assert "IEEE campus-scale RQ5" in md
    assert "**not** claimed" in md
    assert "Do not report F1" in md
    assert "not a substitute" in md or "IEEE campus-scale RQ5" in md


def test_gate_requires_fifty_comparable_and_eighty():
    assert GATE_N == 50
    agree = {"detector": 40, "vlm_full": 0, "detector_vlm": 0}
    comparable = {"detector": 50, "vlm_full": 0, "detector_vlm": 0}
    assert gate_met(agree, comparable) is True
    assert gate_met({"detector": 12, "vlm_full": 0, "detector_vlm": 12}, {"detector": 50, "vlm_full": 0, "detector_vlm": 50}) is False
    assert gate_met({"detector": 10, "vlm_full": 0, "detector_vlm": 0}, {"detector": 10, "vlm_full": 0, "detector_vlm": 0}) is False


def test_eval_count50_does_not_write_rq1(tmp_path, monkeypatch):
    from app import eval_count50

    monkeypatch.setattr(eval_count50, "OUT", tmp_path / "count50-detector.md")
    monkeypatch.setattr(
        eval_count50,
        "build_rows",
        lambda items=None: [
            {
                "file": "c50_00_cam_lab_a_n0.png",
                "camera_id": "cam_lab_a",
                "gold": 0,
                "detector": {"count": 0, "skipped": "—"},
                "vlm_full": {"count": None, "skipped": "missing_openrouter_api_key"},
                "detector_vlm": {"count": 0, "skipped": "—"},
            }
        ],
    )
    dest = eval_count50.write_markdown()
    assert dest.name == "count50-detector.md"
    text = dest.read_text()
    assert "**not** an F1" in text
    assert "were not downloaded" in text
    rq1_dev = eval_count50.ROOT / "docs" / "eval" / "rq1-ablation.md"
    rq1_hold = eval_count50.ROOT / "docs" / "eval" / "rq1-heldout.md"
    assert "adjudicator ablation" in rq1_dev.read_text()
    assert "Keep/drop Jev" in rq1_hold.read_text()
