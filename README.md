# TOI News Trends

An exploratory media-analysis project for Times of India headlines. It measures **TOI coverage**, not real-world crime incidence.

## What is fixed in this version

- One reproducible input format: CSV or Excel with `publish_date`, `headline_category`, and `headline_text`.
- Dates are parsed and the observed date range is reported instead of being assumed.
- Duplicate and empty headlines are removed.
- City filtering is explicit and configurable.
- Crime detection and crime subtyping are separate steps.
- `Other` is never counted as a criminal subtype.
- Counts are accompanied by coverage shares, so years with different publishing volume are comparable.
- Every model prediction retains its confidence score.
- The dashboard states the correct interpretation: media attention, not crime prevalence.

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Then upload `news.xlsx` or `news.csv` in the dashboard. The original notebooks used Google Drive paths; this version does not depend on Colab or Drive.

## Optional zero-shot model

The default classifier is a transparent keyword baseline so the application works without downloading a large model. To use BART, install the optional dependencies and select it in the dashboard:

```bash
pip install transformers torch
```

Model outputs should be validated against a manually labelled sample before being used as research findings.

## Resume-ready description

> Built a reproducible NLP pipeline and Streamlit dashboard to analyse Times of India headline coverage by city, topic, crime subtype, and year; implemented data cleaning, duplicate removal, normalized coverage metrics, confidence-aware zero-shot classification, and interactive trend visualisation.

