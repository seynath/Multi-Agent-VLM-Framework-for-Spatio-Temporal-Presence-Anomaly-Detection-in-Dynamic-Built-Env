from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.agents.supervisor import run_tick
from app.config import ROOT
from app.db import get_db
from app.logging import log
from app.models import Alert, Decision, Episode, GraphVersion, Trace, WorldState
from app.scenarios import get_scenario, load_scenarios, seed_graph
from app.rubric import persist_payload
from app.schemas import AdjudicatorRequest, GraphPatch, ReviewRequest, RubricRequest, RunRequest, WebcamRequest
from app.spatial.graph import apply_patch, from_snapshot, snapshot
from app.webcam import delete_webcam_still, list_cameras, preview_webcam

router = APIRouter()
STILLS_DIR = ROOT / "data" / "stills"
CLIPS_DIR = ROOT / "data" / "clips"
SEQUENCES_DIR = ROOT / "data" / "sequences"


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/stills/{name}")
def get_still(name: str):
    if "/" in name or "\\" in name or name.startswith(".") or not name:
        raise HTTPException(400, "invalid still name")
    path = (STILLS_DIR / name).resolve()
    if not str(path).startswith(str(STILLS_DIR.resolve())) or not path.is_file():
        raise HTTPException(404, "still not found")
    return FileResponse(path)


@router.get("/clips/{clip_id}/{name}")
def get_clip_frame(clip_id: str, name: str):
    if "/" in clip_id or "\\" in clip_id or clip_id.startswith(".") or not clip_id:
        raise HTTPException(400, "invalid clip id")
    if "/" in name or "\\" in name or name.startswith(".") or not name:
        raise HTTPException(400, "invalid frame name")
    folder = (CLIPS_DIR / clip_id).resolve()
    clips_root = CLIPS_DIR.resolve()
    if not str(folder).startswith(str(clips_root)):
        raise HTTPException(400, "invalid clip path")
    path = (folder / name).resolve()
    if not str(path).startswith(str(folder)) or not path.is_file():
        raise HTTPException(404, "clip frame not found")
    return FileResponse(path)


@router.get("/sequences/{seq_id}/{camera}/{name}")
def get_sequence_frame(seq_id: str, camera: str, name: str):
    for part in (seq_id, camera, name):
        if "/" in part or "\\" in part or part.startswith(".") or not part:
            raise HTTPException(400, "invalid sequence path")
    folder = (SEQUENCES_DIR / seq_id / camera).resolve()
    root = SEQUENCES_DIR.resolve()
    if not str(folder).startswith(str(root)):
        raise HTTPException(400, "invalid sequence path")
    path = (folder / name).resolve()
    if not str(path).startswith(str(folder)) or not path.is_file():
        raise HTTPException(404, "sequence frame not found")
    return FileResponse(path)


@router.get("/scenarios")
def scenarios():
    return load_scenarios()


@router.get("/cameras")
def cameras():
    return list_cameras()


@router.post("/perception/webcam")
def webcam_preview(body: WebcamRequest):
    try:
        return preview_webcam(body.camera_id, body.image_base64, body.timestamp)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.delete("/perception/webcam")
def webcam_delete():
    return delete_webcam_still()


@router.get("/graph")
def current_graph(db: Session = Depends(get_db)):
    seed_graph(db)
    row = db.query(GraphVersion).order_by(GraphVersion.version.desc()).first()
    return {"version": row.version, "snapshot": row.snapshot, "changelog": row.changelog}


@router.get("/graph/versions")
def list_graph_versions(db: Session = Depends(get_db)):
    seed_graph(db)
    rows = db.query(GraphVersion).order_by(GraphVersion.version.asc()).all()
    return [
        {
            "version": r.version,
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "changelog": r.changelog,
        }
        for r in rows
    ]


