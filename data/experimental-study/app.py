from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from scipy.stats import friedmanchisquare

st.set_page_config(page_title="CogniStream | EEG Study Explorer", page_icon="🧠", layout="wide")

ACTIVITY_LABELS = {
    "BL01": "Test Code Comprehension",
    "BL02": "Syntax Error Identification",
    "BL03": "Logic Error Identification",
    "BL04": "Test Case Design",
}
BAND_ORDER = ["Alpha", "Beta", "Theta", "Delta"]
BAND_RANGES = {"Alpha": "8–13 Hz", "Beta": "13–30 Hz", "Theta": "4–7 Hz", "Delta": "1–4 Hz"}
REGIONS = ["Frontal", "TempDir", "TempEsq", "Ocipita"]


@st.cache_data
def load_data(path: str) -> pd.DataFrame:
    data = pd.read_csv(path)
    data["Participante"] = data["Participante"].astype(str)
    return data


st.title("CogniStream")
st.caption("Explore EEG spectral power from a controlled software testing study.")
st.info(
    "Exploratory study data from 8 participants. These measurements describe EEG spectral power; "
    "they are not a validated measure of flow or a real-time cognitive-load score.",
    icon="ℹ️",
)

default_path = Path(__file__).resolve().parent / "data" / "REG" / "EEG_ALL_WAVES_REG.csv"
data_path = st.sidebar.text_input("Processed EEG CSV", str(default_path))
if not Path(data_path).is_file():
    st.error(f"Could not find the processed EEG CSV at: {data_path}")
    st.markdown(
        "Place `app.py` in the `experimental-study` folder and run it from there, "
        "or enter the full path to `data/REG/EEG_ALL_WAVES_REG.csv` in the sidebar."
    )
    st.stop()

try:
    df = load_data(data_path)
except Exception as exc:
    st.error(f"Could not read the EEG data: {exc}")
    st.stop()

required_columns = {"Participante", "Atividade", "Wave", *REGIONS}
missing_columns = required_columns.difference(df.columns)
if missing_columns:
    st.error("The CSV is missing required columns: " + ", ".join(sorted(missing_columns)))
    st.stop()

available_activities = [a for a in ACTIVITY_LABELS if a in df["Atividade"].unique()]
available_bands = [b for b in BAND_ORDER if b in df["Wave"].unique()]
st.sidebar.header("Filters")
region = st.sidebar.selectbox("Brain region", REGIONS)
activities = st.sidebar.multiselect(
    "Testing activities", available_activities, default=available_activities,
    format_func=lambda code: f"{code} · {ACTIVITY_LABELS[code]}",
)
bands = st.sidebar.multiselect("Frequency bands", available_bands, default=available_bands)
participants = sorted(df["Participante"].dropna().unique())
selected_participants = st.sidebar.multiselect("Participants", participants, default=participants)

filtered = df[
    df["Atividade"].isin(activities)
    & df["Wave"].isin(bands)
    & df["Participante"].isin(selected_participants)
].copy()
if filtered.empty:
    st.warning("No rows match these filters. Select at least one activity, band, and participant.")
    st.stop()

summary = (
    filtered.groupby(["Wave", "Atividade"], observed=True)[region]
    .agg(mean="mean", sd="std", n="count")
    .reset_index()
)
heatmap = summary.pivot(index="Wave", columns="Atividade", values="mean")
heatmap = heatmap.reindex(index=[b for b in BAND_ORDER if b in bands])
heatmap = heatmap.reindex(columns=[a for a in ACTIVITY_LABELS if a in activities])

metric_cols = st.columns(3)
metric_cols[0].metric("Participants", filtered["Participante"].nunique())
metric_cols[1].metric("Activities", filtered["Atividade"].nunique())
metric_cols[2].metric("Frequency bands", filtered["Wave"].nunique())

