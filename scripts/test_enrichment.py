"""Test enrichment on a single business for verification."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import get_settings
from app.database import get_supabase_client
from app.enrichment.service import EnrichmentService
from app.utils.logging import setup_logging

from loguru import logger


async def test_single(business_id: str | None = None) -> None:
    """Run enrichment on one business and print detailed results."""
    setup_logging()
    db = get_supabase_client()

    if business_id:
        bid = business_id
    else:
        # Pick the first pending business
        response = (
            db.table("businesses")
            .select("id, business_name")
            .eq("enrichment_status", "pending")
            .limit(1)
            .execute()
        )
        if not response.data:
            logger.error("No pending businesses found. Import data first.")
            return
        bid = response.data[0]["id"]
        logger.info(f"Testing with: {response.data[0].get('business_name', bid)}")

    service = EnrichmentService()
    result = await service.enrich_business(bid)

    print("\n" + "=" * 60)
    print("ENRICHMENT RESULT")
    print("=" * 60)
    print(f"Business ID:  {result.business_id}")
    print(f"Success:      {result.success}")
    print(f"Status:       {result.status.value}")
    print(f"Duration:     {result.duration_seconds}s")

    if result.error:
        print(f"Error:        {result.error}")

    if result.enriched_data:
        print("\n--- Enriched Data ---")
        print(json.dumps(result.enriched_data.model_dump(mode="json"), indent=2, ensure_ascii=False))

    # Verify database save
    print("\n--- Database Verification ---")
    row = db.table("businesses").select("enrichment_status, enriched_data, has_cnpj, has_existing_website, existing_website_quality_score").eq("id", bid).execute()
    if row.data:
        db_row = row.data[0]
        print(f"DB Status:       {db_row['enrichment_status']}")
        print(f"DB has_cnpj:     {db_row['has_cnpj']}")
        print(f"DB has_website:  {db_row['has_existing_website']}")
        print(f"DB quality_score: {db_row['existing_website_quality_score']}")
        print(f"DB enriched_data: {'present' if db_row['enriched_data'] else 'missing'}")
    print("=" * 60)


def main() -> None:
    bid = sys.argv[1] if len(sys.argv) > 1 else None
    asyncio.run(test_single(bid))


if __name__ == "__main__":
    main()
