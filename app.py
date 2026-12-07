"""Interactive dashboard for the hardcoded TOI news dataset."""

from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from toi_analysis import bart_dependencies_available, build_analysis, load_news

CLUSTER_COLORS = (
    "#4F46E5",  # indigo
    "#B45309",  # amber
    "#0F766E",  # teal
    "#6366F1",
    "#D97706",
    "#14B8A6",
    "#312E81",
    "#92400E",
    "#115E59",
    "#818CF8",
    "#F59E0B",
    "#2DD4BF",
)


ROOT = Path(__file__).parent
DATA_CANDIDATES = [
    Path("/Users/chiru/Downloads/TOI News Project/news.xlsx"),
    ROOT / "data" / "news.xlsx",
    ROOT / "data" / "news.csv",
    ROOT / "data" / "sample_news.csv",
]
DATA_PATH = next((path for path in DATA_CANDIDATES if path.exists()), None)

st.set_page_config(page_title="TOI News Trends", page_icon="News", layout="wide")


@st.cache_data(show_spinner="Loading the TOI news dataset...")
def load_hardcoded_dataset(path: str) -> pd.DataFrame:
    return load_news(Path(path))


@st.cache_data(show_spinner="Running the selected analysis...")
def analyse_cached(path: str, start_iso: str, end_iso: str, method: str):
    frame = load_hardcoded_dataset(path)
    selected = frame[frame["date"].between(pd.Timestamp(start_iso), pd.Timestamp(end_iso))].copy()
    return build_analysis(selected, city_only=True, method=method)


def render_city_bar(frame, value_field, value_title, title, description, color):
    chart = (
        alt.Chart(frame)
        .mark_bar(cornerRadiusEnd=4)
        .encode(
            x=alt.X(f"{value_field}:Q", title=value_title),
            y=alt.Y("city:N", sort="-x", title=None),
            tooltip=[
                alt.Tooltip("city:N", title="City"),
                alt.Tooltip(f"{value_field}:Q", title=value_title, format=",.2f"),
            ],
            color=alt.value(color),
        )
        .properties(height=max(320, min(560, 34 * len(frame))), title=title)
    )
    st.altair_chart(chart, use_container_width=True)
    st.caption(description)


def render_trend_chart(frame, value_field, value_title, title, chart_style, color="#0F766E"):
    frame = frame.copy()
    labels = {"year": "Publication year", value_field: value_title}
    common = {
        "x": "year",
        "y": value_field,
        "labels": labels,
        "height": 480,
    }
    if chart_style == "Bar":
        figure = px.bar(frame, **common, color_discrete_sequence=[color], title=title)
    else:
        figure = px.line(frame, **common, markers=True, color_discrete_sequence=[color], title=title)
    figure.update_layout(
        xaxis_title="Publication year",
        yaxis_title=value_title,
        hovermode="x unified",
        margin=dict(l=20, r=20, t=70, b=20),
    )
    st.plotly_chart(figure, use_container_width=True)






def _moon_sizes(articles: pd.Series, minimum: float = 7.0, maximum: float = 16.0) -> np.ndarray:
    values = articles.astype(float).to_numpy()
    low, high = float(values.min()), float(values.max())
    if high <= low:
        return np.full(len(values), (minimum + maximum) / 2.0)
    return minimum + (values - low) / (high - low) * (maximum - minimum)


