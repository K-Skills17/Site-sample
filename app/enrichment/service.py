"""Main enrichment orchestrator."""

from __future__ import annotations

import asyncio
import time
from typing import Optional

from loguru import logger

from app.config import get_settings
from app.database import get_supabase_client
from app.models import (
    Business,
    EnrichedData,
    EnrichmentResult,
    EnrichmentStatus,
    ExistingWebPresence,
    ReviewInsights,
)
from app.ai.claude_client import ClaudeClient
from app.enrichment.validators import CNPJValidator, PhoneValidator
from app.enrichment.scrapers import WebsiteScraper
from app.utils.logging import log_enrichment_step


class EnrichmentService:
    """Orchestrates the full enrichment pipeline for a business."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.db = get_supabase_client()
        self.cnpj_validator = CNPJValidator()
        self.phone_validator = PhoneValidator()
        self.website_scraper = WebsiteScraper()
        self.claude_client = ClaudeClient()

    async def enrich_business(self, business_id: str) -> EnrichmentResult:
        """Run the full enrichment pipeline for a single business.

        Steps:
            1. Load business from Supabase
            2. CNPJ validation (if enabled)
            3. Website detection and quality scoring (if enabled)
            4. AI-powered review analysis
            5. Phone normalization
            6. Save enriched data back to Supabase

        Args:
            business_id: UUID of the business to enrich.

        Returns:
            EnrichmentResult with success status and enriched data.
        """
        start = time.monotonic()
        enriched = EnrichedData()

        try:
            # Mark as processing
            self._update_status(business_id, EnrichmentStatus.PROCESSING)

            # Step 1: Load business
            log_enrichment_step(business_id, "load_business", "started")
            business = self._load_business(business_id)
            if not business:
                return EnrichmentResult(
                    business_id=business_id,
                    success=False,
                    status=EnrichmentStatus.FAILED,
                    error="Business not found",
                )
            log_enrichment_step(business_id, "load_business", "completed", name=business.business_name)

            # Step 2: CNPJ Validation
            if self.settings.enable_cnpj_validation:
                cnpj = self._extract_cnpj(business)
                if cnpj:
                    log_enrichment_step(business_id, "cnpj_validation", "started")
                    try:
                        enriched.cnpj_data = await self.cnpj_validator.validate(cnpj)
                        status = "completed" if enriched.cnpj_data else "not_found"
                        log_enrichment_step(business_id, "cnpj_validation", status)
                    except Exception as e:
                        log_enrichment_step(business_id, "cnpj_validation", "failed", error=str(e))
                else:
                    log_enrichment_step(business_id, "cnpj_validation", "skipped", reason="no_cnpj")

            # Step 3: Website detection
            if self.settings.enable_website_scraping and business.website:
                log_enrichment_step(business_id, "website_check", "started")
                try:
                    enriched.web_presence = await self.website_scraper.check_website(business.website)
                    log_enrichment_step(
                        business_id,
                        "website_check",
                        "completed",
                        score=enriched.web_presence.quality_score,
                    )
                except Exception as e:
                    enriched.web_presence = ExistingWebPresence(error=str(e))
                    log_enrichment_step(business_id, "website_check", "failed", error=str(e))
            else:
                log_enrichment_step(business_id, "website_check", "skipped")

            # Step 4: Review analysis with Claude
            reviews = self._extract_reviews(business)
            if reviews:
                log_enrichment_step(business_id, "review_analysis", "started", count=len(reviews))
                try:
                    analysis = await self.claude_client.analyze_reviews(
                        business_name=business.business_name or "",
                        category=business.category or "",
                        city=business.city or "",
                        rating=business.google_rating or 0,
                        reviews=reviews,
                    )
                    enriched.review_insights = ReviewInsights(
                        sentiment=analysis.get("sentiment"),
                        sentiment_score=analysis.get("sentiment_score"),
                        key_themes=analysis.get("key_themes", []),
                        strengths=analysis.get("strengths", []),
                        weaknesses=analysis.get("weaknesses", []),
                        value_propositions=analysis.get("value_propositions", []),
                        summary=analysis.get("summary"),
                        review_count_analyzed=len(reviews),
                        raw_analysis=analysis,
                    )
                    log_enrichment_step(business_id, "review_analysis", "completed")
                except Exception as e:
                    log_enrichment_step(business_id, "review_analysis", "failed", error=str(e))
            else:
                log_enrichment_step(business_id, "review_analysis", "skipped", reason="no_reviews")

            # Step 5: Phone normalization
            if business.phone:
                enriched.phone_normalized = self.phone_validator.normalize(business.phone)
                enriched.phone_is_mobile = self.phone_validator.is_mobile(business.phone)
                log_enrichment_step(
                    business_id,
                    "phone_normalization",
                    "completed",
                    normalized=enriched.phone_normalized,
                )

            # Step 6: Save to Supabase
            log_enrichment_step(business_id, "save_results", "started")
            self._save_enrichment(business_id, enriched)
            self._update_status(business_id, EnrichmentStatus.COMPLETED)
            log_enrichment_step(business_id, "save_results", "completed")

            duration = time.monotonic() - start
            logger.info(f"Enrichment completed for {business_id} in {duration:.1f}s")

            return EnrichmentResult(
                business_id=business_id,
                success=True,
                status=EnrichmentStatus.COMPLETED,
                enriched_data=enriched,
                duration_seconds=round(duration, 1),
            )

        except Exception as e:
            duration = time.monotonic() - start
            logger.error(f"Enrichment failed for {business_id}: {e}")
            self._update_status(business_id, EnrichmentStatus.FAILED)
            self._log_enrichment_error(business_id, str(e))

            return EnrichmentResult(
                business_id=business_id,
                success=False,
                status=EnrichmentStatus.FAILED,
                error=str(e),
                duration_seconds=round(duration, 1),
            )

    async def enrich_batch(
        self,
        business_ids: list[str],
        max_concurrent: int = 5,
    ) -> list[EnrichmentResult]:
        """Enrich multiple businesses with concurrency control.

        Args:
            business_ids: List of business UUIDs to enrich.
            max_concurrent: Maximum parallel enrichments.

        Returns:
            List of EnrichmentResult for each business.
        """
        semaphore = asyncio.Semaphore(max_concurrent)
        delay = self.settings.enrichment_delay_seconds

        async def _enrich_with_limit(bid: str, index: int) -> EnrichmentResult:
            async with semaphore:
                if index > 0:
                    await asyncio.sleep(delay)
                return await self.enrich_business(bid)

        tasks = [
            _enrich_with_limit(bid, i) for i, bid in enumerate(business_ids)
        ]
        return await asyncio.gather(*tasks)

    def _load_business(self, business_id: str) -> Optional[Business]:
        """Load a business record from Supabase."""
        response = (
            self.db.table("businesses")
            .select("*")
            .eq("id", business_id)
            .execute()
        )
        if not response.data:
            return None
        row = response.data[0]
        return Business(**row)

    def _update_status(self, business_id: str, status: EnrichmentStatus) -> None:
        """Update the enrichment status in Supabase."""
        update_data = {"enrichment_status": status.value}
        if status == EnrichmentStatus.PROCESSING:
            update_data["enrichment_started_at"] = "now()"
        elif status in (EnrichmentStatus.COMPLETED, EnrichmentStatus.FAILED):
            update_data["enrichment_completed_at"] = "now()"

        self.db.table("businesses").update(update_data).eq("id", business_id).execute()

    def _save_enrichment(self, business_id: str, enriched: EnrichedData) -> None:
        """Save enrichment results back to Supabase."""
        data = enriched.model_dump(mode="json")

        update_payload = {
            "enriched_data": data,
            "has_cnpj": enriched.cnpj_data is not None,
            "has_existing_website": (
                enriched.web_presence is not None
                and enriched.web_presence.is_accessible
            ),
        }

        if enriched.web_presence:
            update_payload["existing_website_quality_score"] = enriched.web_presence.quality_score

        self.db.table("businesses").update(update_payload).eq("id", business_id).execute()

    def _log_enrichment_error(self, business_id: str, error: str) -> None:
        """Write an error log entry to the enrichment_logs table."""
        try:
            self.db.table("enrichment_logs").insert({
                "business_id": business_id,
                "step": "pipeline",
                "status": "failed",
                "details": {"error": error},
            }).execute()
        except Exception as e:
            logger.error(f"Failed to write enrichment log: {e}")

    @staticmethod
    def _extract_cnpj(business: Business) -> Optional[str]:
        """Extract CNPJ from google_maps_data if present."""
        if not business.google_maps_data:
            return None
        return business.google_maps_data.get("cnpj")

    @staticmethod
    def _extract_reviews(business: Business) -> list[str]:
        """Extract review texts from google_maps_data."""
        if not business.google_maps_data:
            return []
        reviews_raw = business.google_maps_data.get("reviews", [])
        if isinstance(reviews_raw, list):
            return [
                r.get("text", "") if isinstance(r, dict) else str(r)
                for r in reviews_raw
                if r
            ]
        return []
