"""Website detection and quality scoring."""

from __future__ import annotations

import re
from typing import Optional

import httpx
from bs4 import BeautifulSoup
from loguru import logger

from app.models import ExistingWebPresence
from app.utils.retry import http_retry

PLATFORM_SIGNATURES = {
    "WordPress": ["wp-content", "wp-includes", "wordpress"],
    "Wix": ["wix.com", "wixsite.com", "_wix_browser_sess"],
    "Squarespace": ["squarespace.com", "sqsp.net"],
    "Webflow": ["webflow.com", "wf-", "webflow"],
    "Shopify": ["shopify.com", "cdn.shopify"],
    "Blogger": ["blogger.com", "blogspot.com"],
    "GoDaddy": ["godaddysites.com", "godaddy.com"],
    "Duda": ["dudaone.com", "duda.co"],
}


class WebsiteScraper:
    """Checks website existence and calculates a quality score."""

    TIMEOUT = 10
    USER_AGENT = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )

    @http_retry
    async def check_website(self, url: str) -> ExistingWebPresence:
        """Analyze a website URL and return quality metrics.

        Args:
            url: Website URL (https:// will be prepended if missing).

        Returns:
            ExistingWebPresence with quality score and feature flags.
        """
        result = ExistingWebPresence(url=url)

        if not url:
            result.error = "No URL provided"
            return result

        url = self._ensure_https(url)
        result.url = url

        try:
            async with httpx.AsyncClient(
                timeout=self.TIMEOUT,
                follow_redirects=True,
                headers={"User-Agent": self.USER_AGENT},
                verify=True,
            ) as client:
                response = await client.get(url)

            result.is_accessible = response.status_code == 200
            result.ssl_enabled = str(response.url).startswith("https://")

            if not result.is_accessible:
                result.error = f"HTTP {response.status_code}"
                return result

            html = response.text
            result.content_length = len(html)
            soup = BeautifulSoup(html, "lxml")

            result.page_title = self._get_title(soup)
            result.meta_description = self._get_meta_description(soup)
            result.has_whatsapp = self._has_whatsapp(html)
            result.has_contact_form = self._has_contact_form(soup)
            result.has_google_analytics = self._has_analytics(html)
            result.has_mobile_viewport = self._has_mobile_viewport(soup)
            result.has_schema_org = self._has_schema_org(html)
            result.detected_platform = self._detect_platform(html)
            result.technologies = self._detect_technologies(html, soup)
            result.quality_score = self._calculate_quality_score(result)

            logger.info(f"Website analysis complete: {url} (score: {result.quality_score})")

        except httpx.ConnectError:
            result.error = "Connection failed"
        except httpx.TimeoutException:
            result.error = "Request timed out"
        except Exception as e:
            result.error = str(e)
            logger.error(f"Website check failed for {url}: {e}")

        return result

    @staticmethod
    def _ensure_https(url: str) -> str:
        url = url.strip()
        if not url.startswith(("http://", "https://")):
            url = f"https://{url}"
        return url

    @staticmethod
    def _get_title(soup: BeautifulSoup) -> Optional[str]:
        tag = soup.find("title")
        return tag.get_text(strip=True) if tag else None

    @staticmethod
    def _get_meta_description(soup: BeautifulSoup) -> Optional[str]:
        tag = soup.find("meta", attrs={"name": "description"})
        return tag.get("content", "").strip() if tag else None

    @staticmethod
    def _has_whatsapp(html: str) -> bool:
        patterns = [
            r"wa\.me",
            r"whatsapp\.com",
            r"api\.whatsapp",
            r"whatsapp",
        ]
        return any(re.search(p, html, re.IGNORECASE) for p in patterns)

    @staticmethod
    def _has_contact_form(soup: BeautifulSoup) -> bool:
        forms = soup.find_all("form")
        for form in forms:
            inputs = form.find_all("input")
            if len(inputs) >= 2:
                return True
        return False

    @staticmethod
    def _has_analytics(html: str) -> bool:
        patterns = [
            r"google-analytics\.com",
            r"googletagmanager\.com",
            r"gtag\(",
            r"UA-\d+-\d+",
            r"G-[A-Z0-9]+",
        ]
        return any(re.search(p, html) for p in patterns)

    @staticmethod
    def _has_mobile_viewport(soup: BeautifulSoup) -> bool:
        viewport = soup.find("meta", attrs={"name": "viewport"})
        return viewport is not None

    @staticmethod
    def _has_schema_org(html: str) -> bool:
        return "schema.org" in html

    @staticmethod
    def _detect_platform(html: str) -> Optional[str]:
        html_lower = html.lower()
        for platform, signatures in PLATFORM_SIGNATURES.items():
            if any(sig in html_lower for sig in signatures):
                return platform
        return None

    @staticmethod
    def _detect_technologies(html: str, soup: BeautifulSoup) -> list[str]:
        techs = []
        if "jquery" in html.lower():
            techs.append("jQuery")
        if "bootstrap" in html.lower():
            techs.append("Bootstrap")
        if "react" in html.lower() or "__NEXT_DATA__" in html:
            techs.append("React")
        if "vue" in html.lower():
            techs.append("Vue.js")
        if soup.find("link", attrs={"rel": "icon"}):
            techs.append("Favicon")
        return techs

    @staticmethod
    def _calculate_quality_score(result: ExistingWebPresence) -> int:
        """Calculate a 0-100 quality score based on detected features."""
        score = 0

        if result.is_accessible:
            score += 15
        if result.ssl_enabled:
            score += 15
        if result.has_mobile_viewport:
            score += 15
        if result.has_whatsapp:
            score += 10
        if result.has_contact_form:
            score += 10
        if result.has_google_analytics:
            score += 10
        if result.has_schema_org:
            score += 10
        if result.page_title:
            score += 5
        if result.meta_description:
            score += 5
        if result.content_length > 5000:
            score += 5

        return min(score, 100)
