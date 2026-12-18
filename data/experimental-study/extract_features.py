"""Build participant-matched task-minus-IBOE EEG features."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

BANDS = ["Delta", "Theta", "Alpha", "Beta"]
REGIONS = ["Frontal", "TempDir", "TempEsq", "Ocipita"]
TASKS = ["BL01", "BL02", "BL03", "BL04"]
ROOT = Path(__file__).resolve().parent


def extract_features(data: pd.DataFrame) -> pd.DataFrame:
    required = {"Participante", "Atividade", "Wave", *REGIONS}
    if missing := required.difference(data.columns):
        raise ValueError(f"Missing columns: {sorted(missing)}")
    df = data.copy()
    if df[["Participante", "Atividade", "Wave"]].isna().any().any():
        raise ValueError("Missing participant, activity or band identifiers")
    df["Participante"] = df["Participante"].astype(str)
    df = df[df.Atividade.isin(["IBOE", *TASKS]) & df.Wave.isin(BANDS)]
    if df.empty:
        raise ValueError("No recognized study rows")
    if df.duplicated(["Participante", "Atividade", "Wave"]).any():
        raise ValueError("Duplicate participant/activity/band rows")
    df[REGIONS] = df[REGIONS].apply(pd.to_numeric, errors="raise")
    if not np.isfinite(df[REGIONS].to_numpy(dtype=float)).all():
        raise ValueError("Missing or non-finite EEG values")
    baseline = df[df.Atividade.eq("IBOE")].set_index(["Participante", "Wave"])[REGIONS]
    tasks = df[df.Atividade.isin(TASKS)].copy()
    if tasks.empty:
        raise ValueError("No task rows")
    for region in REGIONS:
        tasks[region] = tasks[region].to_numpy() - pd.MultiIndex.from_frame(
            tasks[["Participante", "Wave"]]
        ).map(baseline[region]).to_numpy()
    if tasks[REGIONS].isna().any().any():
        raise ValueError("Missing matching IBOE baseline for one or more task rows")
    wide = tasks.pivot(index=["Participante", "Atividade"], columns="Wave", values=REGIONS)
    expected = pd.MultiIndex.from_product([REGIONS, BANDS])
    wide = wide.reindex(columns=expected)
    if wide.isna().any().any():
        raise ValueError("Missing frequency bands for one or more task rows")
    wide.columns = [f"{region}_{band}_delta_dB" for region, band in wide.columns]
    return wide.reset_index().sort_values(["Participante", "Atividade"]).reset_index(drop=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data/REG/EEG_ALL_WAVES_REG.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "features.csv")
    args = parser.parse_args()
    data = pd.read_csv(args.input, dtype={"Participante": str})
    features = extract_features(data)
    features.to_csv(args.output, index=False)
    print(f"Saved {len(features)} rows and {len(features.columns) - 2} features to {args.output}")


if __name__ == "__main__":
    main()
