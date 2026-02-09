"""Batch enrichment processor."""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import get_settings
from app.database import get_supabase_client
from app.enrichment.service import EnrichmentService
from app.utils.logging import setup_logging

from loguru import logger


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run enrichment pipeline on businesses")
    parser.add_argument("batch_id", nargs="?", help="Batch UUID to process")
    parser.add_argument("--all", action="store_true", help="Process all pending businesses")
    parser.add_argument(
        "--max-concurrent",
        type=int,
        default=None,
        help="Override max concurrent requests",
    )
    parser.add_argument("--limit", type=int, default=None, help="Max businesses to process")
    return parser.parse_args()


async def run(args: argparse.Namespace) -> None:
    settings = get_settings()
    db = get_supabase_client()
    service = EnrichmentService()

    max_concurrent = args.max_concurrent or settings.max_concurrent_requests

    # Load pending businesses
    query = db.table("businesses").select("id").eq("enrichment_status", "pending")

    if args.batch_id:
        query = query.eq("batch_id", args.batch_id)
    elif not args.all:
        logger.error("Provide a batch_id or use --all flag")
        sys.exit(1)

    if args.limit:
        query = query.limit(args.limit)

    response = query.execute()
    business_ids = [row["id"] for row in response.data]

    if not business_ids:
        logger.info("No pending businesses found")
        return

    logger.info(f"Starting enrichment for {len(business_ids)} businesses (max_concurrent={max_concurrent})")

    results = await service.enrich_batch(business_ids, max_concurrent=max_concurrent)

    # Summary
    succeeded = sum(1 for r in results if r.success)
    failed = sum(1 for r in results if not r.success)
    total_time = sum(r.duration_seconds or 0 for r in results)

    logger.info("=" * 60)
    logger.info(f"Enrichment batch complete")
    logger.info(f"  Total:     {len(results)}")
    logger.info(f"  Succeeded: {succeeded}")
    logger.info(f"  Failed:    {failed}")
    logger.info(f"  Time:      {total_time:.1f}s")
    logger.info("=" * 60)

    if failed > 0:
        logger.warning("Failed businesses:")
        for r in results:
            if not r.success:
                logger.warning(f"  {r.business_id}: {r.error}")

    # Update batch counts
    if args.batch_id:
        db.table("batches").update({
            "completed_count": succeeded,
            "failed_count": failed,
            "status": "completed" if failed == 0 else "completed",
        }).eq("id", args.batch_id).execute()


def main() -> None:
    setup_logging()
    args = parse_args()
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
