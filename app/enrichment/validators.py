"""CNPJ and phone validation utilities."""

from __future__ import annotations

import re
from typing import Optional

import httpx
import phonenumbers
from loguru import logger

from app.config import get_settings
from app.models import CNPJData
from app.utils.retry import http_retry

RECEITAWS_BASE = "https://www.receitaws.com.br/v1/cnpj"


class CNPJValidator:
    """Validates and enriches CNPJ data via ReceitaWS."""

    @staticmethod
    def clean(cnpj: str) -> str:
        """Remove formatting characters from a CNPJ string."""
        return re.sub(r"\D", "", cnpj)

    @http_retry
    async def validate(self, cnpj: str) -> Optional[CNPJData]:
        """Look up a CNPJ via ReceitaWS and return structured data.

        Args:
            cnpj: CNPJ string (with or without formatting).

        Returns:
            CNPJData if found, None if invalid or unavailable.
        """
        cleaned = self.clean(cnpj)
        if len(cleaned) != 14:
            logger.warning(f"Invalid CNPJ length: {cnpj}")
            return None

        url = f"{RECEITAWS_BASE}/{cleaned}"
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(url)

            if response.status_code == 429:
                logger.warning("ReceitaWS rate limit hit, skipping CNPJ lookup")
                return None

            if response.status_code != 200:
                logger.warning(f"ReceitaWS returned {response.status_code} for {cleaned}")
                return None

            data = response.json()

            if data.get("status") == "ERROR":
                logger.info(f"CNPJ {cleaned} not found: {data.get('message')}")
                return None

            return CNPJData(
                cnpj=cleaned,
                razao_social=data.get("nome"),
                nome_fantasia=data.get("fantasia"),
                situacao=data.get("situacao"),
                tipo=data.get("tipo"),
                abertura=data.get("abertura"),
                natureza_juridica=data.get("natureza_juridica"),
                atividade_principal=data.get("atividade_principal"),
                atividades_secundarias=data.get("atividades_secundarias"),
                logradouro=data.get("logradouro"),
                numero=data.get("numero"),
                complemento=data.get("complemento"),
                bairro=data.get("bairro"),
                municipio=data.get("municipio"),
                uf=data.get("uf"),
                cep=data.get("cep"),
                email=data.get("email"),
                telefone=data.get("telefone"),
                capital_social=data.get("capital_social"),
                raw_response=data,
            )


class PhoneValidator:
    """Brazilian phone number normalization and classification."""

    COUNTRY_CODE = "BR"

    def normalize(self, phone: str) -> Optional[str]:
        """Normalize a Brazilian phone number to E.164 format (+55...).

        Args:
            phone: Raw phone string in any common Brazilian format.

        Returns:
            E.164 formatted string or None if invalid.
        """
        if not phone:
            return None

        cleaned = re.sub(r"[^\d+]", "", phone)
        if not cleaned:
            return None

        try:
            parsed = phonenumbers.parse(cleaned, self.COUNTRY_CODE)
            if phonenumbers.is_valid_number(parsed):
                return phonenumbers.format_number(
                    parsed, phonenumbers.PhoneNumberFormat.E164
                )
        except phonenumbers.NumberParseException:
            pass

        logger.debug(f"Could not normalize phone: {phone}")
        return None

    def is_mobile(self, phone: str) -> bool:
        """Check if a Brazilian phone number is a mobile number (9-digit).

        Mobile numbers in Brazil have 9 digits after the area code and
        start with 9.
        """
        if not phone:
            return False

        try:
            parsed = phonenumbers.parse(phone, self.COUNTRY_CODE)
            number_type = phonenumbers.number_type(parsed)
            return number_type == phonenumbers.PhoneNumberType.MOBILE
        except phonenumbers.NumberParseException:
            return False
