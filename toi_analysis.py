"""Reproducible analysis for the TOI headline dataset.

The project measures media coverage, not real-world crime incidence. The
functions keep cleaning, classification, coverage metrics, and exploratory
city clustering in one testable place.
"""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
import re
from typing import Iterable

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import silhouette_score
from sklearn.metrics.pairwise import euclidean_distances


REQUIRED_COLUMNS = {"publish_date", "headline_category", "headline_text"}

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
    city_terms: pd.DataFrame
    clusters: pd.DataFrame
    cluster_summary: pd.DataFrame
    silhouette: float | None
    diagnostics: ClusterDiagnostics


@dataclass
class ClusterDiagnostics:
    projection: pd.DataFrame
    evaluation: pd.DataFrame
    animation: pd.DataFrame
    elbow_k: int | None
    silhouette_k: int | None


def load_news(uploaded_file_or_path) -> pd.DataFrame:
    """Load CSV/XLSX input and validate the expected three-column schema."""
    name = getattr(uploaded_file_or_path, "name", str(uploaded_file_or_path)).lower()
    if name.endswith((".xlsx", ".xls")):
        df = pd.read_excel(uploaded_file_or_path)
    else:
        df = pd.read_csv(uploaded_file_or_path)
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")
    return clean_news(df)


def clean_news(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize text and dates, remove empty rows and exact duplicates."""
    out = df.copy()
    out["headline_text"] = (
        out["headline_text"].fillna("").astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    )
    out["headline_category"] = out["headline_category"].fillna("unknown").astype(str).str.strip().str.lower()
    raw_dates = out["publish_date"].astype(str).str.extract(r"(\d{8})", expand=False)
    out["date"] = pd.to_datetime(raw_dates, format="%Y%m%d", errors="coerce")
    out = out[out["headline_text"].ne("") & out["date"].notna()].copy()
    out = out.drop_duplicates(subset=["date", "headline_category", "headline_text"]).reset_index(drop=True)
    out["year"] = out["date"].dt.year.astype(int)
    out["is_city_news"] = out["headline_category"].str.startswith("city.")
    out["city"] = out["headline_category"].str.removeprefix("city.").str.replace("-", " ").str.title()
    # Exclude malformed archive categories that contain an entire headline.
    out["is_valid_city"] = (
        out["is_city_news"]
        & out["city"].str.len().between(2, 32)
        & out["city"].str.fullmatch(r"[A-Za-z][A-Za-z ]*")
    )
    return out


def keyword_classify(texts: Iterable[str]) -> pd.DataFrame:
    """Return an explainable baseline; vectorized for large headline files."""
    lowered = pd.Series(list(texts), dtype="string").fillna("").str.lower()
    labels = pd.Series("Other", index=lowered.index, dtype="string")
    for label, words in CRIME_KEYWORDS.items():
        pattern = "|".join(re.escape(word) for word in words)
        matches = lowered.str.contains(pattern, regex=True, na=False) & labels.eq("Other")
        labels.loc[matches] = label
    return pd.DataFrame(
        {
            "crime_label": labels,
            "crime_score": labels.ne("Other").astype(float),
            "crime_method": "keyword",
        }
    )


def bart_classify(texts: Iterable[str]) -> pd.DataFrame:
    """BART zero-shot classifier for a binary crime/other decision."""
    try:
        from transformers import pipeline
    except ImportError as exc:
        raise RuntimeError("BART dependencies are unavailable. Run: pip install -r requirements.txt") from exc
    try:
        classifier = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")
    except Exception as exc:
        raise RuntimeError(
            "The BART model could not be loaded. Check your internet connection and Hugging Face access, "
            "then restart the app."
        ) from exc
    rows = []
    for result in classifier(list(texts), candidate_labels=["criminal", "other"], multi_label=False):
        rows.append(
            {
                "crime_label": result["labels"][0].title(),
                "crime_score": float(result["scores"][0]),
                "crime_method": "bart-zero-shot",
            }
        )
    return pd.DataFrame(rows)


def bart_dependencies_available() -> bool:
    """Return whether the packages needed by the BART classifier are installed."""
    return all(importlib.util.find_spec(package) is not None for package in ("transformers", "torch"))


def _city_text_profile(data: pd.DataFrame):
    """Build the shared city-level text matrix used by all clustering views."""
    grouped = data.groupby("city")["headline_text"].apply(lambda values: " ".join(values)).sort_index()
    if grouped.empty:
        return grouped, None, None
    # The archive has many repeated city headlines. Capping the vocabulary keeps
    # the interactive K-Means diagnostics responsive without changing the city
    # grouping concept.
    vectorizer = TfidfVectorizer(
        stop_words="english", ngram_range=(1, 2), max_df=0.95, max_features=5000
    )
    return grouped, vectorizer, vectorizer.fit_transform(grouped)


def _city_terms(data: pd.DataFrame, top_n: int = 8, profile=None) -> pd.DataFrame:
    """Extract distinctive terms from each city's aggregated headline text."""
    grouped, vectorizer, matrix = profile or _city_text_profile(data)
    if grouped.empty:
        return pd.DataFrame(columns=["city", "top_terms"])
    terms = vectorizer.get_feature_names_out()
    rows = []
    for row_number, city in enumerate(grouped.index):
        indexes = matrix[row_number].toarray().ravel().argsort()[::-1][:top_n]
        rows.append({"city": city, "top_terms": ", ".join(terms[index] for index in indexes)})
    return pd.DataFrame(rows)


def _city_clusters(
    data: pd.DataFrame, requested_k: int = 6, profile=None
) -> tuple[pd.DataFrame, pd.DataFrame, float | None]:
    """Cluster city headline profiles and return a 2D exploratory projection."""
    grouped, vectorizer, matrix = profile or _city_text_profile(data)
    if len(grouped) < 2:
        empty = pd.DataFrame(columns=["city", "cluster", "x", "y", "articles"])
        return empty, pd.DataFrame(columns=["cluster", "cities", "top_terms"]), None

    k = min(max(2, int(requested_k)), len(grouped) - 1) if len(grouped) > 2 else 2
    model = KMeans(n_clusters=k, random_state=42, n_init=10)
    labels = model.fit_predict(matrix)
    score = (
        float(silhouette_score(matrix, labels))
        if len(grouped) > 2 and len(set(labels)) > 1
        else None
    )

    if matrix.shape[1] >= 2:
        projection = TruncatedSVD(n_components=2, random_state=42).fit_transform(matrix)
    else:
        projection = pd.DataFrame(matrix.toarray()).reindex(columns=[0, 1], fill_value=0).to_numpy()

    counts = data["city"].value_counts().reindex(grouped.index).fillna(0).astype(int)
    clusters = pd.DataFrame(
        {
            "city": grouped.index,
            "cluster": labels.astype(int),
            "x": projection[:, 0],
            "y": projection[:, 1],
            "articles": counts.values,
        }
    )
    term_names = vectorizer.get_feature_names_out()
    summary_rows = []
    for cluster_id, cities in clusters.groupby("cluster")["city"]:
        row_ids = [grouped.index.get_loc(city) for city in cities]
        scores = matrix[row_ids].mean(axis=0).A1
        top = scores.argsort()[::-1][:8]
        summary_rows.append(
            {
                "cluster": int(cluster_id),
                "cities": ", ".join(cities),
                "top_terms": ", ".join(term_names[index] for index in top),
            }
        )
    return clusters, pd.DataFrame(summary_rows).sort_values("cluster"), score


def _elbow_candidate(evaluation: pd.DataFrame) -> int | None:
    """Return a transparent elbow candidate using maximum distance to a line."""
    if len(evaluation) < 3:
        return None
    x = evaluation["k"].astype(float)
    y = evaluation["inertia"].astype(float)
    x_span = x.max() - x.min()
    y_span = y.max() - y.min()
    if x_span == 0 or y_span == 0:
        return None
    xn = (x - x.min()) / x_span
    yn = (y - y.min()) / y_span
    x1, y1 = float(xn.iloc[0]), float(yn.iloc[0])
    x2, y2 = float(xn.iloc[-1]), float(yn.iloc[-1])
    denominator = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
    if denominator == 0:
        return None
    distances = abs((x2 - x1) * (y1 - yn) - (x1 - xn) * (y2 - y1)) / denominator
    return int(evaluation.iloc[int(distances.to_numpy().argmax())]["k"])


def _align_cluster_labels(
    previous_centers: np.ndarray | None,
    previous_count: int,
    labels: np.ndarray,
    centers: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Keep cluster colours stable across k by matching centroids to the previous frame."""
    if previous_centers is None or previous_count == 0:
        order = np.argsort(centers[:, 0])
        remapped_centers = centers[order]
        mapping = {int(old): int(new) for new, old in enumerate(order)}
        remapped_labels = np.array([mapping[int(label)] for label in labels], dtype=int)
        return remapped_labels, remapped_centers

    # Greedy nearest-centroid matching is enough for the small k values used here.
    cost = euclidean_distances(previous_centers, centers)
    mapping: dict[int, int] = {}
    used_new: set[int] = set()
    pairs = [
        (float(cost[prev_id, new_id]), int(prev_id), int(new_id))
        for prev_id in range(previous_centers.shape[0])
        for new_id in range(centers.shape[0])
    ]
    for _, prev_id, new_id in sorted(pairs):
        if prev_id in mapping.values() or new_id in used_new:
            continue
        mapping[new_id] = prev_id
        used_new.add(new_id)
        if len(used_new) == previous_centers.shape[0]:
            break

    next_id = previous_count
    for new_id in range(len(centers)):
        if new_id not in mapping:
            mapping[new_id] = next_id
            next_id += 1

    remapped_labels = np.array([mapping[int(label)] for label in labels], dtype=int)
    remapped_centers = np.zeros_like(centers)
    for new_id, aligned_id in mapping.items():
        remapped_centers[aligned_id] = centers[new_id]
    return remapped_labels, remapped_centers


def cluster_diagnostics(data: pd.DataFrame, max_k: int = 12, profile=None) -> ClusterDiagnostics:
    """Evaluate candidate k values and produce animated 3D city assignments."""
    grouped, vectorizer, matrix = profile or _city_text_profile(data)
    empty_projection = pd.DataFrame(columns=["city", "component_1", "component_2", "component_3", "articles"])
    empty_evaluation = pd.DataFrame(columns=["k", "inertia", "silhouette"])
    empty_animation = pd.DataFrame(
        columns=[
            "k",
            "city",
            "cluster",
            "component_1",
            "component_2",
            "component_3",
            "articles",
            "centroid_1",
            "centroid_2",
            "centroid_3",
        ]
    )
    if len(grouped) < 3:
        return ClusterDiagnostics(empty_projection, empty_evaluation, empty_animation, None, None)

    n_components = max(1, min(3, matrix.shape[1], len(grouped) - 1))
    raw_projection = TruncatedSVD(n_components=n_components, random_state=42).fit_transform(matrix)
    projection = (
        pd.DataFrame(raw_projection, columns=[f"component_{i + 1}" for i in range(n_components)])
        .reindex(columns=["component_1", "component_2", "component_3"], fill_value=0.0)
    )
    counts = data["city"].value_counts().reindex(grouped.index).fillna(0).astype(int).to_numpy()
    projection.insert(0, "city", grouped.index.to_list())
    projection["articles"] = counts

    max_candidate = min(max(2, int(max_k)), len(grouped) - 1)
    evaluation_rows = []
    animation_rows = []
    previous_centers = None
    previous_count = 0
    padded_projection = np.pad(raw_projection, ((0, 0), (0, max(0, 3 - raw_projection.shape[1]))))
    for k in range(2, max_candidate + 1):
        model = KMeans(n_clusters=k, random_state=42, n_init=10)
        raw_labels = model.fit_predict(matrix)
        score = float(silhouette_score(matrix, raw_labels)) if len(grouped) > k else None
        evaluation_rows.append({"k": k, "inertia": float(model.inertia_), "silhouette": score})

        # Match centroids in the same 3D space used by the animation so colours stay coherent.
        raw_centers_3d = np.vstack(
            [padded_projection[raw_labels == cluster_id].mean(axis=0) for cluster_id in range(k)]
        )
        labels, centers_3d = _align_cluster_labels(
            previous_centers, previous_count, raw_labels, raw_centers_3d
        )
        previous_centers = centers_3d
        previous_count = k

        for city, label, coords, articles in zip(grouped.index, labels, padded_projection, counts):
            centroid = centers_3d[int(label)]
            animation_rows.append(
                {
                    "k": k,
                    "city": city,
                    "cluster": str(int(label)),
                    "component_1": float(coords[0]),
                    "component_2": float(coords[1]),
                    "component_3": float(coords[2]),
                    "articles": int(articles),
                    "centroid_1": float(centroid[0]),
                    "centroid_2": float(centroid[1]),
                    "centroid_3": float(centroid[2]),
                }
            )

    evaluation = pd.DataFrame(evaluation_rows)
    animation = pd.DataFrame(animation_rows)
    elbow_k = _elbow_candidate(evaluation)
    valid_scores = evaluation.dropna(subset=["silhouette"])
    silhouette_k = int(valid_scores.loc[valid_scores["silhouette"].idxmax(), "k"]) if not valid_scores.empty else None
    return ClusterDiagnostics(projection, evaluation, animation, elbow_k, silhouette_k)


def build_analysis(
    df: pd.DataFrame,
    city_only: bool = True,
    method: str = "keyword",
    cluster_k: int | None = None,
) -> AnalysisResult:
    """Run classification, coverage summaries, terms, and exploratory clustering."""
    data = df[df["is_valid_city"]].copy() if city_only else df.copy()
    predictions = bart_classify(data["headline_text"]) if method == "bart" else keyword_classify(data["headline_text"])
    data = pd.concat([data.reset_index(drop=True), predictions], axis=1)
    data["is_criminal"] = data["crime_label"].eq("Criminal") | data["crime_label"].ne("Other")

    city_counts = (
        data.groupby("city")
        .agg(articles=("headline_text", "size"), crime_headlines=("is_criminal", "sum"))
        .assign(crime_coverage_share=lambda frame: (frame["crime_headlines"] / frame["articles"] * 100).round(2))
        .sort_values("articles", ascending=False)
        .reset_index()
    )
    yearly = data.groupby(["year", "crime_label"]).size().unstack(fill_value=0).sort_index()
    yearly["Total coverage"] = data.groupby("year").size()
    yearly["Crime coverage share"] = (data.groupby("year")["is_criminal"].mean() * 100).round(2)
    city_profile = _city_text_profile(data)
    max_diagnostic_k = min(18, max(2, data["city"].nunique() - 1))
    diagnostics = cluster_diagnostics(data, max_k=max_diagnostic_k, profile=city_profile)
    if cluster_k is None:
        cluster_k = diagnostics.elbow_k or diagnostics.silhouette_k or min(
            5, max(2, data["city"].nunique() - 1)
        )
    clusters, cluster_summary, cluster_score = _city_clusters(data, cluster_k, profile=city_profile)
    return AnalysisResult(
        data=data,
        city_counts=city_counts,
        yearly_counts=yearly,
        city_terms=_city_terms(data, profile=city_profile),
        clusters=clusters,
        cluster_summary=cluster_summary,
        silhouette=cluster_score,
        diagnostics=diagnostics,
    )
