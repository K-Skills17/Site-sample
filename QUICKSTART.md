# Quick Start Guide (15 minutes)

## Prerequisites

- Python 3.11+
- A Supabase account (free tier works)
- An Anthropic API key
- A CSV file with Google Maps scraped data

## Step 1: Install Dependencies (2 min)

```bash
cd lk-site-factory
python -m venv venv
venv\Scripts\activate       # Windows
# source venv/bin/activate  # Mac/Linux
pip install -r requirements.txt
```

## Step 2: Configure Environment (3 min)

```bash
cp .env.example .env
```

Edit `.env` with your actual keys:
- `SUPABASE_URL` - from Supabase Dashboard > Settings > API
- `SUPABASE_KEY` - use the **service_role** key (not anon)
- `ANTHROPIC_API_KEY` - from console.anthropic.com

## Step 3: Setup Database (3 min)

1. Open your Supabase project dashboard
2. Go to SQL Editor
3. Copy the contents of `scripts/setup_database.sql`
4. Run the query

## Step 4: Verify Setup (1 min)

```bash
python scripts/verify_setup.py
```

All checks should show checkmarks. Fix any failures before proceeding.

## Step 5: Import and Enrich (5 min)

```bash
# Import your CSV data
python scripts/import_scraped_data.py data/your_file.csv --batch-name "pilot_test"

# Note the batch_id from the output, then run:
python scripts/run_enrichment.py <batch_id>
```

## Success Criteria

After enrichment completes, check your Supabase `businesses` table:
- `enrichment_status` should be `completed`
- `enriched_data` JSONB column should contain review insights, phone data, etc.
- `has_existing_website` and `existing_website_quality_score` should be populated

## CSV Format

Your CSV should have these columns (names are flexible, see `import_scraped_data.py`):

| Column | Description | Example |
|--------|-------------|---------|
| name | Business name | Clinica Sorriso |
| address | Full address | Rua das Flores, 123 |
| city | City | Sao Paulo |
| phone | Phone number | (11) 99999-9999 |
| category | Business type | Dentista |
| rating | Google rating | 4.5 |
| reviews | Review count | 120 |
| website | Website URL | www.clinicasorriso.com.br |

## Next Steps

- Test a single business: `python scripts/test_enrichment.py`
- Check logs: `logs/enrichment_YYYY-MM-DD.log`
- View data in Supabase Table Editor
