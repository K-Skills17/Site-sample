"""Basic tests for Pydantic models."""

import pytest

from app.models import (
    Business,
    CNPJData,
    EnrichedData,
    EnrichmentResult,
    EnrichmentStatus,
    ExistingWebPresence,
    ReviewInsights,
)


class TestEnrichmentStatus:
    def test_enum_values(self):
        assert EnrichmentStatus.PENDING.value == "pending"
        assert EnrichmentStatus.PROCESSING.value == "processing"
        assert EnrichmentStatus.COMPLETED.value == "completed"
        assert EnrichmentStatus.FAILED.value == "failed"

    def test_enum_count(self):
        assert len(EnrichmentStatus) == 4


class TestBusiness:
    def test_default_values(self):
        biz = Business()
        assert biz.enrichment_status == EnrichmentStatus.PENDING
        assert biz.id is None
        assert biz.business_name is None

    def test_with_data(self):
        biz = Business(
            business_name="Clínica Sorriso",
            city="São Paulo",
            state="SP",
            category="Dentista",
            google_rating=4.5,
            review_count=120,
        )
        assert biz.business_name == "Clínica Sorriso"
        assert biz.google_rating == 4.5
        assert biz.review_count == 120

    def test_google_maps_data_jsonb(self):
        biz = Business(
            google_maps_data={"name": "Test", "reviews": [{"text": "Great!"}]}
        )
        assert biz.google_maps_data["name"] == "Test"
        assert len(biz.google_maps_data["reviews"]) == 1


class TestCNPJData:
    def test_basic(self):
        data = CNPJData(cnpj="12345678000100", razao_social="Test LTDA")
        assert data.cnpj == "12345678000100"
        assert data.razao_social == "Test LTDA"

    def test_optional_fields(self):
        data = CNPJData(cnpj="12345678000100")
        assert data.nome_fantasia is None
        assert data.email is None


class TestExistingWebPresence:
    def test_defaults(self):
        web = ExistingWebPresence()
        assert web.quality_score == 0
        assert web.is_accessible is False
        assert web.technologies == []

    def test_quality_score_bounds(self):
        web = ExistingWebPresence(quality_score=100)
        assert web.quality_score == 100

        with pytest.raises(Exception):
            ExistingWebPresence(quality_score=101)

        with pytest.raises(Exception):
            ExistingWebPresence(quality_score=-1)


class TestReviewInsights:
    def test_defaults(self):
        insights = ReviewInsights()
        assert insights.key_themes == []
        assert insights.strengths == []
        assert insights.review_count_analyzed == 0

    def test_sentiment_score_bounds(self):
        insights = ReviewInsights(sentiment_score=0.85)
        assert insights.sentiment_score == 0.85

        with pytest.raises(Exception):
            ReviewInsights(sentiment_score=1.5)


class TestEnrichedData:
    def test_defaults(self):
        data = EnrichedData()
        assert data.cnpj_data is None
        assert data.web_presence is None
        assert data.enrichment_steps == []

    def test_serialization(self):
        data = EnrichedData(
            phone_normalized="+5511999999999",
            phone_is_mobile=True,
        )
        dumped = data.model_dump(mode="json")
        assert dumped["phone_normalized"] == "+5511999999999"
        assert dumped["phone_is_mobile"] is True


class TestEnrichmentResult:
    def test_success(self):
        result = EnrichmentResult(
            business_id="abc-123",
            success=True,
            status=EnrichmentStatus.COMPLETED,
            duration_seconds=15.3,
        )
        assert result.success is True
        assert result.error is None

    def test_failure(self):
        result = EnrichmentResult(
            business_id="abc-123",
            success=False,
            status=EnrichmentStatus.FAILED,
            error="Connection timeout",
        )
        assert result.success is False
        assert "timeout" in result.error.lower()
