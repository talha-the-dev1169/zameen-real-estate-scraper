"""Generate reproducible synthetic datasets for the public portfolio."""

import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


ROOT_DIR = Path(__file__).resolve().parent.parent
SAMPLES_DIR = ROOT_DIR / "samples"

SAMPLE_SIZE = 50
RANDOM_SEED = 42

PKT = timezone(timedelta(hours=5))

LOCATIONS = [
    "G-10, Islamabad",
    "G-11, Islamabad",
    "G-13, Islamabad",
    "F-10, Islamabad",
    "F-11, Islamabad",
    "E-11, Islamabad",
    "I-8, Islamabad",
    "DHA Phase 2, Islamabad",
    "Bahria Enclave, Islamabad",
    "B-17, Islamabad",
]

PROPERTY_TYPES = {
    "House": (3, 6, 1800, 4500, 90000, 450000),
    "Flat": (1, 3, 600, 1800, 35000, 180000),
    "Upper Portion": (2, 4, 1125, 2700, 50000, 180000),
    "Lower Portion": (2, 4, 1125, 2700, 60000, 200000),
    "Penthouse": (2, 5, 1800, 4000, 150000, 500000),
}

FEATURES = [
    "Spacious",
    "Well Maintained",
    "Modern",
    "Newly Built",
    "Beautiful",
    "Fully Furnished",
]


def generate_records() -> pd.DataFrame:
    """Create synthetic property records with a fixed random seed."""

    rng = random.Random(RANDOM_SEED)

    records = []

    start_date = datetime(
        2026, 12, 30, 12, 0, tzinfo=PKT
    )

    property_types = list(PROPERTY_TYPES)

    for index in range(SAMPLE_SIZE):
        property_id = f"SAMPLE-{index + 1:04d}"

        property_type = property_types[
            index % len(property_types)
        ]

        location = rng.choice(LOCATIONS)
        feature = rng.choice(FEATURES)

        (
            min_beds,
            max_beds,
            min_area,
            max_area,
            min_price,
            max_price,
        ) = PROPERTY_TYPES[property_type]

        bedrooms = rng.randint(min_beds, max_beds)
        bathrooms = bedrooms + rng.randint(0, 1)

        area = rng.randrange(
            min_area,
            max_area + 1,
            25,
        )

        price = rng.randrange(
            min_price,
            max_price + 1,
            5000,
        )

        posted_date = start_date - timedelta(
            hours=index * 3
        )

        title = (
            f"{feature} {bedrooms} Bedroom "
            f"{property_type} For Rent"
        )

        description = (
            f"{feature} {property_type.lower()} available "
            f"for rent in {location}, featuring "
            f"{bedrooms} bedrooms and {bathrooms} bathrooms."
        )

        record = {
            "Property ID": property_id,
            "Property Title": title,
            "Rental Price (PKR)": price,
            "Purpose": "For Rent",
            "Location": location,
            "Bedrooms": bedrooms,
            "Bathrooms": bathrooms,
            "Property Area (sq ft)": area,
            "Property Type": property_type,
            "Description": description,
            "Agency Name": f"Sample Agency {index % 10 + 1:02d}",
            "Posted Date": posted_date.isoformat(),
            "Property URL": (
                f"https://example.com/property/{property_id}"
            ),
            "URL Source": "Synthetic",
            "Detail Status": "Sample",
            "Description Source": "Synthetic",
            "Rent Frequency": "",
            "Area Review": "",
        }

        records.append(record)

    return pd.DataFrame(records)


def validate_samples(df: pd.DataFrame) -> None:
    """Validate sample dataset quality."""

    if len(df) != SAMPLE_SIZE:
        raise ValueError("Unexpected sample size.")

    if not df["Property ID"].is_unique:
        raise ValueError("Duplicate property IDs detected.")

    if not df["Rental Price (PKR)"].gt(0).all():
        raise ValueError("Invalid rental prices detected.")

    if not df["Property Area (sq ft)"].gt(0).all():
        raise ValueError("Invalid property areas detected.")

    if not df["Purpose"].eq("For Rent").all():
        raise ValueError("Invalid property purpose detected.")

    if not df["Location"].str.contains("Islamabad").all():
        raise ValueError("Invalid property location detected.")

    if not df["Posted Date"].is_monotonic_decreasing:
        raise ValueError("Incorrect date sorting.")


def export_samples(df: pd.DataFrame) -> None:
    """Export samples to CSV and formatted Excel."""

    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

    csv_path = SAMPLES_DIR / "sample_rentals.csv"
    excel_path = SAMPLES_DIR / "sample_rentals.xlsx"

    df.to_csv(
        csv_path,
        index=False,
        encoding="utf-8-sig",
    )

    with pd.ExcelWriter(
        excel_path,
        engine="openpyxl",
    ) as writer:

        df.to_excel(
            writer,
            index=False,
            sheet_name="Rentals",
        )

        worksheet = writer.sheets["Rentals"]

        worksheet.freeze_panes = "C2"
        worksheet.auto_filter.ref = worksheet.dimensions

        column_widths = [
            18, 48, 24, 16, 32, 14,
            15, 24, 22, 60, 24, 32,
            50, 18, 20, 24, 20, 20,
        ]

        for index, width in enumerate(
            column_widths,
            start=1,
        ):
            letter = get_column_letter(index)
            worksheet.column_dimensions[letter].width = width

        worksheet.row_dimensions[1].height = 26

        for cell in worksheet[1]:
            cell.fill = PatternFill(
                fill_type="solid",
                fgColor="13465B",
            )

            cell.font = Font(
                bold=True,
                color="FFFFFF",
            )

            cell.alignment = Alignment(
                horizontal="center",
                vertical="center",
            )

        for cell in worksheet["C"][1:]:
            cell.number_format = '"PKR" #,##0.00'

        for cell in worksheet["H"][1:]:
            cell.number_format = '#,##0.00'

        for cell in worksheet["M"][1:]:
            if cell.value:
                cell.hyperlink = cell.value
                cell.style = "Hyperlink"

    print(f"CSV saved: {csv_path}")
    print(f"Excel saved: {excel_path}")


def main() -> None:
    """Generate, validate and export portfolio samples."""

    print("=" * 50)
    print("GENERATING SYNTHETIC PORTFOLIO SAMPLES")
    print("=" * 50)

    df = generate_records()

    validate_samples(df)

    export_samples(df)

    print()
    print(f"Total records: {len(df)}")
    print(f"Total columns: {len(df.columns)}")
    print(f"Unique IDs: {df['Property ID'].nunique()}")
    print(f"Duplicates: {df['Property ID'].duplicated().sum()}")
    print("Validation: PASSED")
    print("Sample generation completed successfully.")


if __name__ == "__main__":
    main()