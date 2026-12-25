from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from scipy.stats import friedmanchisquare

st.set_page_config(page_title="CogniStream | EEG Explorer", page_icon="🧠", layout="wide")

st.markdown("""
<style>
.stApp { background: #101720; color: #edf0ed; }
[data-testid="stMainBlockContainer"] { padding-top: 2.2rem; max-width: 1500px; }
[data-testid="stSidebar"] { background: #151e29; border-right: 1px solid #39433d; }
[data-testid="stSidebar"] h2 { color: #b7dfbf; }
.cogni-hero {
    position: relative; overflow: hidden; padding: 26px 30px;
    border: 1px solid #35473b; border-left: 4px solid #348251;
    background: linear-gradient(115deg, #182820 0%, #141d20 55%, #271a22 100%);
    border-radius: 16px; margin-bottom: 22px;
}
.cogni-hero .eyebrow { color: #95cba4; font-size: 0.72rem; font-weight: 700;
    letter-spacing: 0.16em; text-transform: uppercase; }
.cogni-hero h1 { color: #f0f5f0; margin: 4px 0; padding: 0; font-size: 2.5rem;
    line-height: 1.2; letter-spacing: -0.045em; }
.cogni-hero p { color: #bac9bd; margin: 8px 0 0; font-size: 0.98rem; }
[data-testid="stMetric"] {
    background: linear-gradient(145deg, #252d27, #151e29);
    border: 1px solid #35473b; border-top: 3px solid #348251;
    border-radius: 13px; padding: 16px 18px;
    box-shadow: 0 5px 16px #00000022;
}
[data-testid="stMetricLabel"] { color: #b5c6b8; }
[data-testid="stMetricValue"] { color: #edf5ee; font-weight: 650; }
[data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(4) [data-testid="stMetric"] {
    border-top-color: #bd2443;
}
[data-testid="stTabs"] [role="tab"] { padding: 10px 16px; font-weight: 600; }
[data-testid="stTabs"] [role="tab"][aria-selected="true"] { color: #f1778d; }
[data-testid="stTabs"] [data-baseweb="tab-highlight"] { background: #bd2443; }
[data-testid="stExpander"], [data-testid="stDataFrame"] {
    border: 1px solid #35473b; border-radius: 10px;
}
.stDownloadButton button, .stButton button {
    border: 1px solid #348251; border-radius: 9px; background: #26382c;
}
.stDownloadButton button:hover, .stButton button:hover { border-color: #f1778d; color: #f1778d; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<style>
[data-testid="stSidebar"] { background: #0c1119; border-right: 1px solid #263343; }
[data-testid="stSidebar"] h3 { color: #8dbbff; }
.research-panel { background: #151e29; border: 1px solid #293645; border-radius: 16px;
    padding: 24px; min-height: 280px; }
.panel-label { color: #95b2cb; font-size: 0.76rem; font-weight: 700; letter-spacing: .15em; }
.gauge-content { display: flex; align-items: center; gap: 28px; flex-wrap: wrap; padding-top: 20px; }
.coverage-ring { width: 170px; height: 170px; border-radius: 50%; padding: 13px;
    background: conic-gradient(#29c4a0 var(--coverage), #293645 0); flex-shrink: 0; }
.ring-inner { width: 100%; height: 100%; border-radius: 50%; background: #151e29;
    display: flex; flex-direction: column; align-items: center; justify-content: center; }
.ring-inner strong { font-size: 2.6rem; line-height: 1.2; color: #f1f6fa; }
.ring-inner small { color: #40d4b4; font-weight: 700; font-size: .65rem; letter-spacing: .08em; }
.gauge-content h2 { color: #edf4fa; margin: 0; }
.gauge-content p { color: #a5b5c6; max-width: 340px; }
.study-badge { display: inline-block; border: 1px solid #276755; color: #45d6ae;
    background: #13342b; border-radius: 20px; padding: 5px 11px; font-size: .7rem; font-weight: 700; }
</style>
""", unsafe_allow_html=True)

