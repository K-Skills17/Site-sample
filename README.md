# LK Site Factory - Data Enrichment Pipeline

Automated data enrichment system for Brazilian dental and aesthetic clinics. Takes Google Maps scraped data and enriches it with CNPJ validation, website quality analysis, and AI-powered review insights.

## Features

- **CNPJ Validation** - Verify Brazilian company registration via ReceitaWS
- **Website Analysis** - Detect existing websites, score quality (0-100), identify platform
- **AI Review Insights** - Claude-powered sentiment analysis of Google Maps reviews in Portuguese
- **Phone Normalization** - Convert Brazilian phones to E.164 format, detect mobile numbers
- **Batch Processing** - Async pipeline with configurable concurrency and rate limiting
- **Structured Logging** - Loguru-based logging with step-by-step enrichment tracking

## Architecture

```
CSV (Google Maps) --> Import Script --> Supabase (PostgreSQL)
                                            |
                                     Enrichment Pipeline
                                     /       |        \
                              CNPJ API   Website    Claude AI
                             (ReceitaWS)  Scraper   (Reviews)
                                     \       |        /
                                      Enriched Data --> Supabase
```

## Quick Start

```bash
# 1. Clone and install
git clone https://github.com/YOUR-USERNAME/lk-site-factory.git
cd lk-site-factory
pip install -r requirements.txt

# 2. Configure
cp .env.example .env
# Edit .env with your Supabase and Anthropic API keys

# 3. Setup database
# Run scripts/setup_database.sql in Supabase SQL Editor

# 4. Verify setup
python scripts/verify_setup.py

# 5. Import and enrich
python scripts/import_scraped_data.py data/clinics.csv --batch-name "pilot"
python scripts/run_enrichment.py <batch_id>
```

## Configuration

All settings are loaded from `.env`. See `.env.example` for all options.

| Variable | Default | Description |
|----------|---------|-------------|
| `MAX_CONCURRENT_REQUESTS` | 3 | Parallel enrichment limit |
| `ENRICHMENT_DELAY_SECONDS` | 2.0 | Delay between API calls |
| `ENABLE_CNPJ_VALIDATION` | true | Toggle CNPJ lookup |
| `ENABLE_WEBSITE_SCRAPING` | true | Toggle website analysis |

## Cost Estimates (per 100 businesses)

| Service | Estimated Cost |
|---------|---------------|
| Claude API (review analysis) | ~$2.00 |
| ReceitaWS (CNPJ) | Free (3 req/min limit) |
| Supabase | Free tier sufficient |
| **Total** | **~$2.00** |

## Troubleshooting

- **ReceitaWS 429 errors**: Free tier allows 3 requests/minute. The pipeline handles this gracefully by skipping.
- **Supabase connection fails**: Ensure you're using the `service_role` key, not the `anon` key.
- **Claude JSON parse errors**: The client has fallback parsing. Check logs for details.
- **Website timeouts**: Default timeout is 10s. Some sites may be slow or block automated requests.

## Tech Stack

- Python 3.11+
- Supabase (PostgreSQL + PostGIS)
- Anthropic Claude 3.5 Sonnet
- httpx (async HTTP)
- BeautifulSoup4 + lxml
- Pydantic v2
- Loguru
- Tenacity (retry logic)
