"""Streamlit interface for the corrected TOI analysis pipeline."""

import matplotlib.pyplot as plt
import streamlit as st

from toi_analysis import build_analysis, load_news


st.set_page_config(page_title="TOI News Trends", layout="wide")
st.title("TOI News Trends")
st.caption("This dashboard measures Times of India coverage. It does not estimate real-world crime incidence.")

uploaded = st.file_uploader("Upload news.csv or news.xlsx", type=["csv", "xlsx", "xls"])
if not uploaded:
    st.info("Upload the structured dataset with publish_date, headline_category, and headline_text columns to begin.")
    st.stop()

try:
    news = load_news(uploaded)
except Exception as exc:
    st.error(str(exc))
    st.stop()

st.sidebar.header("Analysis settings")
method = st.sidebar.selectbox("Classification method", ["keyword", "bart"], help="Keyword mode is reproducible without downloading a model. BART is optional zero-shot classification.")
min_year, max_year = int(news.year.min()), int(news.year.max())
year_range = st.sidebar.slider("Year range", min_year, max_year, (min_year, max_year))

filtered = news[news.year.between(*year_range)].copy()
result = build_analysis(filtered, city_only=True, method=method)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Clean headlines", f"{len(filtered):,}")
c2.metric("City headlines", f"{len(result.data):,}")
c3.metric("Cities", f"{result.data['city'].nunique():,}")
c4.metric("Observed dates", f"{result.data['date'].min().date()} to {result.data['date'].max().date()}")

tab1, tab2, tab3 = st.tabs(["City coverage", "Yearly trends", "Classified records"])
with tab1:
    st.subheader("City coverage volume")
    st.bar_chart(result.city_counts.set_index("city").head(15)["articles"])
    st.dataframe(result.city_counts, use_container_width=True, hide_index=True)

with tab2:
    st.subheader("Crime-related media coverage by year")
    st.line_chart(result.yearly_counts[["Crime coverage share"]])
    st.caption("Coverage share = crime-classified city headlines divided by all city headlines in that year.")
    available_labels = [c for c in result.yearly_counts.columns if c not in {"Total coverage", "Crime coverage share"}]
    st.line_chart(result.yearly_counts[available_labels])

with tab3:
    st.subheader("Classified headlines")
    st.dataframe(result.data[["date", "city", "headline_text", "crime_label", "crime_score", "crime_method"]], use_container_width=True, hide_index=True)
    st.download_button("Download classified CSV", result.data.to_csv(index=False), "toi_classified_headlines.csv", "text/csv")

