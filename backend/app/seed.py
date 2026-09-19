from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.logging import log
from app.scenarios import seed_graph


def main() -> None:
    db: Session = SessionLocal()
    try:
        seed_graph(db)
        log.info("seed_complete")
    finally:
        db.close()


if __name__ == "__main__":
    main()