@router.get("/graph/versions/{version}")
def get_graph_version(version: int, db: Session = Depends(get_db)):
    seed_graph(db)
    row = db.query(GraphVersion).filter(GraphVersion.version == version).first()
    if not row:
        raise HTTPException(404, f"graph version {version} not found")
    return {
        "version": row.version,
        "snapshot": row.snapshot,
        "changelog": row.changelog,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


@router.post("/graph/patches")
def patch_graph(body: GraphPatch, db: Session = Depends(get_db)):
    seed_graph(db)
    latest = db.query(GraphVersion).order_by(GraphVersion.version.desc()).first()
    g = from_snapshot(latest.snapshot)
    patch = body.model_dump(exclude_none=True)
    g, changelog = apply_patch(g, patch)
    row = GraphVersion(version=latest.version + 1, snapshot=snapshot(g), changelog=changelog)
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"version": row.version, "snapshot": row.snapshot, "changelog": changelog}


@router.post("/runs")
def start_run(body: RunRequest, db: Session = Depends(get_db)):
    try:
        scenario = get_scenario(body.scenario_id)
    except KeyError as exc:
        raise HTTPException(404, f"unknown scenario {exc}") from exc
    if body.adjudicator not in ("rules", "jev", "llm"):
        raise HTTPException(400, "adjudicator must be rules|jev|llm")

    log.info("run_start", scenario=body.scenario_id, adjudicator=body.adjudicator)
    seed_graph(db)
    if body.graph_version is not None:
        graph_row = db.query(GraphVersion).filter(GraphVersion.version == body.graph_version).first()
        if not graph_row:
            raise HTTPException(404, f"graph version {body.graph_version} not found")
    else:
        graph_row = db.query(GraphVersion).order_by(GraphVersion.version.desc()).first()
    if graph_row is None:
        raise HTTPException(500, "graph not seeded")
    result = run_tick(scenario, adjudicator=body.adjudicator, graph_snapshot=graph_row.snapshot)
    episode = Episode(scenario_id=scenario["id"], status="complete", adjudicator=body.adjudicator)
    db.add(episode)
    db.commit()
    db.refresh(episode)

    decision = result["decision"]
    jev = result.get("jev") or {}
    dec_row = Decision(
        id=uuid4(),
        episode_id=episode.id,
        action=decision["action"],
        conflict_type=decision.get("conflict_type"),
        policy_result=decision["policy_result"],
        zone=decision.get("zone"),
        jev_called=bool(jev.get("called")),
        jev_confidence=jev.get("confidence"),
        explanation=decision.get("explanation") or "",
        citation=decision.get("citation") or {},
        evidence=decision.get("evidence") or [],
        payload={"jev": jev, "policy": result.get("policy"), "expected": scenario.get("expected_alert")},
    )
    db.add(dec_row)
    db.flush()
    db.add(
        WorldState(
            id=uuid4(),
            episode_id=episode.id,
            tick=0,
            state={
                "perception": result.get("perception"),
                "graph": result.get("graph_snapshot"),
                "policy": result.get("policy"),
                "decision": decision,
                "residual": result.get("residual_events") or [],
                "graph_version": graph_row.version if graph_row else None,
            },
        )
    )
    alert_row = None
    if decision["action"] in ("alert", "needs_review"):
        alert_row = Alert(
            id=uuid4(),
            episode_id=episode.id,
            decision_id=dec_row.id,
            type=decision.get("conflict_type") or "unresolved",
            zone=decision.get("zone") or "unknown",
            severity="high" if decision["action"] == "alert" else "medium",
            explanation=decision.get("explanation") or "",
            evidence=decision.get("evidence") or [],
        )
        db.add(alert_row)
    for t in result.get("traces") or []:
        db.add(
            Trace(
                episode_id=episode.id,
                node=t["node"],
                latency_ms=t.get("latency_ms") or 0,
                jev_called=bool(t.get("jev_called")),
                input=t.get("input") or {},
                output=t.get("output") or {},
            )
        )
    db.commit()
    if alert_row:
        db.refresh(alert_row)
        db.refresh(dec_row)
    return _run_payload(db, episode.id)


@router.get("/runs")
def list_runs(db: Session = Depends(get_db)):
    rows = db.query(Episode).order_by(Episode.created_at.desc()).limit(50).all()
    return [
        {
            "id": str(e.id),
            "scenario_id": e.scenario_id,
            "status": e.status,
            "adjudicator": e.adjudicator,
            "created_at": e.created_at.isoformat() if e.created_at else None,
        }
        for e in rows
    ]


