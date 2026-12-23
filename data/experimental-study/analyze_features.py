from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

folder = Path(__file__).resolve().parent
data = pd.read_csv(folder / "features.csv", dtype={"Participante": str})

output = folder / "feature_plots"
output.mkdir(exist_ok=True)

features = [c for c in data.columns if c.endswith("_delta_dB")]

for feature in features:
    fig, ax = plt.subplots(figsize=(7, 4))

    data.boxplot(
        column=feature,
        by="Atividade",
        ax=ax,
        grid=False,
    )

    fig.suptitle("")
    ax.set_title(feature.replace("_", " "))
    ax.set_xlabel("Activity")
    ax.set_ylabel("Change from baseline (dB)")

    fig.tight_layout()
    fig.savefig(output / f"{feature}.png", dpi=150)
    plt.close(fig)

summary = data.groupby("Atividade")[features].agg(["mean", "std"])
summary.to_csv(folder / "feature_summary.csv")

print(f"Saved {len(features)} plots to {output}")
print("Saved feature_summary.csv")