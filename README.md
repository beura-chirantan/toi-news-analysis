# TOI News Trends

An end-to-end media-analysis project for Times of India archive headlines.
The project measures **news coverage**, not real-world crime incidence.

## Project story

1. Scrape permitted TOI archive pages and preserve source article HTML and metadata.
2. Normalize dates and headline text, remove exact duplicates, and isolate valid city categories.
3. Classify crime-related coverage using keyword matching or BART zero-shot classification.
4. Compare coverage by city and year using counts and coverage shares.
5. Extract city-level TF-IDF terms and group similar city profiles with K-Means and a 2D SVD projection.
6. Explore the results in the Streamlit dashboard.

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The dashboard first loads the provided workbook from the local project environment:

`/Users/chiru/Downloads/TOI News Project/news.xlsx`

There is no upload control. If the workbook is moved, update `DATA_CANDIDATES`
in `app.py`. When that workbook is unavailable, the app falls back to the
bundled `data/news.csv` dataset, then to the small schema example in
`data/sample_news.csv`.
The full workbook is intentionally not committed to GitHub.
The expected columns are:

| Column | Meaning |
| --- | --- |
| `publish_date` | Date formatted as `YYYYMMDD` |
| `headline_category` | TOI category such as `city.delhi` |
| `headline_text` | Headline text |

## Repository layout

```text
app.py                 Streamlit interface
toi_analysis.py        Cleaning, classification, coverage metrics, clustering
scraper.py             Rate-limited archive/article scraper
build_dataset.py       Convert scraper metadata into a flat CSV
data/sample_news.csv   Small demo dataset
data/news.csv          Bundled dataset used when the workbook is unavailable
tests/                 Fast regression tests
notebooks/              Place for cleaned, final notebooks
outputs/figures/        Exported portfolio visuals
```

## Scraping note

Use `scraper.py` only where collection is permitted. It uses a polite delay,
stores the source URL, and preserves HTML for auditing. Do not commit a full
scraped article corpus or comments without checking the source site's terms and
copyright. The public repository should contain code, a small permitted sample,
and derived summary outputs.

## Research limitations

- Headlines measure editorial attention; they are not police records.
- “Crime coverage share” is not a crime rate because there is no population denominator.
- Keyword matching is an explainable rule-based indicator, not a calibrated probability model.
- BART zero-shot labels require manual validation and should be reported with confidence scores.
- City clusters are exploratory. A low silhouette score means the grouping is weak, not that cities are objectively similar.
- Sparse periods and changes in TOI publishing practices can change apparent trends.

## BART mode

```bash
pip install -r requirements.txt
```

After restarting the dashboard, select `BART zero-shot model`. If its packages are not available,
the dashboard keeps the control on Keyword matching and explains how to enable BART instead of
crashing. The first BART run may download the model from Hugging Face. For a research-grade result,
manually label a validation sample and report precision, recall, and F1 before presenting model
outputs as findings.

## Deployment

Push this repository to GitHub, then deploy `app.py` through Streamlit Community
Cloud only after moving the workbook to a permitted, portable project location.
The current hardcoded path is intended for the local project environment.

## Resume-ready description

> Built a reproducible NLP pipeline and Streamlit dashboard to analyse Times of India headline coverage by city, topic, crime subtype, and year; implemented data cleaning, duplicate removal, normalized coverage metrics, confidence-aware classification, TF-IDF term extraction, and exploratory city clustering.
