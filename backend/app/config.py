from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    database_url: str = "postgresql+psycopg://presence:presence@127.0.0.1:55432/presence"
    config_dir: Path = Path("/configs")
    openrouter_api_key: str = ""
    openrouter_model: str = "openai/gpt-4o-mini"
    openrouter_vision_model: str = "openai/gpt-4o-mini"
    typesafe_api_key: str = ""
    jev_confidence_floor: float = 0.6
    jev_alert_confidence_high_stakes: float = 0.85
    langchain_tracing_v2: str = "false"
    langchain_api_key: str = ""
    langchain_project: str = "presence-anomaly"
    perception_mode: str = "detector_vlm"
    yolo_weights: str = "yolov8n.pt"


settings = Settings()
if not (settings.config_dir / "zones.yaml").exists():
    local = ROOT / "configs"
    if (local / "zones.yaml").exists():
        settings.config_dir = local
