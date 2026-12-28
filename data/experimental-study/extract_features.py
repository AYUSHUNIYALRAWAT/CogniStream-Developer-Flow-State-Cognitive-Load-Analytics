"""Extract participant-matched EEG features with validation."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

BANDS = ["Delta", "Theta", "Alpha", "Beta"]

REGIONS = [
    "Frontal",
    "TempDir",
    "TempEsq",
    "Ocipita",
]

TASKS = ["BL01", "BL02", "BL03", "BL04"]

BASELINE = "IBOE"

KEYS = ["Participante", "Atividade", "Wave"]

ROOT = Path(__file__).resolve().parent


def extract_features(data: pd.DataFrame) -> pd.DataFrame:
    """Validate EEG records and calculate task-minus-baseline features."""

    # Check required columns
    required = set(KEYS + REGIONS)
    missing_columns = required.difference(data.columns)

    if missing_columns:
        raise ValueError(
            f"Missing columns: {sorted(missing_columns)}"
        )

    if data.empty:
        raise ValueError("Dataset is empty.")

    df = data.copy()

    # Check missing identifiers
    if df[KEYS].isna().any().any():
        raise ValueError(
            "Missing participant, activity or band identifiers."
        )

    df["Participante"] = df["Participante"].astype(str)

    # Check valid activity codes
    valid_activities = set(TASKS + [BASELINE])
    invalid_activities = set(df["Atividade"]) - valid_activities

    if invalid_activities:
        raise ValueError(
            f"Invalid activities: {sorted(invalid_activities)}"
        )

    # Check valid frequency bands
    invalid_bands = set(df["Wave"]) - set(BANDS)

    if invalid_bands:
        raise ValueError(
            f"Invalid frequency bands: {sorted(invalid_bands)}"
        )

    # Check duplicate records
    duplicates = df.duplicated(KEYS).sum()

    if duplicates:
        raise ValueError(
            f"Found {duplicates} duplicate records."
        )

    # Convert EEG measurements to numeric values
    df[REGIONS] = df[REGIONS].apply(
        pd.to_numeric,
        errors="coerce",
    )

    # Reject missing or infinite measurements
    values = df[REGIONS].to_numpy(dtype=float)

    if not np.isfinite(values).all():
        raise ValueError(
            "Missing or non-finite EEG measurements."
        )

    # Check complete participant sessions and bands
    participants = df["Participante"].unique()

    expected = pd.MultiIndex.from_product(
        [
            participants,
            [BASELINE, *TASKS],
            BANDS,
        ],
        names=KEYS,
    )

    actual = pd.MultiIndex.from_frame(df[KEYS])
    missing_records = expected.difference(actual)

    if len(missing_records):
        raise ValueError(
            f"Missing {len(missing_records)} expected EEG records. "
            f"Examples: {list(missing_records[:5])}"
        )

    # Extract eyes-open baseline measurements
    baseline = (
        df[df["Atividade"] == BASELINE]
        [["Participante", "Wave", *REGIONS]]
        .copy()
    )

    baseline = baseline.rename(
        columns={
            region: f"{region}_baseline"
            for region in REGIONS
        }
    )

    # Select experimental task records
    tasks = df[df["Atividade"].isin(TASKS)].copy()

    # Match baseline by participant and frequency band
    merged = tasks.merge(
        baseline,
        on=["Participante", "Wave"],
        how="left",
        validate="many_to_one",
    )

    # Calculate task-minus-baseline differences
    for region in REGIONS:
        baseline_column = f"{region}_baseline"

        if merged[baseline_column].isna().any():
            raise ValueError(
                f"Missing matching baseline for {region}."
            )

        merged[region] = (
            merged[region] - merged[baseline_column]
        )

    # Convert to one row per participant and activity
    wide = merged.pivot(
        index=["Participante", "Atividade"],
        columns="Wave",
        values=REGIONS,
    )

    # Keep consistent feature ordering
    expected_columns = pd.MultiIndex.from_product(
        [REGIONS, BANDS]
    )

    wide = wide.reindex(columns=expected_columns)

    if wide.isna().any().any():
        raise ValueError(
            "Missing frequency bands after feature extraction."
        )

    # Create readable feature names
    wide.columns = [
        f"{region}_{band}_delta_dB"
        for region, band in wide.columns
    ]

    features = (
        wide.reset_index()
        .sort_values(["Participante", "Atividade"])
        .reset_index(drop=True)
    )

    return features


def main():
    parser = argparse.ArgumentParser(
        description="Extract baseline matched EEG features."
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=ROOT / "data/REG/EEG_ALL_WAVES_REG.csv",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "features.csv",
    )

    args = parser.parse_args()

    data = pd.read_csv(
        args.input,
        dtype={"Participante": str},
    )

    features = extract_features(data)

    features.to_csv(
        args.output,
        index=False,
    )

    print("Dataset validation passed.")
    print(f"Participants: {features['Participante'].nunique()}")
    print(f"Samples: {len(features)}")
    print(f"Features: {len(features.columns) - 2}")
    print(f"Saved to: {args.output}")


if __name__ == "__main__":
    main()
