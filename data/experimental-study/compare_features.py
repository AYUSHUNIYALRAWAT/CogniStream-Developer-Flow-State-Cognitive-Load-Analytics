from pathlib import Path

import pandas as pd
from scipy.stats import friedmanchisquare
from sklearn.metrics import accuracy_score
from statsmodels.stats.multitest import multipletests

folder = Path(__file__).resolve().parent
data = pd.read_csv(folder / "features.csv")

features = [c for c in data.columns if c.endswith("_delta_dB")]
activities = ["BL01", "BL02", "BL03", "BL04"]
results = []

for feature in features:
    pivot = data.pivot(
        index="Participante",
        columns="Atividade",
        values=feature,
    ).reindex(columns=activities).dropna()

    n = len(pivot)
    if n < 2 or (pivot.nunique(axis=1) <= 1).all():
        continue

    statistic, p_value = friedmanchisquare(
        *(pivot[a] for a in activities)
    )

    results.append({
        "Feature": feature,
        "Participants": n,
        "Statistic": statistic,
        "P_value": p_value,
        "Kendalls_W": statistic / (n * 3),
    })

if not results:
    raise ValueError("No features have sufficient comparable observations.")

results = pd.DataFrame(results)

results["P_adjusted"] = multipletests(
    results["P_value"], method="holm"
)[1]

results["Significant"] = results["P_adjusted"] < 0.05

results = results.sort_values("P_adjusted")
results.to_csv(folder / "statistical_results.csv", index=False)

print(results.to_string(index=False))