def style_figure(fig):
    fig.update_layout(
        template="plotly_dark", paper_bgcolor="#101720", plot_bgcolor="#151e29",
        font=dict(color="#edf0ed"), colorway=["#48a569", "#df3658", "#85c994",
        "#f1778d", "#2e7548", "#a31f3a", "#a8b8ad", "#d49caa"],
    )
    fig.update_xaxes(gridcolor="#343b36", zerolinecolor="#57645a")
    fig.update_yaxes(gridcolor="#343b36", zerolinecolor="#57645a")



ACTIVITY_LABELS = {
    "BL01": "Test automation code comprehension",
    "BL02": "Syntax error identification",
    "BL03": "Logic error identification",
    "BL04": "Test case design",
}
BAND_ORDER = ["Delta", "Theta", "Alpha", "Beta"]
BAND_RANGES = {"Delta": "1–4 Hz", "Theta": "4–7 Hz", "Alpha": "8–13 Hz", "Beta": "13–30 Hz"}
REGION_LABELS = {
    "Frontal": "Frontal", "TempDir": "Right temporal",
    "TempEsq": "Left temporal", "Ocipita": "Occipital",
}
REGIONS = list(REGION_LABELS)
DEFAULT_PATH = Path(__file__).resolve().parent / "data/REG/EEG_ALL_WAVES_REG.csv"


@st.cache_data
def load_data(path: str, modified: float) -> pd.DataFrame:
    # Include modification time in the cache key when a CSV is replaced.
    return pd.read_csv(path, dtype={"Participante": str})


st.markdown("""
<div class="cogni-hero">
  <div class="eyebrow">EEG Study Explorer</div>
  <h1>CogniStream</h1>
  <p>Regional EEG measurements across tasks, frequency bands and participants.</p>
</div>
""", unsafe_allow_html=True)

st.sidebar.markdown("### ◈ CogniStream")
st.sidebar.caption("EEG RESEARCH WORKSPACE")
page = st.sidebar.radio("Navigation", ["Dashboard", "Participant profiles", "Statistics", "Research results", "Data"])
st.sidebar.divider()
st.sidebar.header("Study filters")
with st.sidebar.expander("Data source"):
    data_path = st.text_input("Processed EEG CSV", str(DEFAULT_PATH))
path = Path(data_path).expanduser()
if not path.is_file():
    st.error("The selected CSV could not be found. Update the data source in the sidebar.")
    st.stop()
try:
    df = load_data(str(path), path.stat().st_mtime)
except Exception as exc:
    st.error(f"Could not read the CSV: {exc}")
    st.stop()

required = {"Participante", "Atividade", "Wave", *REGIONS}
if missing := required.difference(df.columns):
    st.error("Missing columns: " + ", ".join(sorted(missing)))
    st.stop()
df = df.dropna(subset=["Participante", "Atividade", "Wave"]).copy()
df["Participante"] = df["Participante"].astype(str)
for column in REGIONS:
    df[column] = pd.to_numeric(df[column], errors="coerce").replace([np.inf, -np.inf], np.nan)

available_activities = [a for a in ACTIVITY_LABELS if a in df.Atividade.unique()]
available_bands = [b for b in BAND_ORDER if b in df.Wave.unique()]
region = st.sidebar.selectbox("Brain region", REGIONS)
activities = st.sidebar.multiselect(
    "Testing activities", available_activities, default=available_activities,
)
bands = st.sidebar.multiselect("Frequency bands", available_bands, default=available_bands)
participants = sorted(df.Participante.unique())
selected_participants = st.sidebar.multiselect("Participants", participants, default=participants)
relative = st.sidebar.checkbox(
    "Subtract eyes-open baseline",
    help="Subtract each participant's IBOE value for the same band and region. Requires matching baseline rows.",
)

