"""Core, reproducible analysis for the TOI headline dataset."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import pandas as pd


REQUIRED_COLUMNS = {"publish_date", "headline_category", "headline_text"}
CRIME_LABELS = [
    "Murder/Homicide", "Kidnapping", "Rape", "Domestic Violence",
    "Acid Attack", "Robbery", "Burglary", "Drug Trafficking",
    "Cyber Crime", "Human Trafficking", "Organized Crime", "Fraud",
]

CRIME_KEYWORDS = {
    "Murder/Homicide": ("murder", "homicide", "killed", "assassinated", "body found"),
    "Kidnapping": ("kidnap", "abduct", "abduction", "held hostage"),
    "Rape": ("rape", "sexual assault", "molest", "molestation"),
    "Domestic Violence": ("domestic violence", "wife beaten", "husband beaten", "dowry death"),
    "Acid Attack": ("acid attack", "acid thrown"),
    "Robbery": ("robbery", "robbed", "loot", "dacoity", "snatched"),
    "Burglary": ("burglary", "burglar", "break-in", "house break"),
    "Drug Trafficking": ("drug trafficking", "narcotic", "heroin", "cocaine", "drug peddl"),
    "Cyber Crime": ("cybercrime", "cyber crime", "online fraud", "phishing", "hacking"),
    "Human Trafficking": ("human trafficking", "trafficked", "flesh trade"),
    "Organized Crime": ("gang", "gangster", "extortion", "organised crime", "organized crime"),
    "Fraud": ("fraud", "scam", "cheat", "forgery", "embezzlement"),
}


@dataclass
class AnalysisResult:
    data: pd.DataFrame
    city_counts: pd.DataFrame
    yearly_counts: pd.DataFrame


def load_news(uploaded_file_or_path) -> pd.DataFrame:
    """Load CSV/XLSX and validate the schema."""
    name = getattr(uploaded_file_or_path, "name", str(uploaded_file_or_path)).lower()
    df = pd.read_excel(uploaded_file_or_path) if name.endswith((".xlsx", ".xls")) else pd.read_csv(uploaded_file_or_path)
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")
    return clean_news(df)


def clean_news(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["headline_text"] = out["headline_text"].fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    out["headline_category"] = out["headline_category"].fillna("unknown").astype(str).str.strip().str.lower()
    raw_dates = out["publish_date"].astype(str).str.extract(r"(\d{8})", expand=False)
    out["date"] = pd.to_datetime(raw_dates, format="%Y%m%d", errors="coerce")
    out = out[out["headline_text"].ne("") & out["date"].notna()].copy()
    out = out.drop_duplicates(subset=["date", "headline_category", "headline_text"]).reset_index(drop=True)
    out["year"] = out["date"].dt.year.astype(int)
    out["city"] = out["headline_category"].where(out["headline_category"].str.startswith("city."), pd.NA)
    out["city"] = out["city"].str.removeprefix("city.").str.title()
    out["is_city_news"] = out["headline_category"].str.startswith("city.")
    return out


def keyword_classify(texts: Iterable[str]) -> pd.DataFrame:
    """Conservative, explainable baseline; one headline gets at most one subtype."""
    rows = []
    for text in texts:
        lowered = str(text).lower()
        matches = [label for label, words in CRIME_KEYWORDS.items() if any(word in lowered for word in words)]
        label = matches[0] if matches else "Other"
        rows.append({"crime_label": label, "crime_score": 1.0 if matches else 0.0, "crime_method": "keyword"})
    return pd.DataFrame(rows)


def bart_classify(texts: Iterable[str]) -> pd.DataFrame:
    """Optional BART classifier with explicit candidate labels and scores."""
    try:
        from transformers import pipeline
    except ImportError as exc:
        raise RuntimeError("Install optional dependencies with: pip install transformers torch") from exc
    classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")
    rows = []
    for result in classifier(list(texts), candidate_labels=["criminal", "other"], multi_label=False):
        rows.append({"crime_label": result["labels"][0], "crime_score": float(result["scores"][0]), "crime_method": "bart"})
    return pd.DataFrame(rows)


def build_analysis(df: pd.DataFrame, city_only: bool = True, method: str = "keyword") -> AnalysisResult:
    data = df[df["is_city_news"]].copy() if city_only else df.copy()
    if method == "bart":
        predictions = bart_classify(data["headline_text"])
    else:
        predictions = keyword_classify(data["headline_text"])
    data = pd.concat([data.reset_index(drop=True), predictions], axis=1)
    data["is_criminal"] = data["crime_label"].ne("Other")
    city_counts = data.groupby("city", dropna=False).size().rename("articles").sort_values(ascending=False).reset_index()
    yearly = data.groupby(["year", "crime_label"]).size().unstack(fill_value=0).sort_index()
    yearly["Total coverage"] = yearly.sum(axis=1)
    yearly["Crime coverage share"] = (data.groupby("year")["is_criminal"].mean() * 100).round(2)
    return AnalysisResult(data, city_counts, yearly)

