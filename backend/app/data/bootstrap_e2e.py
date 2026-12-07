"""Bootstrap database tables and seed curated startups for local or E2E runs."""

from app.db.base import Base
from app.db.session import SessionLocal, engine
import app.models  # noqa: F401
from app.services.sourcing_service import seed_curated_startups


def main() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        summary = seed_curated_startups(db)
        print(f"Bootstrapped DB and seeded: {summary}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
