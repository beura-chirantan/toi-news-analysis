import pandas as pd

from toi_analysis import bart_dependencies_available, build_analysis, clean_news, cluster_diagnostics, keyword_classify


def frame():
    return pd.DataFrame(
        {
            "publish_date": [20100101, 20100102, 20100102, 20100103],
            "headline_category": ["city.delhi", "city.mumbai", "city.mumbai", "india"],
            "headline_text": [
                "Police investigate murder case",
                "New bus route opens",
                "New bus route opens",
                "National policy announced",
            ],
        }
    )


def test_clean_news_removes_duplicates_and_flags_valid_city_rows():
    result = clean_news(frame())
    assert len(result) == 3
    assert result["is_valid_city"].sum() == 2
    assert result.loc[result["city"] == "Delhi", "year"].iloc[0] == 2010


def test_keyword_classification_is_explainable():
    result = keyword_classify(["Police investigate murder case", "New bus route opens"])
    assert result.loc[0, "crime_label"] == "Murder/Homicide"
    assert result.loc[1, "crime_label"] == "Other"


def test_bart_dependency_probe_returns_a_boolean():
    assert isinstance(bart_dependencies_available(), bool)


def test_build_analysis_returns_city_summary_and_clusters():
    result = build_analysis(clean_news(frame()), cluster_k=2)
    assert set(result.city_counts["city"]) == {"Delhi", "Mumbai"}
    assert "Crime coverage share" in result.yearly_counts.columns
    assert set(result.clusters["city"]) == {"Delhi", "Mumbai"}


def test_cluster_diagnostics_returns_elbow_and_animation_data():
    source = clean_news(
        pd.DataFrame(
            {
                "publish_date": [20100101, 20100102, 20100103, 20100104],
                "headline_category": ["city.delhi", "city.mumbai", "city.pune", "city.jaipur"],
                "headline_text": [
                    "Police investigate murder case",
                    "New train route opens",
                    "University opens research centre",
                    "Heritage district receives funding",
                ],
            }
        )
    )
    analysed = build_analysis(source)
    diagnostics = cluster_diagnostics(analysed.data, max_k=3)
    assert set(diagnostics.projection.columns) == {
        "city",
        "component_1",
        "component_2",
        "component_3",
        "articles",
    }
    assert set(diagnostics.evaluation["k"]) == {2, 3}
    assert set(diagnostics.animation["k"]) == {2, 3}
    assert {"centroid_1", "centroid_2", "centroid_3"}.issubset(diagnostics.animation.columns)
    for k, frame in diagnostics.animation.groupby("k"):
        cluster_ids = sorted(frame["cluster"].astype(int).unique())
        assert cluster_ids == list(range(int(k)))