@router.get("/runs/{run_id}")
def get_run(run_id: UUID, db: Session = Depends(get_db)):
    return _run_payload(db, run_id)


@router.post("/runs/{run_id}/adjudicator")
def rerun_adjudicator(run_id: UUID, body: AdjudicatorRequest, db: Session = Depends(get_db)):
    episode = db.query(Episode).filter(Episode.id == run_id).first()
    if not episode:
        raise HTTPException(404, "run not found")
    return start_run(RunRequest(scenario_id=episode.scenario_id, adjudicator=body.adjudicator), db)


@router.post("/runs/{run_id}/rubric")
def score_rubric(run_id: UUID, body: RubricRequest, db: Session = Depends(get_db)):
    episode = db.query(Episode).filter(Episode.id == run_id).first()
    if not episode:
        raise HTTPException(404, "run not found")
    decision = db.query(Decision).filter(Decision.episode_id == run_id).first()
    if not decision:
        raise HTTPException(404, "decision not found")
    action_before = decision.action
    citation_before = dict(decision.citation or {})
    try:
        decision.rubric = persist_payload(body.model_dump())
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    db.commit()
    db.refresh(decision)
    if decision.action != action_before or dict(decision.citation or {}) != citation_before:
        raise HTTPException(500, "rubric must not mutate action or citation")
    return _run_payload(db, run_id)


@router.get("/alerts")
def list_alerts(db: Session = Depends(get_db)):
    rows = db.query(Alert).order_by(Alert.created_at.desc()).limit(100).all()
    return [_alert(a) for a in rows]


@router.post("/alerts/{alert_id}/review")
def review_alert(alert_id: UUID, body: ReviewRequest, db: Session = Depends(get_db)):
    if body.review not in ("accept", "dismiss"):
        raise HTTPException(400, "review must be accept|dismiss")
    row = db.query(Alert).filter(Alert.id == alert_id).first()
    if not row:
        raise HTTPException(404, "alert not found")
    row.review = body.review
    db.commit()
    db.refresh(row)
    return _alert(row)


def _alert(a: Alert) -> dict:
    return {
        "id": str(a.id),
        "episode_id": str(a.episode_id),
        "type": a.type,
        "zone": a.zone,
        "severity": a.severity,
        "explanation": a.explanation,
        "evidence": a.evidence,
        "review": a.review,
        "created_at": a.created_at.isoformat() if a.created_at else None,
    }


def _run_payload(db: Session, run_id: UUID) -> dict:
    episode = db.query(Episode).filter(Episode.id == run_id).first()
    if not episode:
        raise HTTPException(404, "run not found")
    decision = db.query(Decision).filter(Decision.episode_id == run_id).first()
    world = db.query(WorldState).filter(WorldState.episode_id == run_id).first()
    traces = db.query(Trace).filter(Trace.episode_id == run_id).order_by(Trace.created_at).all()
    alerts = db.query(Alert).filter(Alert.episode_id == run_id).all()
    scenario = None
    try:
        scenario = get_scenario(episode.scenario_id)
    except KeyError:
        scenario = {"id": episode.scenario_id}
    return {
        "id": str(episode.id),
        "scenario": scenario,
        "status": episode.status,
        "adjudicator": episode.adjudicator,
        "decision": {
            "action": decision.action if decision else None,
            "conflict_type": decision.conflict_type if decision else None,
            "policy_result": decision.policy_result if decision else None,
            "zone": decision.zone if decision else None,
            "jev_called": decision.jev_called if decision else False,
            "jev_confidence": decision.jev_confidence if decision else None,
            "explanation": decision.explanation if decision else "",
            "citation": decision.citation if decision else {},
            "evidence": decision.evidence if decision else [],
            "rubric": decision.rubric if decision else None,
            "expected_alert": scenario.get("expected_alert") if scenario else None,
            "match": (
                (decision.conflict_type == scenario.get("expected_alert"))
                if decision and scenario
                else None
            ),
        }
        if decision
        else None,
        "world": world.state if world else {},
        "alerts": [_alert(a) for a in alerts],
        "traces": [
            {
                "node": t.node,
                "latency_ms": t.latency_ms,
                "jev_called": t.jev_called,
                "output": t.output,
            }
            for t in traces
        ],
    }
