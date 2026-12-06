# Data policy

The repository contains only a small demo CSV that documents the expected
schema. Keep the full TOI dataset outside Git unless its redistribution is
permitted. The dashboard is intentionally hardcoded to the provided local
workbook; it does not show an upload control. The analysis loader expects the
original three-column CSV/XLSX schema:

- publish_date
- headline_category
- headline_text

For a public portfolio, publish derived aggregate tables and figures instead
of a full scraped article corpus, article HTML, or user comments.