filtered = df[
    df.Atividade.isin(activities) & df.Wave.isin(bands)
    & df.Participante.isin(selected_participants)
].copy()
filtered["value"] = filtered[region]
if relative:
    baseline = (
        df[df.Atividade.eq("IBOE")]
        .groupby(["Participante", "Wave"])[region].mean().rename("baseline")
    )
    filtered = filtered.join(baseline, on=["Participante", "Wave"])
    missing_baseline = filtered.baseline.isna().sum()
    if missing_baseline:
        st.warning(f"{missing_baseline} rows lack a matching baseline and are excluded.")
    filtered["value"] = filtered.value - filtered.baseline
filtered = filtered.dropna(subset=["value"])
if filtered.empty:
    st.warning("No rows match these filters. Select at least one activity, band and participant with valid data.")
    st.stop()

value_label = "Change from baseline" if relative else "Recorded EEG value"
band_order = [b for b in BAND_ORDER if b in bands]
activity_order = [a for a in ACTIVITY_LABELS if a in activities]
summary = (
    filtered.groupby(["Wave", "Atividade"], observed=True)["value"]
    .agg(mean="mean", sd="std", n="count").reset_index()
)

if page == "Dashboard":
    expected = (len(selected_participants) * len(activity_order) * len(band_order))
    observed = len(filtered[["Participante", "Atividade", "Wave"]].drop_duplicates())
    coverage = min(100, round(100 * observed / expected)) if expected else 0
    left, right = st.columns([2.1, 1])
    with left:
        st.markdown(f"""
        <div class="research-panel">
          <div class="panel-label">STUDY COVERAGE</div>
          <div class="gauge-content">
            <div class="coverage-ring" style="--coverage:{coverage}%">
              <div class="ring-inner"><strong>{coverage}%</strong><small>DATA COVERAGE</small></div>
            </div>
            <div><h2>EEG study overview</h2>
              <p>Selected observations across participants, activities and frequency bands.</p>
              <div class="study-badge">● &nbsp; EXPLORATORY STUDY</div>
            </div>
          </div>
        </div>
        """, unsafe_allow_html=True)
    with right:
        st.markdown('<div class="panel-label">STUDY BREAKDOWN</div>', unsafe_allow_html=True)
        for label, count, total in [
            ("Participants", filtered.Participante.nunique(), len(participants)),
            ("Activities", filtered.Atividade.nunique(), len(available_activities)),
            ("Frequency bands", filtered.Wave.nunique(), len(available_bands)),
        ]:
            st.caption(f"{label} · {count} / {total}")
            st.progress(count / total if total else 0)
        st.caption(f"Region · {REGION_LABELS[region]}")
    st.caption("Coverage is the share of selected participant × activity × band combinations with data.")
    st.subheader("Activity × frequency")
    st.caption(f"Mean {value_label.lower()} in the {REGION_LABELS[region].lower()} region. Hover over a cell for details.")
    heat = summary.pivot(index="Wave", columns="Atividade", values="mean").reindex(
        index=band_order, columns=activity_order
    )
    values = heat.to_numpy(dtype=float)
    limit = max(float(np.nanmax(np.abs(values))), 1e-9)
    fig = go.Figure(go.Heatmap(
        z=values, x=activity_order, y=band_order, colorscale=[[0, "#bd2443"], [0.5, "#252b27"], [1, "#348251"]],
        zmin=-limit, zmax=limit, zmid=0, colorbar={"title": "Value"},
        texttemplate="%{z:.2f}", hovertemplate="%{y} · %{x}<br>Mean: %{z:.3f}<extra></extra>",
        hoverongaps=False,
    ))
    fig.update_layout(height=340, margin=dict(l=20, r=20, t=15, b=45),
                      xaxis_title="Activity code", yaxis_title="Frequency band")
    style_figure(fig)
    st.plotly_chart(fig, width="stretch", theme=None)
    with st.expander("Activity and frequency guide"):
        for code in activity_order:
            st.write(f"**{code}** · {ACTIVITY_LABELS[code]}")
        st.caption("  ·  ".join(f"{b} {BAND_RANGES[b]}" for b in band_order))
    st.subheader("Group summary")
    display = summary.rename(columns={"Wave": "Band", "Atividade": "Activity",
                                      "mean": "Mean", "sd": "SD", "n": "Rows"})
    st.dataframe(display.round(3), hide_index=True, width="stretch")