left, right = st.columns([1.6, 1])
with left:
    st.subheader(f"Mean spectral power · {region}")
    fig, ax = plt.subplots(figsize=(9, 4.6))
    fig.patch.set_facecolor("white")
    values = heatmap.to_numpy(dtype=float)
    image = ax.imshow(values, cmap="RdBu_r", vmin=-6, vmax=7, aspect="auto")
    ax.set_xticks(range(len(heatmap.columns)))
    ax.set_xticklabels(
        [f"{code}\n{ACTIVITY_LABELS[code]}" for code in heatmap.columns], fontsize=9
    )
    ax.set_yticks(range(len(heatmap.index)))
    ax.set_yticklabels(
        [f"{band} ({BAND_RANGES.get(band, '')})" for band in heatmap.index], fontsize=10
    )
    ax.tick_params(length=0, pad=8)
    ax.set_title("Average across selected participants", loc="left", fontsize=12, pad=12)
    for spine in ax.spines.values():
        spine.set_visible(False)
    for row in range(values.shape[0]):
        for col in range(values.shape[1]):
            val = values[row, col]
            if np.isfinite(val):
                color = "white" if val < -3.5 or val > 3.5 else "#222222"
                ax.text(col, row, f"{val:.2f}", ha="center", va="center", color=color, weight="bold")
    colorbar = fig.colorbar(image, ax=ax, fraction=0.04, pad=0.03)
    colorbar.set_label("Mean spectral power (dB)")
    fig.tight_layout()
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)

with right:
    st.subheader("Activity summary")
    display = summary.copy()
    display["Band"] = display["Wave"].map(lambda b: f"{b} ({BAND_RANGES.get(b, '')})")
    display["Activity"] = display["Atividade"].map(
        lambda code: f"{code} · {ACTIVITY_LABELS.get(code, code)}"
    )
    display = display.rename(columns={"mean": "Mean power (dB)", "sd": "SD (dB)", "n": "Rows"})
    st.dataframe(
        display[["Band", "Activity", "Mean power (dB)", "SD (dB)", "Rows"]].round(2),
        hide_index=True,
        use_container_width=True,
    )

st.subheader("Exploratory Friedman test")
st.caption(
    "Tests whether spectral power differs across the selected activities for each band, "
    "using participants with complete observations. P-values are unadjusted across bands."
)

if len(activities) < 3:
    st.info("Select at least three activities to calculate the Friedman test.")
else:
    test_rows = []
    for band in [b for b in BAND_ORDER if b in bands]:
        band_data = filtered[filtered["Wave"] == band]
        pivot = band_data.pivot_table(
            index="Participante", columns="Atividade", values=region, aggfunc="mean"
        ).reindex(columns=activities)
        pivot = pivot.dropna()
        n = len(pivot)
        k = len(activities)
        if n < 2:
            test_rows.append({
                "Band": f"{band} ({BAND_RANGES.get(band, '')})",
                "Participants": n,
                "χ²": np.nan,
                "p-value": np.nan,
                "Kendall's W": np.nan,
                "Result": "Insufficient complete participants",
            })
            continue
        statistic, p_value = friedmanchisquare(*(pivot[activity] for activity in activities))
        kendall_w = statistic / (n * (k - 1))
        result = "No significant difference" if p_value >= 0.05 else "Nominal p < 0.05"
        test_rows.append({
            "Band": f"{band} ({BAND_RANGES.get(band, '')})",
            "Participants": n,
            "χ²": statistic,
            "p-value": p_value,
            "Kendall's W": kendall_w,
            "Result": result,
        })
    if test_rows:
        test_table = pd.DataFrame(test_rows)
        st.dataframe(
            test_table.style.format(
                {"χ²": "{:.3f}", "p-value": "{:.4f}", "Kendall's W": "{:.3f}"},
                na_rep="—",
            ),
            hide_index=True,
            use_container_width=True,
        )
    st.caption(
        "A non-significant result does not show that activities are equivalent. "
        "With this study's small sample, interpret p-values and effect sizes cautiously."
    )

st.caption(
    "Source: processed regional EEG band-power data in the study package. Group means are "
    "descriptive; the original analysis found no statistically significant activity differences "
    "in the four bands (N = 8)."
)
