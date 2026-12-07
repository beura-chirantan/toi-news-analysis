# Data policy

The repository contains a bundled `news.csv` dataset plus a small demo CSV.
Keep the full TOI workbook outside Git unless its redistribution is permitted.
The dashboard is intentionally hardcoded to the provided local workbook first,
then falls back to `data/news.csv` and `data/sample_news.csv`; it does not show
an upload control. The analysis loader expects the original three-column
CSV/XLSX schema:

- publish_date
- headline_category
- headline_text

For a public portfolio, publish derived aggregate tables and figures instead
of a full scraped article corpus, article HTML, or user comments.