def _orbit_basis(normal: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Build two orthonormal vectors spanning the orbital plane."""
    normal = normal / (np.linalg.norm(normal) + 1e-9)
    helper = np.array([0.0, 1.0, 0.0]) if abs(normal[1]) < 0.85 else np.array([1.0, 0.0, 0.0])
    u = np.cross(normal, helper)
    u = u / (np.linalg.norm(u) + 1e-9)
    v = np.cross(normal, u)
    v = v / (np.linalg.norm(v) + 1e-9)
    return u, v


def _ring_coords(center: np.ndarray, radius: float, u: np.ndarray, v: np.ndarray, points: int = 64):
    angles = np.linspace(0, 2 * np.pi, points)
    xs = center[0] + radius * (np.cos(angles) * u[0] + np.sin(angles) * v[0])
    ys = center[1] + radius * (np.cos(angles) * u[1] + np.sin(angles) * v[1])
    zs = center[2] + radius * (np.cos(angles) * u[2] + np.sin(angles) * v[2])
    return xs.tolist() + [None], ys.tolist() + [None], zs.tolist() + [None]


def _solar_layout(frame: pd.DataFrame, cities: list[str], phase: float = 0.0) -> pd.DataFrame:
    """Place cluster suns at centroids and city moons on orbital rings."""
    ordered = frame.set_index("city").reindex(cities).copy()
    sun_pos = {}
    ring_radius = {}
    cohesion = {}
    members = {}
    for cluster_id, group in ordered.groupby("cluster"):
        center = np.array(
            [
                float(group["centroid_1"].iloc[0]),
                float(group["centroid_2"].iloc[0]),
                float(group["centroid_3"].iloc[0]),
            ]
        )
        dists = np.sqrt(
            (group["component_1"] - center[0]) ** 2
            + (group["component_2"] - center[1]) ** 2
            + (group["component_3"] - center[2]) ** 2
        )
        mean_dist = float(dists.mean()) if len(dists) else 0.05
        sun_pos[int(cluster_id)] = center
        # Tighter vocabulary groups get smaller orbits.
        ring_radius[int(cluster_id)] = max(0.08, mean_dist * 1.35 + 0.05)
        cohesion[int(cluster_id)] = mean_dist
        members[int(cluster_id)] = ", ".join(sorted(group.index.tolist()))

    rows = []
    for cluster_id, center in sun_pos.items():
        # Face the orbital plane somewhat toward the origin for readable 3D rings.
        normal = center if np.linalg.norm(center) > 1e-6 else np.array([0.0, 0.0, 1.0])
        u, v = _orbit_basis(normal)
        group_cities = [c for c in cities if int(ordered.loc[c, "cluster"]) == cluster_id]
        n = max(1, len(group_cities))
        radius = ring_radius[cluster_id]
        for index, city in enumerate(group_cities):
            angle = (2 * np.pi * index / n) + phase
            pos = center + radius * (np.cos(angle) * u + np.sin(angle) * v)
            dist = float(
                np.sqrt(
                    (ordered.loc[city, "component_1"] - center[0]) ** 2
                    + (ordered.loc[city, "component_2"] - center[1]) ** 2
                    + (ordered.loc[city, "component_3"] - center[2]) ** 2
                )
            )
            # 0-100 fit score: closer to the real centroid => stronger cluster membership.
            fit = 100.0 / (1.0 + 8.0 * dist)
            rows.append(
                {
                    "city": city,
                    "cluster": cluster_id,
                    "articles": float(ordered.loc[city, "articles"]),
                    "x": float(pos[0]),
                    "y": float(pos[1]),
                    "z": float(pos[2]),
                    "sun_x": float(center[0]),
                    "sun_y": float(center[1]),
                    "sun_z": float(center[2]),
                    "ring_radius": float(radius),
                    "cohesion": float(cohesion[cluster_id]),
                    "fit_score": float(fit),
                    "members": members[cluster_id],
                    "basis_u0": float(u[0]),
                    "basis_u1": float(u[1]),
                    "basis_u2": float(u[2]),
                    "basis_v0": float(v[0]),
                    "basis_v1": float(v[1]),
                    "basis_v2": float(v[2]),
                }
            )
    return pd.DataFrame(rows).set_index("city").reindex(cities).reset_index()


def _solar_traces(
    layout: pd.DataFrame,
    cities: list[str],
    max_cluster: int,
    silhouette: float | None,
    k_value: int,
):
    ordered = layout.set_index("city").reindex(cities)
    colors = [CLUSTER_COLORS[int(c) % len(CLUSTER_COLORS)] for c in ordered["cluster"]]

    moons = go.Scatter3d(
        x=ordered["x"],
        y=ordered["y"],
        z=ordered["z"],
        mode="markers+text",
        text=[city if len(city) <= 10 else city[:8] + "…" for city in ordered.index],
        textposition="top center",
        textfont=dict(size=10, color="#E2E8F0"),
        ids=list(ordered.index),
        name="City moons",
        showlegend=False,
        customdata=np.stack(
            [
                ordered.index.to_numpy(),
                ordered["articles"].to_numpy(),
                ordered["cluster"].astype(int).to_numpy(),
                ordered["fit_score"].to_numpy(),
                ordered["cohesion"].to_numpy(),
            ],
            axis=-1,
        ),
        hovertemplate=(
            "<b>%{customdata[0]}</b> · moon<br>"
            "Orbiting sun / cluster %{customdata[2]}<br>"
            "Membership fit score: %{customdata[3]:.1f} / 100<br>"
            "Headlines: %{customdata[1]:,.0f}<br>"
            "Cluster cohesion (avg dist): %{customdata[4]:.3f}"
            "<extra></extra>"
        ),
        marker=dict(
            size=_moon_sizes(ordered["articles"]),
            color=colors,
            opacity=0.95,
            line=dict(width=1, color="rgba(226,232,240,0.7)"),
            sizemode="diameter",
        ),
    )

    # One ring + one sun slot per possible cluster id keeps animation morphing stable.
    ring_x, ring_y, ring_z = [], [], []
    sun_x, sun_y, sun_z = [], [], []
    sun_color = []
    sun_text = []
    sun_custom = []
    present = set(ordered["cluster"].astype(int))
    for cluster_id in range(max_cluster + 1):
        subset = ordered[ordered["cluster"].astype(int) == cluster_id]
        color = CLUSTER_COLORS[cluster_id % len(CLUSTER_COLORS)]
        if subset.empty:
            sun_x.append(None)
            sun_y.append(None)
            sun_z.append(None)
            sun_color.append(color)
            sun_text.append("")
            sun_custom.append([cluster_id, 0, 0.0, silhouette if silhouette is not None else -1, ""])
            continue
        center = np.array(
            [float(subset["sun_x"].iloc[0]), float(subset["sun_y"].iloc[0]), float(subset["sun_z"].iloc[0])]
        )
        u = np.array(
            [float(subset["basis_u0"].iloc[0]), float(subset["basis_u1"].iloc[0]), float(subset["basis_u2"].iloc[0])]
        )
        v = np.array(
            [float(subset["basis_v0"].iloc[0]), float(subset["basis_v1"].iloc[0]), float(subset["basis_v2"].iloc[0])]
        )
        radius = float(subset["ring_radius"].iloc[0])
        rx, ry, rz = _ring_coords(center, radius, u, v)
        ring_x.extend(rx)
        ring_y.extend(ry)
        ring_z.extend(rz)
        sun_x.append(center[0])
        sun_y.append(center[1])
        sun_z.append(center[2])
        sun_color.append(color)
        sun_text.append(f"Sun {cluster_id}")
        sil = float(silhouette) if silhouette is not None else -1.0
        sun_custom.append(
            [
                cluster_id,
                int(len(subset)),
                float(subset["cohesion"].iloc[0]),
                sil,
                str(subset["members"].iloc[0]),
            ]
        )

    rings = go.Scatter3d(
        x=ring_x,
        y=ring_y,
        z=ring_z,
        mode="lines",
        name="Orbit rings",
        showlegend=True,
        line=dict(color="rgba(148,163,184,0.55)", width=3),
        hoverinfo="skip",
    )
    suns = go.Scatter3d(
        x=sun_x,
        y=sun_y,
        z=sun_z,
        mode="markers+text",
        text=sun_text,
        textposition="bottom center",
        textfont=dict(size=12, color="#F8FAFC"),
        name="Cluster suns",
        customdata=sun_custom,
        hovertemplate=(
            "<b>Cluster sun %{customdata[0]}</b><br>"
            "k = " + str(k_value) + "<br>"
            "Cities in orbit: %{customdata[1]}<br>"
            "Cohesion score (avg dist to sun): %{customdata[2]:.3f}<br>"
            "Silhouette at this k: %{customdata[3]:.3f}<br>"
            "Members: %{customdata[4]}"
            "<extra>Lower cohesion = tighter vocabulary group. Higher silhouette = clearer separation.</extra>"
        ),
        marker=dict(
            size=18,
            color=sun_color,
            opacity=1.0,
            symbol="circle",
            line=dict(width=2, color="#F8FAFC"),
        ),
    )

    legend_traces = []
    for cluster_id in range(max_cluster + 1):
        legend_traces.append(
            go.Scatter3d(
                x=[None],
                y=[None],
                z=[None],
                mode="markers",
                name=f"Cluster {cluster_id}",
                legendgroup=f"cluster-{cluster_id}",
                showlegend=cluster_id in present,
                marker=dict(size=9, color=CLUSTER_COLORS[cluster_id % len(CLUSTER_COLORS)]),
                hoverinfo="skip",
            )
        )
    return [moons, rings, suns, *legend_traces]


def build_cluster_animation_figure(
    animation: pd.DataFrame,
    evaluation: pd.DataFrame | None = None,
    orbit_phases: int = 12,
) -> go.Figure:
    """Dark-space solar system: cluster suns, city moons on rings; play shifts orbits as k changes."""
    frame = animation.copy()
    frame["k"] = frame["k"].astype(int)
    frame["cluster"] = frame["cluster"].astype(int)
    cities = sorted(frame["city"].unique())
    k_values = sorted(frame["k"].unique())
    max_cluster = int(frame["cluster"].max())
    sil_map = {}
    if evaluation is not None and not evaluation.empty:
        sil_map = {
            int(row.k): (None if pd.isna(row.silhouette) else float(row.silhouette))
            for row in evaluation.itertuples(index=False)
        }

    frame_names = []
    traces_by_name = {}
    for k in k_values:
        subset = frame[frame["k"] == k]
        silhouette = sil_map.get(int(k))
        for phase_index in range(orbit_phases):
            phase = 2 * np.pi * phase_index / orbit_phases
            name = f"{k}_{phase_index}"
            layout = _solar_layout(subset, cities, phase=phase)
            traces_by_name[name] = _solar_traces(layout, cities, max_cluster, silhouette, int(k))
            frame_names.append(name)

    first = frame_names[0]
    figure = go.Figure(data=traces_by_name[first])
    figure.frames = [go.Frame(name=name, data=traces_by_name[name]) for name in frame_names]

    # Bounds from all moon/sun positions across first phases of each k.
    sample = pd.concat(
        [_solar_layout(frame[frame["k"] == k], cities, phase=0.0) for k in k_values],
        ignore_index=True,
    )
    span_vals = pd.concat(
        [sample["x"], sample["y"], sample["z"], sample["sun_x"], sample["sun_y"], sample["sun_z"]]
    )
    low, high = float(span_vals.min()), float(span_vals.max())
    pad = (high - low) * 0.22 if high > low else 1.0
    axis_range = [low - pad, high + pad]
    axis_common = dict(
        showbackground=True,
        backgroundcolor="rgba(8,12,22,0.96)",
        gridcolor="rgba(71,85,105,0.35)",
        zerolinecolor="rgba(100,116,139,0.25)",
        showspikes=False,
        color="#94A3B8",
        tickfont=dict(color="#64748B"),
    )

    slider_steps = []
    for k in k_values:
        slider_steps.append(
            {
                "method": "animate",
                "label": str(k),
                "args": [
                    [f"{k}_0"],
                    {
                        "mode": "immediate",
                        "frame": {"duration": 650, "redraw": True},
                        "transition": {"duration": 650, "easing": "cubic-in-out"},
                    },
                ],
            }
        )

    figure.update_layout(
        title=dict(
            text="Cluster solar system — moons shift to a new sun’s orbit when k changes",
            x=0.01,
            xanchor="left",
            font=dict(size=18, color="#E2E8F0"),
        ),
        height=880,
        margin=dict(l=0, r=10, t=70, b=10),
        paper_bgcolor="#070B14",
        plot_bgcolor="#070B14",
        font=dict(color="#E2E8F0"),
        legend=dict(
            title=dict(text="Clusters", font=dict(color="#E2E8F0")),
            yanchor="top",
            y=0.98,
            xanchor="left",
            x=1.02,
            bgcolor="rgba(15,23,42,0.92)",
            bordercolor="rgba(51,65,85,1)",
            borderwidth=1,
            font=dict(color="#CBD5E1"),
        ),
        scene=dict(
            aspectmode="cube",
            bgcolor="#050814",
            xaxis=dict(title=dict(text="Similarity axis 1", font=dict(color="#94A3B8")), range=axis_range, **axis_common),
            yaxis=dict(title=dict(text="Similarity axis 2", font=dict(color="#94A3B8")), range=axis_range, **axis_common),
            zaxis=dict(title=dict(text="Similarity axis 3", font=dict(color="#94A3B8")), range=axis_range, **axis_common),
            camera=dict(eye=dict(x=1.75, y=1.45, z=1.15)),
            uirevision="toi-solar-clusters",
        ),
        uirevision="toi-solar-clusters",
        updatemenus=[
            {
                "type": "buttons",
                "showactive": False,
                "direction": "left",
                "x": 0.0,
                "y": 0.0,
                "xanchor": "left",
                "yanchor": "top",
                "pad": {"t": 55},
                "bgcolor": "#1E293B",
                "bordercolor": "#334155",
                "font": {"color": "#E2E8F0"},
                "buttons": [
                    {
                        "label": "▶ Orbit / play k",
                        "method": "animate",
                        "args": [
                            None,
                            {
                                "frame": {"duration": 180, "redraw": True},
                                "transition": {"duration": 160, "easing": "linear"},
                                "fromcurrent": True,
                                "mode": "immediate",
                            },
                        ],
                    },
                    {
                        "label": "❚❚ Pause",
                        "method": "animate",
                        "args": [
                            [None],
                            {
                                "frame": {"duration": 0, "redraw": False},
                                "transition": {"duration": 0},
                                "mode": "immediate",
                            },
                        ],
                    },
                ],
            }
        ],
        sliders=[
            {
                "active": 0,
                "x": 0.2,
                "len": 0.68,
                "y": 0.0,
                "pad": {"t": 55},
                "bgcolor": "#1E293B",
                "bordercolor": "#334155",
                "tickcolor": "#94A3B8",
                "font": {"color": "#CBD5E1"},
                "currentvalue": {
                    "prefix": "Suns / clusters k = ",
                    "visible": True,
                    "xanchor": "center",
                    "font": {"size": 15, "color": "#F8FAFC"},
                },
                "transition": {"duration": 650, "easing": "cubic-in-out"},
                "steps": slider_steps,
            }
        ],
    )
    return figure



if DATA_PATH is None:
    st.error(
        "The hardcoded dataset was not found. Expected it at "
        "/Users/chiru/Downloads/TOI News Project/news.xlsx."
    )
    st.stop()

news = load_hardcoded_dataset(str(DATA_PATH))
st.sidebar.success(f"Loaded: {DATA_PATH.name}")
st.sidebar.caption("The dataset is hardcoded; there is no upload control.")

st.title("TOI News Trends")
st.write("Explore what Times of India headlines covered across cities, crime indicators, and publication dates.")
st.caption("This dashboard measures media coverage. It does not measure actual crime incidence or crime rates.")

st.sidebar.header("Controls")
classifier_choice = st.sidebar.radio(
    "Crime identification method",
    ["Keyword matching", "BART zero-shot model"] if bart_dependencies_available() else ["Keyword matching"],
    help="Keyword matching is fast and transparent. BART is experimental and should be manually validated.",
)
if not bart_dependencies_available():
    st.sidebar.info(
        "BART zero-shot is currently unavailable because its packages are not installed. "
        "Run `pip install -r requirements.txt`, then restart the app to enable it."
    )
method = "bart" if classifier_choice == "BART zero-shot model" else "keyword"

dataset_min = news["date"].min().date()
dataset_max = news["date"].max().date()
selected_dates = st.sidebar.date_input(
    "Publication date range",
    value=(dataset_min, dataset_max),
    min_value=dataset_min,
    max_value=dataset_max,
    help="Every chart and table uses only headlines inside this date range.",
)
if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:
    start_date, end_date = selected_dates
else:
    start_date = end_date = selected_dates

filtered = news[news["date"].between(pd.Timestamp(start_date), pd.Timestamp(end_date))].copy()
valid_city_count = int(filtered.loc[filtered["is_valid_city"], "city"].nunique())
if valid_city_count == 0:
    st.warning("No valid city headlines are available in the selected date range.")
    st.stop()

st.sidebar.caption(
    "Cluster count is selected automatically from the elbow method. "
    "The Explore clusters tab compares every candidate count."
)

try:
    result = analyse_cached(
        str(DATA_PATH),
        pd.Timestamp(start_date).isoformat(),
        pd.Timestamp(end_date).isoformat(),
        method,
    )
except RuntimeError as exc:
    st.error(str(exc))
    st.stop()

full_start = pd.Timestamp(start_date).strftime("%d %b %Y")
full_end = pd.Timestamp(end_date).strftime("%d %b %Y")
crime_share = float(result.data["is_criminal"].mean() * 100)
top_city = result.city_counts.iloc[0]
highest_share_city = result.city_counts.sort_values(
    ["crime_coverage_share", "articles"], ascending=[False, False]
).iloc[0]
peak_year = result.yearly_counts["Crime coverage share"].idxmax()
peak_year_share = result.yearly_counts.loc[peak_year, "Crime coverage share"]

st.info(f"Selected publication window: {full_start} to {full_end}")
metric_1, metric_2, metric_3 = st.columns(3)
metric_1.metric("Headlines analysed", f"{len(result.data):,}")
metric_2.metric("Valid cities", f"{result.data['city'].nunique():,}")
metric_3.metric("Crime-related coverage", f"{crime_share:.1f}%")

tab_start, tab_city, tab_time, tab_cluster, tab_records = st.tabs(
    ["1. Start here", "2. Compare cities", "3. Choose a trend", "4. Explore clusters", "5. Inspect records"]
)

with tab_start:
    st.header("What this project does")
    st.write(
        "The project cleans archived headlines, keeps valid city categories, identifies crime-related language, "
        "compares coverage over time, and groups cities by similar headline vocabulary."
    )
    st.warning(
        "A high crime-coverage value means more crime-related headlines in the selected TOI data. "
        "It does not mean that the city had more actual crime."
    )
    with st.expander("How to use the controls", expanded=True):
        st.markdown(
            """
            - **Keyword matching:** checks headlines for transparent crime-related words. Use this for the full dataset.
            - **BART zero-shot model:** compares each headline with “criminal” and “other”. It is slower and needs validation.
            - **Publication date range:** filters every result using the complete selected dates.
            - **Explore clusters:** compares every candidate group count with elbow and silhouette diagnostics, then uses the elbow candidate for the membership table.
            """
        )
    st.subheader("Quick findings for this date range")
    first, second = st.columns(2)
    with first:
        st.success(f"Most covered city: **{top_city['city']}** with {int(top_city['articles']):,} headlines.")
        st.write(
            f"Highest crime-coverage share: **{highest_share_city['city']}** at "
            f"{highest_share_city['crime_coverage_share']:.1f}% "
            f"({int(highest_share_city['crime_headlines']):,} of {int(highest_share_city['articles']):,})."
        )
    with second:
        st.info(f"Peak year in the selected range: **{int(peak_year)}** at {float(peak_year_share):.1f}%.")
        st.write("Use the other tabs to see the chart, labels, and headline records behind these summaries.")

with tab_city:
    st.header("Compare cities")
    st.write(
        "The first chart measures how many city headlines appear in the archive. "
        "The second measures the percentage of each city's headlines matching the selected crime-identification method."
    )
    city_volume = result.city_counts.head(12).sort_values("articles")
    render_city_bar(
        city_volume,
        "articles",
        "Number of headlines",
        "Which cities have the most headline records?",
        "This is publishing volume, not population size and not actual crime volume.",
        "#4F46E5",
    )
    city_share = result.city_counts.sort_values("crime_coverage_share", ascending=False).head(12).sort_values(
        "crime_coverage_share"
    )
    render_city_bar(
        city_share,
        "crime_coverage_share",
        "Crime-related headline share (%)",
        "Which cities have the highest share of crime-related coverage?",
        "Coverage share = crime-related headlines divided by all valid city headlines for that city.",
        "#B45309",
    )
    st.subheader("Exact city values")
    st.dataframe(
        result.city_counts.rename(
            columns={
                "city": "City",
                "articles": "All headlines",
                "crime_headlines": "Crime-related headlines",
                "crime_coverage_share": "Coverage share (%)",
            }
        ),
        use_container_width=True,
        hide_index=True,
    )

with tab_time:
    st.header("Choose a trend to view")
    st.write("Select the measure and chart style. The selected date range and classifier remain active.")
    yearly = result.yearly_counts.reset_index()
    yearly["Crime-related headlines"] = result.data.groupby("year")["is_criminal"].sum().reindex(
        yearly["year"]
    ).fillna(0).to_numpy()
    label_columns = [
        column for column in result.yearly_counts.columns if column not in {"Other", "Total coverage", "Crime coverage share"}
    ]
    trend_options = [
        "Total headlines by year",
        "Crime-related headlines by year",
        "Crime coverage share by year",
        "Crime labels by year",
    ]
    trend_choice = st.selectbox("Trend measure", trend_options)
    chart_style = st.radio("Chart style", ["Line", "Bar"], horizontal=True)

    if trend_choice == "Total headlines by year":
        render_trend_chart(
            yearly,
            "Total coverage",
            "Number of city headlines",
            "Total city headlines by publication year",
            chart_style,
            "#4F46E5",
        )
        st.caption("Raw volume can change because of archive completeness or publishing activity.")
    elif trend_choice == "Crime-related headlines by year":
        render_trend_chart(
            yearly,
            "Crime-related headlines",
            "Number of crime-related headlines",
            "Crime-related headline count by publication year",
            chart_style,
            "#B45309",
        )
        st.caption("These are classifier matches, not verified crime cases.")
    elif trend_choice == "Crime coverage share by year":
        render_trend_chart(
            yearly,
            "Crime coverage share",
            "Crime-related share (%)",
            "Crime-related share of city headlines by year",
            chart_style,
            "#0F766E",
        )
        st.caption("Share is more comparable than raw count, but it is still a media-coverage measure.")
    else:
        if not label_columns:
            st.info("The selected method did not produce detailed crime labels.")
        else:
            chosen_labels = st.multiselect(
                "Labels to include",
                label_columns,
                default=label_columns[: min(4, len(label_columns))],
            )
            if chosen_labels:
                label_data = yearly[["year", *chosen_labels]].melt(
                    id_vars="year", var_name="label", value_name="headlines"
                )
                chart_kwargs = {
                    "x": "year",
                    "y": "headlines",
                    "color": "label",
                    "labels": {"year": "Publication year", "headlines": "Number of headlines", "label": "Indicator label"},
                    "height": 520,
                    "title": "Selected crime-indicator labels by year",
                }
                if chart_style == "Bar":
                    figure = px.bar(label_data, barmode="group", **chart_kwargs)
                else:
                    figure = px.line(label_data, markers=True, **chart_kwargs)
                figure.update_layout(
                    xaxis_title="Publication year",
                    yaxis_title="Number of headlines",
                    hovermode="x unified",
                    margin=dict(l=20, r=20, t=70, b=20),
                )
                st.plotly_chart(figure, use_container_width=True)
                st.caption("Labels are classifier outputs. Review sample headlines before treating them as findings.")

with tab_cluster:
    st.header("Explore clusters and find a good group count")
    st.write(
        "The cluster analysis turns each city's headlines into a TF-IDF vocabulary profile. "
        "Cities with more similar vocabulary are grouped together."
    )
    diagnostics = result.diagnostics
    if diagnostics.evaluation.empty:
        st.info("At least three valid cities are needed for elbow and 3D analysis.")
    else:
        elbow_col, silhouette_col = st.columns(2)
        with elbow_col:
            st.subheader("1. Elbow method")
            elbow_figure = px.line(
                diagnostics.evaluation,
                x="k",
                y="inertia",
                markers=True,
                labels={"k": "Number of clusters (k)", "inertia": "Within-cluster error"},
                title="Elbow curve",
            )
            if diagnostics.elbow_k is not None:
                elbow_figure.add_vline(
                    x=diagnostics.elbow_k,
                    line_dash="dash",
                    line_color="#B45309",
                    annotation_text=f"Elbow candidate: k={diagnostics.elbow_k}",
                )
            elbow_figure.update_layout(height=430, margin=dict(l=20, r=20, t=70, b=20))
            st.plotly_chart(elbow_figure, use_container_width=True)
            st.caption("Choose the bend where adding more clusters stops reducing error substantially.")
        with silhouette_col:
            st.subheader("2. Silhouette comparison")
            silhouette_figure = px.line(
                diagnostics.evaluation,
                x="k",
                y="silhouette",
                markers=True,
                labels={"k": "Number of clusters (k)", "silhouette": "Silhouette score"},
                title="Separation score by k",
            )
            if diagnostics.silhouette_k is not None:
                silhouette_figure.add_vline(
                    x=diagnostics.silhouette_k,
                    line_dash="dash",
                    line_color="#0F766E",
                    annotation_text=f"Best score: k={diagnostics.silhouette_k}",
                )
            silhouette_figure.update_layout(height=430, margin=dict(l=20, r=20, t=70, b=20))
            st.plotly_chart(silhouette_figure, use_container_width=True)
            st.caption("Higher is better, but a low score means the groups overlap and are weakly separated.")

        summary_k = diagnostics.elbow_k or diagnostics.silhouette_k
        st.info(
            f"Elbow candidate: k={diagnostics.elbow_k}. "
            f"Best silhouette candidate: k={diagnostics.silhouette_k}. "
            f"The membership table uses k={summary_k}."
        )
        st.subheader("3. Cluster solar system")
        st.write(
            f"Dark-space view of **{diagnostics.animation['city'].nunique()} cities**. "
            "Each **sun** is a cluster. Each **moon** is a city orbiting that sun. "
            "Ring size reflects how tight the group is. Press **Orbit / play k** to watch moons "
            "orbit, then migrate to a new sun when k changes. "
            "**Hover a sun** for cohesion + silhouette scores; **hover a moon** for membership fit."
        )
        figure_clusters = build_cluster_animation_figure(
            diagnostics.animation,
            evaluation=diagnostics.evaluation,
        )
        st.plotly_chart(
            figure_clusters,
            use_container_width=True,
            config={"displayModeBar": True, "scrollZoom": True},
        )
        st.caption(
            "Accent colours match the dashboard (indigo / amber / teal). "
            "Sun positions come from vocabulary centroids. "
            "Cohesion = average distance to the sun (lower is tighter). "
            "Fit score = how strongly a city belongs to its current sun (higher is better)."
        )

        st.subheader(f"City membership for the elbow-selected k={summary_k}")
        st.dataframe(
            result.cluster_summary.rename(
                columns={"cluster": "Cluster", "cities": "Cities in this cluster", "top_terms": "Representative terms"}
            ),
            use_container_width=True,
            hide_index=True,
        )

with tab_records:
    st.header("Inspect the records behind the charts")
    st.write("Filter the actual headline rows to understand where a summary number comes from.")
    city_options = ["All cities"] + sorted(result.data["city"].unique().tolist())
    label_options = ["All labels"] + sorted(result.data["crime_label"].unique().tolist())
    record_city = st.selectbox("City", city_options)
    record_label = st.selectbox("Indicator label", label_options)
    records = result.data.copy()
    if record_city != "All cities":
        records = records[records["city"] == record_city]
    if record_label != "All labels":
        records = records[records["crime_label"] == record_label]
    display_columns = ["date", "city", "headline_text", "crime_label", "crime_score", "crime_method"]
    st.write(f"Showing {len(records):,} matching records.")
    st.dataframe(records[display_columns], use_container_width=True, hide_index=True)
    st.download_button(
        "Download these records as CSV",
        records.to_csv(index=False),
        "toi_filtered_headlines.csv",
        "text/csv",
    )

st.divider()
st.caption(
    "Method note: keyword matching is rule-based, not a calibrated probability. "
    "Validate labels on a manually reviewed sample before presenting them as research findings."
)
