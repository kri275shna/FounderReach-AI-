"""CLI script to idempotently seed the curated Indian startups database."""

from app.db.session import SessionLocal
import app.models  # noqa: F401
from app.services.sourcing_service import seed_curated_startups


def main() -> None:
    """Seed curated Indian startups, founders, and source citations into the database."""
    db = SessionLocal()
    try:
        summary = seed_curated_startups(db)
        print(f"Seed complete: {summary}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
