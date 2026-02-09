"""Import Google Maps scraped CSV data into Supabase."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

# Allow running from project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import get_settings
from app.database import get_supabase_client


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Import scraped Google Maps CSV data into Supabase"
    )
    parser.add_argument("csv_path", help="Path to the CSV file")
    parser.add_argument("--batch-name", default="manual_import", help="Batch name")
    parser.add_argument("--limit", type=int, default=None, help="Max rows to import")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    csv_path = Path(args.csv_path)

    if not csv_path.exists():
        print(f"Error: File not found: {csv_path}")
        sys.exit(1)

    settings = get_settings()
    db = get_supabase_client()

    # Create batch
    batch_resp = db.table("batches").insert({
        "name": args.batch_name,
        "target_count": 0,
        "status": "pending",
    }).execute()
    batch_id = batch_resp.data[0]["id"]
    print(f"Created batch: {batch_id}")

    # Read CSV
    rows: list[dict] = []
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            if args.limit and i >= args.limit:
                break
            rows.append(row)

    print(f"Read {len(rows)} rows from {csv_path.name}")

    # Expected CSV columns mapping
    # Adjust these to match your actual CSV column names
    COLUMN_MAP = {
        "name": "business_name",
        "address": "address",
        "city": "city",
        "state": "state",
        "phone": "phone",
        "website": "website",
        "category": "category",
        "rating": "google_rating",
        "reviews": "review_count",
        "latitude": "latitude",
        "longitude": "longitude",
    }

    businesses = []
    for row in rows:
        business = {
            "google_maps_data": json.loads(json.dumps(row)),  # store raw CSV row
            "batch_id": batch_id,
            "enrichment_status": "pending",
        }

        for csv_col, db_col in COLUMN_MAP.items():
            value = row.get(csv_col, "").strip() if csv_col in row else None
            if value:
                if db_col == "google_rating":
                    try:
                        business[db_col] = float(value)
                    except ValueError:
                        pass
                elif db_col == "review_count":
                    try:
                        business[db_col] = int(value)
                    except ValueError:
                        pass
                elif db_col in ("latitude", "longitude"):
                    try:
                        business[db_col] = float(value)
                    except ValueError:
                        pass
                else:
                    business[db_col] = value

        # Store reviews as JSON array in google_maps_data if present
        reviews_text = row.get("review_texts", row.get("reviews_text", ""))
        if reviews_text:
            gmd = business["google_maps_data"]
            if isinstance(gmd, dict):
                gmd["reviews"] = [
                    {"text": r.strip()} for r in reviews_text.split("|||") if r.strip()
                ]
                business["google_maps_data"] = gmd

        businesses.append(business)

    # Bulk insert (Supabase supports batch insert)
    if businesses:
        BATCH_SIZE = 50
        inserted = 0
        for i in range(0, len(businesses), BATCH_SIZE):
            chunk = businesses[i : i + BATCH_SIZE]
            db.table("businesses").insert(chunk).execute()
            inserted += len(chunk)
            print(f"  Inserted {inserted}/{len(businesses)}...")

    # Update batch target count
    db.table("batches").update({
        "target_count": len(businesses),
    }).eq("id", batch_id).execute()

    print(f"\nImport complete!")
    print(f"  Batch ID: {batch_id}")
    print(f"  Businesses imported: {len(businesses)}")
    print(f"\nNext step:")
    print(f"  python scripts/run_enrichment.py {batch_id}")


if __name__ == "__main__":
    main()
