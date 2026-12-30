import pandas as pd
import numpy as np

BANDS = ["Delta", "Theta", "Alpha", "Beta"]

REGIONS = [
    "Frontal",
    "TempDir",
    "TempEsq",
    "Ocipita",
]

TASKS = [
    "BL01",
    "BL02",
    "BL03",
    "BL04",
]

BASELINE = "IBOE"

KEYS = [
    "Participante",
    "Atividade",
    "Wave",
]


def validate_dataset(data: pd.DataFrame) -> dict:
    """Validate EEG records before feature extraction."""

    errors = []

    required = set(KEYS + REGIONS)
    missing_columns = required.difference(data.columns)

    if missing_columns:
        raise ValueError(
            f"Missing columns: {sorted(missing_columns)}"
        )

    if data.empty:
        raise ValueError("Dataset is empty.")

    df = data.copy()

    # Check identifiers
    missing_ids = int(df[KEYS].isna().sum().sum())

    if missing_ids:
        errors.append(
            f"Found {missing_ids} missing identifiers."
        )

    # Check duplicate records
    duplicates = int(df.duplicated(KEYS).sum())

    if duplicates:
        errors.append(
            f"Found {duplicates} duplicate records."
        )

    # Check frequency bands
    invalid_bands = set(df["Wave"].dropna()) - set(BANDS)

    if invalid_bands:
        errors.append(
            f"Invalid frequency bands: {sorted(invalid_bands)}"
        )

    # Check activity codes
    valid_tasks = set(TASKS + [BASELINE])

    invalid_tasks = (
        set(df["Atividade"].dropna()) - valid_tasks
    )

    if invalid_tasks:
        errors.append(
            f"Invalid activities: {sorted(invalid_tasks)}"
        )

    # Check numeric EEG measurements
    numeric = df[REGIONS].apply(
        pd.to_numeric,
        errors="coerce",
    )

    invalid_values = int(
        (~np.isfinite(numeric.to_numpy(dtype=float))).sum()
    )

    if invalid_values:
        errors.append(
            f"Found {invalid_values} invalid EEG values."
        )

    # Check complete participant sessions
    participants = df["Participante"].dropna().unique()

    expected = pd.MultiIndex.from_product(
        [
            participants,
            TASKS + [BASELINE],
            BANDS,
        ],
        names=KEYS,
    )

    actual = pd.MultiIndex.from_frame(df[KEYS])
    missing_records = expected.difference(actual)

    if len(missing_records):
        errors.append(
            f"Missing {len(missing_records)} session-band records. "
            f"Examples: {list(missing_records[:5])}"
        )

    # Check participant baselines
    baseline_count = int(
        df["Atividade"].eq(BASELINE).sum()
    )

    if baseline_count == 0:
        errors.append("No IBOE baseline records found.")

    # Stop extraction if validation failed
    if errors:
        raise ValueError(
            "Dataset validation failed:\n"
            + "\n".join(errors)
        )

    return {
        "status": "passed",
        "participants": len(participants),
        "records": len(df),
        "baseline_records": baseline_count,
        "duplicate_records": duplicates,
        "invalid_values": invalid_values,
        "missing_records": len(missing_records),
    }