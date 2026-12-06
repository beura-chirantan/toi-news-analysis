"""Interactive dashboard for the hardcoded TOI news dataset."""

from pathlib import Path

import altair as alt
import pandas as pd
import plotly.express as px
import streamlit as st

from toi_analysis import build_analysis, load_news


ROOT = Path(__file__).parent
DATA_CANDIDATES = [
    Path("/Users/chiru/Downloads/TOI News Project/news.xlsx"),
    ROOT / "data" / "news.xlsx",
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
    elif chart_style == "Area":
        figure = px.area(frame, **common, color_discrete_sequence=[color], title=title)
    else:
        figure = px.line(frame, **common, markers=True, color_discrete_sequence=[color], title=title)
    figure.update_layout(
        xaxis_title="Publication year",
        yaxis_title=value_title,
        hovermode="x unified",
        margin=dict(l=20, r=20, t=70, b=20),
    )
    st.plotly_chart(figure, use_container_width=True)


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
    ["Keyword matching", "BART zero-shot model"],
    help="Keyword matching is fast and transparent. BART is experimental and should be manually validated.",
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
    chart_style = st.radio("Chart style", ["Line", "Bar", "Area"], horizontal=True)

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
                elif chart_style == "Area":
                    figure = px.area(label_data, **chart_kwargs)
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
        st.subheader("3. Animated 3D city clusters")
        st.write(
            "Press Play or drag the k slider. Each frame recalculates the city assignments for a different number of groups. "
            "Each dot is a city; dot size is headline count."
        )
        animation = diagnostics.animation.copy()
        cluster_ids = sorted(animation["cluster"].unique(), key=int)
        cluster_palette = px.colors.qualitative.Dark24
        cluster_color_map = {
            cluster_id: cluster_palette[index % len(cluster_palette)]
            for index, cluster_id in enumerate(cluster_ids)
        }
        figure_3d = px.scatter_3d(
            animation,
            x="component_1",
            y="component_2",
            z="component_3",
            color="cluster",
            animation_frame="k",
            animation_group="city",
            hover_name="city",
            size="articles",
            color_discrete_map=cluster_color_map,
            labels={
                "component_1": "Text component 1",
                "component_2": "Text component 2",
                "component_3": "Text component 3",
                "cluster": "Cluster",
                "articles": "Headline count",
                "k": "Number of clusters",
            },
            title="Animated 3D city similarity explorer",
        )
        figure_3d.update_layout(
            height=760,
            margin=dict(l=0, r=0, t=70, b=0),
            legend_title_text="Cluster",
            uirevision="toi-cluster-space",
            scene=dict(
                aspectmode="cube",
                uirevision="toi-cluster-space",
                camera=dict(eye=dict(x=1.45, y=1.45, z=1.2)),
                xaxis=dict(
                    range=[
                        float(animation["component_1"].min()),
                        float(animation["component_1"].max()),
                    ]
                ),
                yaxis=dict(
                    range=[
                        float(animation["component_2"].min()),
                        float(animation["component_2"].max()),
                    ]
                ),
                zaxis=dict(
                    range=[
                        float(animation["component_3"].min()),
                        float(animation["component_3"].max()),
                    ]
                ),
            ),
            transition=dict(duration=0),
        )
        for menu in figure_3d.layout.updatemenus or []:
            for button in menu.buttons or []:
                if button.method == "animate":
                    button.args = (
                        button.args[0],
                        {
                            "frame": {"duration": 700, "redraw": False},
                            "transition": {"duration": 0},
                            "mode": "immediate",
                            "fromcurrent": True,
                        },
                    )
        for slider in figure_3d.layout.sliders or []:
            slider.transition = {"duration": 0}
        st.plotly_chart(figure_3d, use_container_width=True)
        st.caption("The 3D axes are mathematical text components; they do not represent latitude, longitude, or crime severity.")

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
