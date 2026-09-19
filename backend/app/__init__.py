from app.db import Base, engine


def run_migrations() -> None:
    from alembic.config import Config
    from alembic import command
    from pathlib import Path

    ini = Path(__file__).resolve().parents[1] / "alembic.ini"
    if ini.exists():
        cfg = Config(str(ini))
        command.upgrade(cfg, "head")
    else:
        Base.metadata.create_all(bind=engine)
