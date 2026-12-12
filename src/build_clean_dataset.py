
from pathlib import Path
import pandas as pd

# Paths
ROOT = Path(__file__).resolve().parent.parent
INPUT = ROOT / "data" / "raw" / "divar_listings.csv"
OUTPUT = ROOT / "data" / "processed" / "divar_clean.csv"

# Manually verified corrections
CORRECTIONS = {
    "waK4Svhl": {
        "area": 157,
    },
    "gaKjl8lL": {
        "area": 125,
        "rooms": 2,
        "year_built": 1405,
        "total_price_toman": 16_000_000_000,
    },
}

# Exclude listings that are not individual apartment sales
EXCLUDED_IDS = {
    "waG4aj01",
}


def get_listing_id(url):
    return str(url).rstrip("/").split("/")[-1]


def main():
    if not INPUT.exists():
        raise FileNotFoundError(f"Input file not found: {INPUT}")

    df = pd.read_csv(INPUT)

    required = [
        "url",
        "title",
        "location",
        "area",
        "year_built",
        "rooms",
        "floor",
        "total_price_toman",
        "raw_text",
    ]

    missing = [col for col in required if col not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")

    df["listing_id"] = df["url"].apply(get_listing_id)

    # Apply verified corrections
    for listing_id, changes in CORRECTIONS.items():
        mask = df["listing_id"] == listing_id

        if mask.any():
            for column, value in changes.items():
                df.loc[mask, column] = value
        else:
            print(f"WARNING: Correction ID not found: {listing_id}")

    # Exclude non-individual property package
    before = len(df)
    df = df[~df["listing_id"].isin(EXCLUDED_IDS)].copy()
    excluded_count = before - len(df)

    # Convert numeric columns
    numeric_columns = [
        "area",
        "year_built",
        "rooms",
        "total_price_toman",
    ]

    for col in numeric_columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Keep records with valid target and essential features
    valid = (
        df["area"].between(40, 300)
        & df["total_price_toman"].gt(0)
        & df["rooms"].between(1, 5)
        & df["year_built"].between(1300, 1500)
    )

    invalid_count = int((~valid).sum())
    df = df.loc[valid].copy()

    # Recover missing locations from raw text
    def extract_location(raw_text):
        if pd.isna(raw_text):
            return None

        import re

        text = str(raw_text)
        match = re.search(
            r"در\s+شیراز[،,]\s*([^\n]+)",
            text
        )

        if not match:
            return None

        return match.group(1).strip(" ،,")

    location = df["location"].fillna("").astype(str).str.strip()
    recovered = df["raw_text"].apply(extract_location)

    df["location"] = location.where(location.ne(""), recovered)
    df["location"] = df["location"].fillna("نامشخص")

    # Recalculate price per square meter
    df["price_per_meter_toman"] = (
        df["total_price_toman"] / df["area"]
    ).round(0).astype("int64")

    # Select model dataset columns
    output_columns = [
        "listing_id",
        "title",
        "location",
        "area",
        "year_built",
        "rooms",
        "floor",
        "total_price_toman",
        "price_per_meter_toman",
    ]

    clean = df[output_columns].copy()

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    clean.to_csv(OUTPUT, index=False, encoding="utf-8-sig")

    print("\nCLEAN DATASET CREATED")
    print("-" * 35)
    print(f"Original records: {before}")
    print(f"Excluded package listings: {excluded_count}")
    print(f"Invalid records removed: {invalid_count}")
    print(f"Final training records: {len(clean)}")
    print(f"Output: {OUTPUT}")
    print("-" * 35)


if __name__ == "__main__":
    main()
