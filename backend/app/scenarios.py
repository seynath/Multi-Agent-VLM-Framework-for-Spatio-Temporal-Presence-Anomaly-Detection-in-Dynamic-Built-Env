import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import settings
from app.models import GraphVersion
from app.spatial.graph import graph_from_config, load_yaml, snapshot


def load_scenarios() -> list[dict]:
    folder = settings.config_dir / "scenarios"
    items = []
    for path in sorted(folder.glob("*.json")):
        items.append(json.loads(path.read_text()))
    return items


def get_scenario(scenario_id: str) -> dict:
    for s in load_scenarios():
        if s["id"] == scenario_id:
            return s
    raise KeyError(scenario_id)


def seed_graph(db: Session) -> None:
    if db.query(GraphVersion).first():
        return
    cfg = load_yaml(settings.config_dir / "zones.yaml")
    g = graph_from_config(cfg)
    db.add(
        GraphVersion(
            version=1,
            snapshot=snapshot(g),
            changelog={"seed": True},
        )
    )
    db.commit()
