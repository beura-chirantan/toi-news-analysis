"""Convert scraper output folders into the schema consumed by the dashboard."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd


def build_dataset(raw_dir: Path) -> pd.DataFrame:
    rows = []
    for metadata_path in raw_dir.rglob("metadata.json"):
        try:
            item = json.loads(metadata_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        rows.append({
            "publish_date": item.get("publish_date"),
            "headline_category": item.get("headline_category", "unknown"),
            "headline_text": item.get("headline_text", ""),
            "author": item.get("author"),
            "url": item.get("url"),
            "source_path": str(metadata_path.parent),
        })
    if not rows:
        raise ValueError(f"No metadata.json files found below {raw_dir}")
    return pd.DataFrame(rows).drop_duplicates(subset=["publish_date", "headline_category", "headline_text"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("raw_dir")
    parser.add_argument("output_csv")
    args = parser.parse_args()
    result = build_dataset(Path(args.raw_dir))
    result.to_csv(args.output_csv, index=False)
    print(f"Wrote {len(result):,} rows to {args.output_csv}")

