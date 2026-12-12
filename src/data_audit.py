
"""
Fadack - Divar Data Audit
-------------------------
Audits raw Divar apartment listings without modifying the source CSV.

Run from the project root:
    python src/data_audit.py

Optional:
    python src/data_audit.py --input data/raw/divar_listings.csv
    python src/data_audit.py --output-dir data/processed
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd


# --------------------------------------------------
# Configuration
# --------------------------------------------------

DIGIT_MAP = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
    "01234567890123456789"
)

PERSIAN_NUMBER_WORDS = {
    "یک": 1,
    "یه": 1,
    "دو": 2,
    "سه": 3,
    "چهار": 4,
}

REQUIRED_COLUMNS = {
    "url",
    "title",
    "location",
    "area",
    "year_built",
    "rooms",
    "total_price_toman",
    "price_per_meter_toman",
    "raw_text",
}


# --------------------------------------------------
# Text normalization
# --------------------------------------------------

def normalize_digits(value: object) -> str:
    """Convert Persian and Arabic digits to English digits."""
    if pd.isna(value):
        return ""

    return str(value).translate(DIGIT_MAP)


# --------------------------------------------------
# Extract information from titles
# --------------------------------------------------

def parse_title_area(title: object) -> int | None:
    """
    Extract an area value explicitly followed by 'متر' or 'متری'.

    Examples:
        آپارتمان 125 متری -> 125
        فروش ۱۴۰متر -> 140
    """
    text = normalize_digits(title).replace(",", "")

    matches = re.findall(
        r"(?<!\d)(\d{2,3})\s*(?:متری|متر)",
        text
    )

    return int(matches[0]) if matches else None


def parse_title_rooms(title: object) -> int | None:
    """Extract the number of bedrooms from the listing title."""
    text = normalize_digits(title)

    match = re.search(
        r"(?<!\d)([1-4])\s*خواب",
        text
    )

    if match:
        return int(match.group(1))

    for word, number in PERSIAN_NUMBER_WORDS.items():
        if re.search(rf"{word}\s*خواب", text):
            return number

    return None


# --------------------------------------------------
# Extract location from raw text
# --------------------------------------------------

def extract_location_from_raw(raw_text: object) -> str | None:
    """
    Extract location metadata from raw Divar text.

    Example:
        دیروز در شیراز، شهرک مفتح، خ فدک
    """
    text = normalize_digits(raw_text)

    match = re.search(
        r"(?:امروز|دیروز|پریروز|[^\n]{0,20}پیش)"
        r"\s+در\s+شیراز[،,]\s*([^\n]+)",
        text
    )

    if not match:
        match = re.search(
            r"در\s+شیراز[،,]\s*([^\n]+)",
            text
        )

    if not match:
        return None

    location = match.group(1).strip()

    # Remove common interface text if present.
    location = re.split(
        r"\s+(?:زنگ خطرهای|اطلاعات تماس|چت|تماس)\b",
        location
    )[0]

    return location.strip(" ،,") or None


# --------------------------------------------------
# Listing type classification
# --------------------------------------------------

def classify_listing(title: object, raw_text: object = None) -> list[str]:
    """
    Flag potentially non-standard listings.

    Only the title is inspected to reduce false positives
    from generic Divar interface text.
    """
    text = normalize_digits(title)

    flags = []

    if re.search(
        r"مشاوره|خدمات\s*املاک|کارشناس(?:ی)?\s*املاک",
        text
    ):
        flags.append("possible_service_or_broker_ad")

    if re.search(
        r"پکیج|[2-9]\s*واحد|سه\s*واحد|چند\s*واحد",
        text
    ):
        flags.append("possible_multi_unit_listing")

    return flags


# --------------------------------------------------
# Main audit process
# --------------------------------------------------

def main() -> None:

    parser = argparse.ArgumentParser(
        description="Audit Divar apartment listing data."
    )

    parser.add_argument(
        "--input",
        default="data/raw/divar_listings.csv",
        help="Path to the raw listings CSV."
    )

    parser.add_argument(
        "--output-dir",
        default="data/processed",
        help="Directory for audit outputs."
    )

    args = parser.parse_args()

    input_path = Path(args.input)
    output_dir = Path(args.output_dir)

    # --------------------------------------------------
    # Validate paths
    # --------------------------------------------------

    if not input_path.exists():
        raise FileNotFoundError(
            f"Input file not found: {input_path}\n"
            "Run this script from the project root "
            "or provide the correct --input path."
        )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    print("Reading source data...")

    df = pd.read_csv(input_path)

    missing_columns = REQUIRED_COLUMNS - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {sorted(missing_columns)}"
        )

    print(f"Loaded {len(df)} records.")

    # --------------------------------------------------
    # Create audit dataframe
    # --------------------------------------------------

    audit = df.copy()

    audit["listing_id"] = (
        audit["url"]
        .astype(str)
        .str.rstrip("/")
        .str.split("/")
        .str[-1]
    )

    # --------------------------------------------------
    # Extract title information
    # --------------------------------------------------

    print("Extracting title information...")

    audit["title_area"] = (
        audit["title"].apply(parse_title_area)
    )

    audit["title_rooms"] = (
        audit["title"].apply(parse_title_rooms)
    )

    # --------------------------------------------------
    # Location audit
    # --------------------------------------------------

    print("Auditing locations...")

    structured_location = (
        audit["location"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    raw_location = (
        audit["raw_text"]
        .apply(extract_location_from_raw)
    )

    audit["location_extracted"] = raw_location

    audit["location_source"] = "missing"

    audit.loc[
        structured_location.ne(""),
        "location_source"
    ] = "structured"

    audit.loc[
        structured_location.eq("") & raw_location.notna(),
        "location_source"
    ] = "raw_text"

    # Preserve the original location when available.
    audit["location_for_review"] = (
        structured_location.where(
            structured_location.ne(""),
            raw_location
        )
    )

    audit["location_missing"] = (
        audit["location_for_review"].isna()
    )

    # --------------------------------------------------
    # Numeric conversion
    # --------------------------------------------------

    area = pd.to_numeric(
        audit["area"],
        errors="coerce"
    )

    title_area = pd.to_numeric(
        audit["title_area"],
        errors="coerce"
    )

    rooms = pd.to_numeric(
        audit["rooms"],
        errors="coerce"
    )

    title_rooms = pd.to_numeric(
        audit["title_rooms"],
        errors="coerce"
    )

    price = pd.to_numeric(
        audit["total_price_toman"],
        errors="coerce"
    )

    ppm = pd.to_numeric(
        audit["price_per_meter_toman"],
        errors="coerce"
    )

    # --------------------------------------------------
    # Area checks
    # --------------------------------------------------

    audit["area_suspect"] = (
        area.isna()
        | (area < 40)
        | (area > 300)
    )

    audit["title_area_mismatch"] = (
        title_area.notna()
        & area.notna()
        & ((title_area - area).abs() > 5)
    )

    # --------------------------------------------------
    # Room checks
    # --------------------------------------------------

    audit["title_rooms_mismatch"] = (
        title_rooms.notna()
        & rooms.notna()
        & (title_rooms != rooms)
    )

    # --------------------------------------------------
    # Price consistency checks
    # --------------------------------------------------

    calculated_ppm = price.div(
        area.where(area > 0)
    )

    audit["price_area_consistency"] = (
        calculated_ppm.div(
            ppm.where(ppm > 0)
        )
    )

    audit["price_area_inconsistent"] = (
        audit["price_area_consistency"].isna()
        | (
            (audit["price_area_consistency"] - 1).abs()
            > 0.03
        )
    )

    # --------------------------------------------------
    # Listing type checks
    # --------------------------------------------------

    print("Checking listing types...")

    audit["listing_type_flags"] = audit.apply(
        lambda row: "|".join(
            classify_listing(
                row["title"],
                row["raw_text"]
            )
        ),
        axis=1
    )

    audit["possible_non_single_unit_or_service"] = (
        audit["listing_type_flags"].ne("")
    )

    # --------------------------------------------------
    # Possible duplicate checks
    # --------------------------------------------------

    audit["_area"] = area
    audit["_rooms"] = rooms
    audit["_price"] = price

    duplicate_counts = (
        audit.groupby(
            ["_area", "_rooms", "_price"],
            dropna=False
        )["_area"]
        .transform("size")
    )

    audit["possible_duplicate_signature"] = (
        duplicate_counts > 1
    )

    # Remove internal helper columns.
    audit.drop(
        columns=["_area", "_rooms", "_price"],
        inplace=True
    )

    # --------------------------------------------------
    # Quality flags
    # --------------------------------------------------

    flag_columns = [
        "area_suspect",
        "title_area_mismatch",
        "title_rooms_mismatch",
        "location_missing",
        "price_area_inconsistent",
        "possible_non_single_unit_or_service",
        "possible_duplicate_signature",
    ]

    def make_flags(row: pd.Series) -> str:
        return "|".join(
            column
            for column in flag_columns
            if bool(row[column])
        )

    audit["quality_flags"] = audit.apply(
        make_flags,
        axis=1
    )

    audit["needs_manual_review"] = (
        audit["quality_flags"].ne("")
    )

    # --------------------------------------------------
    # Output files
    # --------------------------------------------------

    audit_path = output_dir / "divar_audit.csv"

    review_path = output_dir / "divar_review_queue.csv"

    summary_path = output_dir / "audit_summary.json"

    print("Saving audit files...")

    audit.to_csv(
        audit_path,
        index=False,
        encoding="utf-8-sig"
    )

    audit.loc[
        audit["needs_manual_review"]
    ].to_csv(
        review_path,
        index=False,
        encoding="utf-8-sig"
    )

    # --------------------------------------------------
    # Summary report
    # --------------------------------------------------

    summary = {
        "total_records": int(len(audit)),

        "records_needing_review": int(
            audit["needs_manual_review"].sum()
        ),

        "clean_records": int(
            (~audit["needs_manual_review"]).sum()
        ),

        "missing_locations": int(
            audit["location_missing"].sum()
        ),

        "suspicious_areas": int(
            audit["area_suspect"].sum()
        ),

        "title_area_mismatches": int(
            audit["title_area_mismatch"].sum()
        ),

        "title_rooms_mismatches": int(
            audit["title_rooms_mismatch"].sum()
        ),

        "price_area_inconsistencies": int(
            audit["price_area_inconsistent"].sum()
        ),

        "possible_non_single_unit_or_service": int(
            audit["possible_non_single_unit_or_service"].sum()
        ),

        "possible_duplicate_signatures": int(
            audit["possible_duplicate_signature"].sum()
        ),
    }

    with open(
        summary_path,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            summary,
            file,
            ensure_ascii=False,
            indent=2
        )

    # --------------------------------------------------
    # Final report
    # --------------------------------------------------

    print("\n" + "=" * 45)
    print("DATA AUDIT COMPLETED")
    print("=" * 45)

    print(f"Total records: {summary['total_records']}")
    print(
        f"Records needing review: "
        f"{summary['records_needing_review']}"
    )
    print(f"Clean records: {summary['clean_records']}")

    print("\nOutput files:")

    print(f"- {audit_path.resolve()}")
    print(f"- {review_path.resolve()}")
    print(f"- {summary_path.resolve()}")

    print("=" * 45)


if __name__ == "__main__":
    main()
