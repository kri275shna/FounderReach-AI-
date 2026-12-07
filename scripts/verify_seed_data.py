"""Data-quality, deduplication, and optional DNS MX verification utility."""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.services.sourcing_service import (  # noqa: E402
    DEFAULT_DATASET_PATH,
    extract_website_domain,
    load_curated_dataset,
    validate_dataset_records,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify curated startup dataset quality.")
    parser.add_argument("--check-mx", action="store_true", help="Verify domain MX records via DNS.")
    args = parser.parse_args()

    records = load_curated_dataset(DEFAULT_DATASET_PATH)
    errors, stats = validate_dataset_records(records)
    print(f"Validated dataset: {stats['startups']} startups, {stats['founders']} founders, {stats['sources']} sources.")

    if errors:
        for err in errors:
            print(f"ERROR: {err}")
        return 1

    if args.check_mx:
        import dns.resolver  # type: ignore

        mx_failures = []
        for item in records:
            domain = extract_website_domain(item["website"])
            try:
                dns.resolver.resolve(domain, "MX")
            except Exception as exc:
                mx_failures.append((item["name"], domain, str(exc)))
        print(f"MX check completed across {len(records)} domains ({len(mx_failures)} without MX).")
        for name, dom, reason in mx_failures:
            print(f"  WARN: {name} ({dom}) -> {reason}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
