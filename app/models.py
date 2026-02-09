"""Pydantic models for all data structures."""

from __future__ import annotations

import enum
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class EnrichmentStatus(str, enum.Enum):
    """Status of the enrichment pipeline for a business."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class CNPJData(BaseModel):
    """Brazilian company registration data from ReceitaWS."""

    cnpj: str
    razao_social: Optional[str] = None
    nome_fantasia: Optional[str] = None
    situacao: Optional[str] = None
    tipo: Optional[str] = None
    abertura: Optional[str] = None
    natureza_juridica: Optional[str] = None
    atividade_principal: Optional[list[dict[str, str]]] = None
    atividades_secundarias: Optional[list[dict[str, str]]] = None
    logradouro: Optional[str] = None
    numero: Optional[str] = None
    complemento: Optional[str] = None
    bairro: Optional[str] = None
    municipio: Optional[str] = None
    uf: Optional[str] = None
    cep: Optional[str] = None
    email: Optional[str] = None
    telefone: Optional[str] = None
    capital_social: Optional[str] = None
    raw_response: Optional[dict[str, Any]] = None


class ExistingWebPresence(BaseModel):
    """Website detection and quality scoring results."""

    url: Optional[str] = None
    is_accessible: bool = False
    ssl_enabled: bool = False
    quality_score: int = Field(default=0, ge=0, le=100)
    has_whatsapp: bool = False
    has_contact_form: bool = False
    has_google_analytics: bool = False
    has_mobile_viewport: bool = False
    has_schema_org: bool = False
    content_length: int = 0
    detected_platform: Optional[str] = None
    page_title: Optional[str] = None
    meta_description: Optional[str] = None
    technologies: list[str] = Field(default_factory=list)
    error: Optional[str] = None


class ReviewInsights(BaseModel):
    """Claude AI analysis of business reviews."""

    sentiment: Optional[str] = None
    sentiment_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    key_themes: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    value_propositions: list[str] = Field(default_factory=list)
    summary: Optional[str] = None
    review_count_analyzed: int = 0
    raw_analysis: Optional[dict[str, Any]] = None


class EnrichedData(BaseModel):
    """Complete enrichment results for a business."""

    cnpj_data: Optional[CNPJData] = None
    web_presence: Optional[ExistingWebPresence] = None
    review_insights: Optional[ReviewInsights] = None
    phone_normalized: Optional[str] = None
    phone_is_mobile: Optional[bool] = None
    enrichment_steps: list[dict[str, Any]] = Field(default_factory=list)
    enriched_at: datetime = Field(default_factory=datetime.utcnow)


class Business(BaseModel):
    """Main business entity from Google Maps scraping."""

    id: Optional[str] = None
    google_maps_data: Optional[dict[str, Any]] = None
    business_name: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    phone: Optional[str] = None
    category: Optional[str] = None
    google_rating: Optional[float] = None
    review_count: Optional[int] = None
    website: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    enrichment_status: EnrichmentStatus = EnrichmentStatus.PENDING
    enriched_data: Optional[dict[str, Any]] = None
    batch_id: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class EnrichmentResult(BaseModel):
    """Wrapper for an enrichment operation result."""

    business_id: str
    success: bool
    status: EnrichmentStatus
    enriched_data: Optional[EnrichedData] = None
    error: Optional[str] = None
    duration_seconds: Optional[float] = None
