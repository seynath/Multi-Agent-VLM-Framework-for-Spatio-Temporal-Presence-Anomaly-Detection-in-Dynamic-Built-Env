from typing import Any

from pydantic import BaseModel, Field

from app.rubric import RubricRequest as RubricRequest  # noqa: F401 — re-export


class PersonObservation(BaseModel):
    local_id: str
    attributes: dict[str, Any] = Field(default_factory=dict)
    activity: str = ""
    zone_guess: str | None = None


class PerceptionOutput(BaseModel):
    camera_id: str = "cam_mock"
    timestamp: str
    people: list[PersonObservation] = Field(default_factory=list)
    scene_summary: str
    confidence: float = 1.0
    limitations: list[str] = Field(default_factory=list)
    perception_mode: str = "detector_vlm"
    box_count: int | None = None
    track_ids: list[str] = Field(default_factory=list)
    frame_count: int | None = None
    camera_ids: list[str] = Field(default_factory=list)


class EvidenceItem(BaseModel):
    source: str
    id: str


class AnomalyRecord(BaseModel):
    alert_id: str | None = None
    type: str | None = None
    severity: str = "medium"
    zone: str | None = None
    track_ids: list[str] = Field(default_factory=list)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    explanation: str = ""
    recommended_action: str = ""


class GraphPatch(BaseModel):
    clearance: dict[str, str] | None = None
    add_zone: dict[str, Any] | None = None
    close_edge: dict[str, str] | None = None
    open_edge: dict[str, str] | None = None
    remove_zone: dict[str, str] | None = None


class RunRequest(BaseModel):
    scenario_id: str
    adjudicator: str = "jev"
    graph_version: int | None = None


class ReviewRequest(BaseModel):
    review: str


class AdjudicatorRequest(BaseModel):
    adjudicator: str


class WebcamRequest(BaseModel):
    camera_id: str
    image_base64: str
    timestamp: str | None = None
