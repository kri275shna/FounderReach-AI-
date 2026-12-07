"""Curated startup data validation, deduplication, and idempotent seeding service."""

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.startup import EmailVerificationStatus, Founder, FounderSource, Startup

DEFAULT_DATASET_PATH = Path(__file__).resolve().parent.parent / "data" / "curated_startups.json"


def normalize_entity_name(name: str) -> str:
    """Normalize a startup or founder name for deduplication checks."""
    cleaned = re.sub(r"[^a-z0-9]+", " ", name.strip().lower()).strip()
    return " ".join(cleaned.split())


def extract_website_domain(url: str) -> str:
    """Extract canonical domain from a startup URL."""
    parsed = urlparse(url.strip())
    host = (parsed.netloc or parsed.path).lower().strip()
    if host.startswith("www."):
        host = host[4:]
    return host.split("/")[0].split(":")[0]


def validate_dataset_records(records: List[Dict[str, Any]]) -> Tuple[List[str], Dict[str, int]]:
    """Run strict deduplication and provenance quality checks on curated startup records."""
    errors: List[str] = []
    seen_names = set()
    seen_domains = set()
    total_founders = 0
    total_sources = 0

    for idx, item in enumerate(records):
        name = str(item.get("name", "")).strip()
        website = str(item.get("website", "")).strip()
        source_url = str(item.get("source_url", "")).strip()
        if not name or not website or not source_url:
            errors.append(f"Record {idx}: missing required name, website, or source_url.")
            continue

        norm_name = normalize_entity_name(name)
        domain = extract_website_domain(website)
        if not domain:
            errors.append(f"Startup '{name}': invalid website URL '{website}'.")
        if norm_name in seen_names:
            errors.append(f"Duplicate startup name detected: '{name}'.")
        if domain in seen_domains:
            errors.append(f"Duplicate startup domain detected: '{domain}'.")
        seen_names.add(norm_name)
        seen_domains.add(domain)

        founders = item.get("founders") or []
        if not founders:
            errors.append(f"Startup '{name}': must include at least one founder.")
            continue

        seen_founders = set()
        for f_item in founders:
            total_founders += 1
            f_name = str(f_item.get("name", "")).strip()
            if not f_name:
                errors.append(f"Startup '{name}': founder missing name.")
                continue
            f_norm = normalize_entity_name(f_name)
            if f_norm in seen_founders:
                errors.append(f"Startup '{name}': duplicate founder '{f_name}'.")
            seen_founders.add(f_norm)

            status_val = str(f_item.get("email_verification_status", "unavailable"))
            if status_val not in {e.value for e in EmailVerificationStatus}:
                errors.append(f"Founder '{f_name}': invalid email_verification_status '{status_val}'.")
            email = f_item.get("public_email")
            email_source = f_item.get("email_source")
            if status_val == EmailVerificationStatus.UNAVAILABLE.value and email:
                errors.append(f"Founder '{f_name}': unavailable status cannot store a public_email.")
            if email and not email_source:
                errors.append(f"Founder '{f_name}': public_email requires an email_source citation.")

            sources = f_item.get("sources") or []
            if not sources:
                errors.append(f"Founder '{f_name}' ({name}): must include at least one source citation.")
            total_sources += len(sources)

    stats = {
        "startups": len(records),
        "founders": total_founders,
        "sources": total_sources,
    }
    return errors, stats


def load_curated_dataset(dataset_path: Path = DEFAULT_DATASET_PATH) -> List[Dict[str, Any]]:
    """Load and validate the curated JSON dataset from disk."""
    with dataset_path.open("r", encoding="utf-8") as fp:
        data = json.load(fp)
    if not isinstance(data, list):
        raise ValueError("Curated startup dataset must be a JSON array.")
    errors, _ = validate_dataset_records(data)
    if errors:
        raise ValueError("Dataset quality validation failed:\n" + "\n".join(errors))
    return data


def _parse_iso_dt(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def seed_curated_startups(db: Session, dataset_path: Path = DEFAULT_DATASET_PATH) -> Dict[str, int]:
    """Idempotently seed curated startups, founders, and evidence sources with deduplication."""
    records = load_curated_dataset(dataset_path)
    created_startups = 0
    created_founders = 0
    created_sources = 0

    for item in records:
        norm_name = normalize_entity_name(item["name"])
        domain = extract_website_domain(item["website"])
        verified_at = _parse_iso_dt(item["verified_at"])

        startup = db.scalar(
            select(Startup).where(
                (Startup.normalized_name == norm_name) | (Startup.website_domain == domain)
            )
        )
        if startup is None:
            startup = Startup(
                name=item["name"].strip(),
                normalized_name=norm_name,
                website=item["website"].strip(),
                website_domain=domain,
                description=item["description"].strip(),
                industry=item["industry"].strip(),
                location=item["location"].strip(),
                product_info=item.get("product_info", "").strip(),
                stage=item.get("stage"),
                tech_tags=item.get("tech_tags", []),
                target_roles=item.get("target_roles", []),
                source_url=item["source_url"].strip(),
                verified_at=verified_at,
            )
            db.add(startup)
            db.flush()
            created_startups += 1
        else:
            startup.description = item["description"].strip()
            startup.industry = item["industry"].strip()
            startup.location = item["location"].strip()
            startup.product_info = item.get("product_info", "").strip()
            startup.stage = item.get("stage")
            startup.tech_tags = item.get("tech_tags", [])
            startup.target_roles = item.get("target_roles", [])
            startup.source_url = item["source_url"].strip()
            startup.verified_at = verified_at

        for f_item in item["founders"]:
            f_norm = normalize_entity_name(f_item["name"])
            founder = db.scalar(
                select(Founder).where(
                    (Founder.startup_id == startup.id) & (Founder.normalized_name == f_norm)
                )
            )
            email_status = EmailVerificationStatus(f_item.get("email_verification_status", "unavailable"))
            if founder is None:
                founder = Founder(
                    startup_id=startup.id,
                    name=f_item["name"].strip(),
                    normalized_name=f_norm,
                    designation=f_item["designation"].strip(),
                    bio=f_item.get("bio", "").strip(),
                    public_profile_url=f_item.get("public_profile_url"),
                    public_email=f_item.get("public_email"),
                    email_source=f_item.get("email_source"),
                    email_verification_status=email_status,
                    last_verified_at=verified_at,
                )
                db.add(founder)
                db.flush()
                created_founders += 1
            else:
                founder.designation = f_item["designation"].strip()
                founder.bio = f_item.get("bio", "").strip()
                founder.public_profile_url = f_item.get("public_profile_url")
                founder.public_email = f_item.get("public_email")
                founder.email_source = f_item.get("email_source")
                founder.email_verification_status = email_status
                founder.last_verified_at = verified_at

            for src_item in f_item.get("sources", []):
                src_url = src_item["source_url"].strip()
                existing_src = db.scalar(
                    select(FounderSource).where(
                        (FounderSource.founder_id == founder.id) & (FounderSource.source_url == src_url)
                    )
                )
                if existing_src is None:
                    db.add(
                        FounderSource(
                            founder_id=founder.id,
                            source_type=src_item["source_type"].strip(),
                            source_url=src_url,
                            evidence_note=src_item.get("evidence_note", "").strip(),
                            verified_at=verified_at,
                        )
                    )
                    created_sources += 1

    db.commit()
    return {
        "total_records": len(records),
        "created_startups": created_startups,
        "created_founders": created_founders,
        "created_sources": created_sources,
    }
