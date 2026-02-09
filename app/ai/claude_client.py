"""Anthropic API wrapper for review analysis."""

from __future__ import annotations

import json
from typing import Any, Optional

import anthropic
from loguru import logger

from app.ai.prompts import REVIEW_ANALYSIS_SYSTEM, REVIEW_ANALYSIS_USER_TEMPLATE
from app.config import get_settings


class ClaudeClient:
    """Wrapper around the Anthropic API for structured review analysis."""

    MODEL = "claude-3-5-sonnet-20241022"
    MAX_REVIEWS = 20
    MAX_TOKENS = 1500

    def __init__(self) -> None:
        settings = get_settings()
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    async def analyze_reviews(
        self,
        business_name: str,
        category: str,
        city: str,
        rating: float,
        reviews: list[str],
    ) -> dict[str, Any]:
        """Analyze business reviews and return structured insights.

        Args:
            business_name: Name of the business.
            category: Business category (e.g., "Dentista").
            city: City where the business is located.
            rating: Google Maps rating (0-5).
            reviews: List of review text strings.

        Returns:
            Dictionary with sentiment, themes, strengths, weaknesses, etc.
        """
        if not reviews:
            logger.warning(f"No reviews to analyze for {business_name}")
            return self._empty_result()

        truncated = reviews[: self.MAX_REVIEWS]
        review_text = "\n---\n".join(
            f"Avaliação {i + 1}: {r}" for i, r in enumerate(truncated)
        )

        user_prompt = REVIEW_ANALYSIS_USER_TEMPLATE.format(
            business_name=business_name,
            category=category or "Não especificada",
            city=city or "Não especificada",
            rating=rating or "N/A",
            review_count=len(reviews),
            review_text=review_text,
        )

        try:
            message = self.client.messages.create(
                model=self.MODEL,
                max_tokens=self.MAX_TOKENS,
                system=REVIEW_ANALYSIS_SYSTEM,
                messages=[{"role": "user", "content": user_prompt}],
            )

            response_text = message.content[0].text
            result = json.loads(response_text)
            logger.info(f"Review analysis completed for {business_name}")
            return result

        except json.JSONDecodeError:
            logger.warning(
                f"Failed to parse JSON response for {business_name}, using fallback"
            )
            return self._fallback_parse(response_text, len(truncated))
        except anthropic.APIError as e:
            logger.error(f"Anthropic API error for {business_name}: {e}")
            raise

    def _fallback_parse(self, text: str, review_count: int) -> dict[str, Any]:
        """Attempt to extract JSON from a response that may have extra text."""
        start = text.find("{")
        end = text.rfind("}") + 1
        if start != -1 and end > start:
            try:
                return json.loads(text[start:end])
            except json.JSONDecodeError:
                pass

        return {
            "sentiment": "unknown",
            "sentiment_score": None,
            "key_themes": [],
            "strengths": [],
            "weaknesses": [],
            "value_propositions": [],
            "summary": text[:500] if text else None,
            "parse_error": True,
            "review_count_analyzed": review_count,
        }

    @staticmethod
    def _empty_result() -> dict[str, Any]:
        """Return an empty result when no reviews are available."""
        return {
            "sentiment": "unknown",
            "sentiment_score": None,
            "key_themes": [],
            "strengths": [],
            "weaknesses": [],
            "value_propositions": [],
            "summary": "Nenhuma avaliação disponível para análise.",
            "review_count_analyzed": 0,
        }