if page == "Participant profiles":
    st.subheader("Participant variation")
    st.caption("Each line represents one participant across the selected activities.")
    profile_band = st.selectbox("Profile frequency band", band_order)
    profile = filtered[filtered.Wave.eq(profile_band)].groupby(
        ["Participante", "Atividade"], as_index=False
    ).value.mean()
    fig = go.Figure()
    for participant, group in profile.groupby("Participante"):
        series = group.set_index("Atividade").reindex(activity_order)
        fig.add_scatter(x=activity_order, y=series.value, mode="lines+markers",
                        name=f"Participant {participant}", connectgaps=False)
    fig.update_layout(height=420, xaxis_title="Activity", yaxis_title=value_label,
                      margin=dict(l=20, r=20, t=20, b=30))
    style_figure(fig)
    st.plotly_chart(fig, width="stretch", theme=None)

if page == "Statistics":
    st.subheader("Exploratory Friedman test")
    st.caption("Compares matched participants across activities within each band. P-values are unadjusted across bands.")
    if len(activity_order) < 3:
        st.info("Select at least three activities to calculate the Friedman test.")
    else:
        rows = []
        for band in band_order:
            pivot = filtered[filtered.Wave.eq(band)].pivot_table(
                index="Participante", columns="Atividade", values="value", aggfunc="mean"
            ).reindex(columns=activity_order).dropna()
            n, k = len(pivot), len(activity_order)
            stat = p = w = np.nan
            result = "Insufficient complete participants"
            if n >= 2:
                # Friedman is undefined when every participant has all tied values.
                if (pivot.nunique(axis=1) <= 1).all():
                    result = "All within-participant values tied"
                else:
                    stat, p = friedmanchisquare(*(pivot[a] for a in activity_order))
                    w = stat / (n * (k - 1))
                    result = "Nominal p < 0.05" if p < 0.05 else "No significant difference"
            rows.append({"Band": band, "Participants": n, "χ²": stat,
                         "p-value": p, "Kendall's W": w, "Result": result})
        st.dataframe(pd.DataFrame(rows).round(4), hide_index=True, width="stretch")
    st.caption("Small samples limit interpretation. A non-significant result does not establish equivalence.")

if page == "Research results":
    st.subheader("Research results")
    folder = Path(__file__).resolve().parent
    models_tab, permutation_tab, features_tab = st.tabs(["Models", "Permutation", "Features"])
    with models_tab:
        path = folder / "model_comparison.csv"
        if path.is_file():
            models = pd.read_csv(path)
            st.bar_chart(models.set_index("Model")[["Accuracy", "Macro F1"]])
            st.dataframe(models, hide_index=True)
        else:
            st.info("Run train_model.py to generate model_comparison.csv.")
    with permutation_tab:
        path = folder / "permutation_results.csv"
        if path.is_file():
            scores = pd.read_csv(path)
            fig = go.Figure(go.Histogram(x=scores["accuracy"], nbinsx=15, marker_color="#29c4a0"))
            fig.update_layout(xaxis_title="Shuffled accuracy", yaxis_title="Count")
            style_figure(fig)
            st.plotly_chart(fig, width="stretch", theme=None)
        else:
            st.info("Run permutation_test.py to generate permutation_results.csv.")
    with features_tab:
        path = folder / "statistical_results.csv"
        if path.is_file():
            stats = pd.read_csv(path).sort_values("P_adjusted")
            st.metric("Features below adjusted p = 0.05", int((stats.P_adjusted < 0.05).sum()))
            fig = go.Figure(go.Bar(x=stats.Kendalls_W, y=stats.Feature, orientation="h",
                                   marker_color="#348251"))
            fig.update_layout(height=480, xaxis_title="Kendall's W")
            style_figure(fig)
            st.plotly_chart(fig, width="stretch", theme=None)
            st.dataframe(stats, hide_index=True, width="stretch")
        else:
            st.info("Run compare_features.py to generate statistical_results.csv.")

