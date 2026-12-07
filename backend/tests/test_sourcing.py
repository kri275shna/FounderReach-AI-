"""Tests for curated startup data quality, deduplication, provenance, and seeding."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.startup import EmailVerificationStatus, Founder, FounderSource, Startup
from app.services.sourcing_service import (
    DEFAULT_DATASET_PATH,
    extract_website_domain,
    load_curated_dataset,
    seed_curated_startups,
    validate_dataset_records,
)


def test_curated_dataset_passes_quality_and_provenance_checks() -> None:
    records = load_curated_dataset(DEFAULT_DATASET_PATH)
    assert 50 <= len(records) <= 100
    errors, stats = validate_dataset_records(records)
    assert errors == []
    assert stats["startups"] == len(records)
    assert stats["founders"] >= len(records)
    assert stats["sources"] >= stats["founders"]


def test_seed_curated_startups_is_idempotent(db_session: Session) -> None:
    first = seed_curated_startups(db_session)
    assert first["created_startups"] == first["total_records"]
    assert first["created_founders"] > 0
    assert first["created_sources"] > 0

    second = seed_curated_startups(db_session)
    assert second["created_startups"] == 0
    assert second["created_founders"] == 0
    assert second["created_sources"] == 0

    startup_count = db_session.scalar(select(func.count(Startup.id)))
    founder_count = db_session.scalar(select(func.count(Founder.id)))
    source_count = db_session.scalar(select(func.count(FounderSource.id)))
    assert startup_count == first["total_records"]
    assert founder_count == first["created_founders"]
    assert source_count == first["created_sources"]

    # Verify honest email status distribution
    listed_count = db_session.scalar(
        select(func.count(Founder.id)).where(
            Founder.email_verification_status == EmailVerificationStatus.PUBLICLY_LISTED
        )
    )
    verified_count = db_session.scalar(
        select(func.count(Founder.id)).where(
            Founder.email_verification_status == EmailVerificationStatus.INDEPENDENTLY_VERIFIED
        )
    )
    assert listed_count >= 1
    assert verified_count >= 1


def test_validation_catches_duplicates_and_dishonest_emails() -> None:
    assert extract_website_domain("https://www.SigNoz.io/about") == "signoz.io"

    bad_records = [
        {
            "name": "Acme AI",
            "website": "https://www.acme.in",
            "source_url": "https://acme.in",
            "verified_at": "2026-12-07T00:00:00Z",
            "founders": [
                {
                    "name": "Alice",
                    "designation": "CEO",
                    "public_email": "alice@acme.in",
                    "email_source": None,
                    "email_verification_status": "unavailable",
                    "sources": [],
                }
            ],
        },
        {
            "name": "Acme Tech",
            "website": "https://acme.in/home",
            "source_url": "https://acme.in",
            "verified_at": "2026-12-07T00:00:00Z",
            "founders": [
                {
                    "name": "Bob",
                    "designation": "CTO",
                    "email_verification_status": "unavailable",
                    "sources": [{"source_type": "official_website", "source_url": "https://acme.in"}],
                }
            ],
        },
    ]
    errors, _ = validate_dataset_records(bad_records)
    assert any("Duplicate startup domain" in e for e in errors)
    assert any("unavailable status cannot store a public_email" in e for e in errors)
    assert any("requires an email_source citation" in e for e in errors)
    assert any("must include at least one source citation" in e for e in errors)
