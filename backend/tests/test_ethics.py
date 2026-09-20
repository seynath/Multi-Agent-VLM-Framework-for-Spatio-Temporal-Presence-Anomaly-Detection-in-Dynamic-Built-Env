from app.config import ROOT
from app.eval_rq1 import load_splits
from app.scenarios import load_scenarios
from app.webcam import WEBCAM_NAME, delete_webcam_still


def test_ethics_md_states_gates():
    text = (ROOT / "docs" / "ethics.md").read_text()
    lowered = text.lower()
    assert "irb" in lowered
    assert "institutional approval" in lowered
    assert "consent" in lowered
    assert "deletion" in lowered
    assert "dual-use" in lowered
    assert "no covert recording" in lowered
    assert "no" in lowered and "face gallery" in lowered
    assert "no persistent biometric templates" in lowered
    assert "no capture has started" in lowered
    assert "this file is not that approval" in lowered


def test_u_ids_still_out_of_rq1_splits():
    splits = load_splits()
    rq1 = set(splits["dev"]) | set(splits["held_out"])
    u_ids = {s["id"] for s in load_scenarios() if s["id"].startswith("U")}
    assert u_ids
    assert u_ids.isdisjoint(rq1)
    pack = {s["id"] for s in load_scenarios() if s["id"].startswith("S")}
    assert len(pack) == 20
    assert set(splits["dev"] + splits["held_out"]) == pack


def test_delete_webcam_still_removes_overwrite(tmp_path):
    path = tmp_path / WEBCAM_NAME
    path.write_bytes(b"not-a-real-jpeg")
    first = delete_webcam_still(path)
    assert first["deleted"] is True
    assert first["still"] == WEBCAM_NAME
    assert not path.exists()
    second = delete_webcam_still(path)
    assert second["deleted"] is False
    assert not path.exists()


def test_delete_webcam_still_does_not_write_rq1(tmp_path):
    path = tmp_path / WEBCAM_NAME
    path.write_text("preview")
    delete_webcam_still(path)
    rq1_dev = ROOT / "docs" / "eval" / "rq1-ablation.md"
    rq1_hold = ROOT / "docs" / "eval" / "rq1-heldout.md"
    assert "adjudicator ablation" in rq1_dev.read_text()
    assert "Keep/drop Jev" in rq1_hold.read_text()