if page == "Data":
    st.subheader("Filtered observations")
    st.dataframe(filtered, hide_index=True, width="stretch")
    st.download_button("Download filtered CSV", filtered.to_csv(index=False).encode("utf-8"),
                       file_name="cognistream_filtered.csv", mime="text/csv")

st.divider()
st.caption(
    "Source: processed regional EEG study data. Values are exploratory and their absolute units require "
    "verification. These measurements do not establish a validated flow or real-time cognitive-load score. "
    "Study reference: https://doi.org/10.5281/zenodo.21831259"
)
# Research Results
from pathlib import Path

research_dir = Path(__file__).resolve().parent

st.divider()
st.header("Research Results")

models_tab, permutation_tab, features_tab = st.tabs([
    "Model Comparison",
    "Permutation Test",
    "Feature Statistics",
])

with models_tab:
    path = research_dir / "model_comparison.csv"

    if path.exists():
        models = pd.read_csv(path)
        st.subheader("Activity Classification")

        st.bar_chart(
            models.set_index("Model")[["Accuracy", "Macro F1"]]
        )
        st.dataframe(models, hide_index=True)
    else:
        st.info("Run train_model.py to generate model_comparison.csv.")

with permutation_tab:
    path = research_dir / "permutation_results.csv"

    if path.exists():
        permutations = pd.read_csv(path)

        st.subheader("Shuffled Accuracy Distribution")
        fig = go.Figure(go.Histogram(
            x=permutations["accuracy"],
            marker_color="#348251",
            nbinsx=15,
        ))
        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#17191a",
            plot_bgcolor="#202422",
            xaxis_title="Accuracy",
            yaxis_title="Permutation count",
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Run permutation_test.py first.")

with features_tab:
    path = research_dir / "statistical_results.csv"

    if path.exists():
        stats = pd.read_csv(path).sort_values("P_adjusted")

        col1, col2, col3 = st.columns(3)
        col1.metric("Features", len(stats))
        col2.metric("Lowest adjusted p", f"{stats['P_adjusted'].min():.3f}")
        col3.metric(
            "Significant features",
            int((stats["P_adjusted"] < 0.05).sum()),
        )

        st.subheader("Effect Sizes")
        fig = go.Figure(go.Bar(
            x=stats["Feature"],
            y=stats["Kendalls_W"],
            marker_color="#348251",
        ))
        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#17191a",
            plot_bgcolor="#202422",
            yaxis_title="Kendall's W",
        )
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Statistical Results")
        st.dataframe(stats, hide_index=True)
        st.caption("No adjusted p-value below 0.05 was found in the reported study results.")
    else:
        st.info("Run compare_features.py first.")
        
if page == "Dataset Quality":
    st.header("Dataset Quality")
    st.caption("Quality checks for the loaded EEG dataset.")

    regions = ["Frontal", "TempDir", "TempEsq", "Ocipita"]

    missing = int(df[regions].isna().sum().sum())
    duplicates = int(
        df.duplicated(["Participante", "Atividade", "Wave"]).sum()
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Participants", df["Participante"].nunique())
    c2.metric("Observations", len(df))
    c3.metric("Missing EEG values", missing)
    c4.metric("Duplicate records", duplicates)

    st.subheader("Completeness by frequency band")

    quality = df.groupby("Wave")[regions].count().sum(axis=1)
    total = df.groupby("Wave").size() * len(regions)
    completeness = (quality / total * 100).rename("Completeness (%)")

    st.bar_chart(completeness)
    st.dataframe(completeness.round(2))

    st.subheader("Missing values by region")
    st.bar_chart(df[regions].isna().sum())
