"""Small, reproducible TOI archive scraper.

Use only where collection is permitted. It stores source HTML alongside the
extracted fields so the dataset can be audited or re-parsed later.
"""

from __future__ import annotations

import argparse
import calendar
import json
import random
import time
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://timesofindia.indiatimes.com"
ALLOWED_GENRES = {"city", "india", "education"}


def archive_starttime(day: date) -> int:
    """Return TOI's archive day index using the notebook's reference date."""
    return 41426 + (day - date(2013, 6, 1)).days


def archive_url(day: date) -> str:
    return (
        f"{BASE_URL}/{day.year}/{day.month}/{day.day}/archivelist/"
        f"year-{day.year},month-{day.month},starttime-{archive_starttime(day)}.cms"
    )


def genre_from_url(url: str) -> str | None:
    parts = url.split(".com/", 1)[-1].split("/articleshow", 1)[0].split("/")
    if not parts:
        return None
    if parts[0] == "city":
        return "city"
    return parts[0] if parts[0] in ALLOWED_GENRES else None


def article_links(session: requests.Session, day: date) -> list[str]:
    response = session.get(archive_url(day), timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    links = {urljoin(BASE_URL, tag["href"]) for tag in soup.find_all("a", href=True) if "/articleshow/" in tag["href"]}
    return sorted(url for url in links if genre_from_url(url) in ALLOWED_GENRES)


def scrape_article(session: requests.Session, url: str, output_dir: Path, day: date) -> bool:
    response = session.get(url, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    content_node = soup.find("div", class_="js_tbl_article")
    headline_node = soup.find("h1")
    if not content_node or not headline_node:
        return False
    author_node = soup.find("div", class_="xf8Pm byline")
    author = " & ".join(a.get_text(" ", strip=True) for a in author_node.find_all("a")) if author_node else None
    article_dir = output_dir / str(day.year) / f"{day.month:02d}" / f"{day.day:02d}"
    article_dir.mkdir(parents=True, exist_ok=True)
    article_id = url.rstrip("/").split("articleshow/")[-1].split(".")[0]
    folder = article_dir / article_id
    folder.mkdir(exist_ok=True)
    content = content_node.get_text(" ", strip=True)
    metadata = {
        "url": url,
        "publish_date": day.strftime("%Y%m%d"),
        "headline_category": genre_from_url(url),
        "headline_text": headline_node.get_text(" ", strip=True),
        "author": author,
    }
    (folder / "article.txt").write_text(content, encoding="utf-8")
    (folder / "metadata.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    (folder / "article.html").write_text(soup.prettify(), encoding="utf-8")
    return True


def scrape(start: date, end: date, output_dir: Path, delay: tuple[float, float] = (2.0, 5.0)) -> None:
    session = requests.Session()
    session.headers["User-Agent"] = "TOI-News-research-scraper/1.0"
    day = start
    while day <= end:
        try:
            links = article_links(session, day)
            print(f"{day}: found {len(links)} relevant links")
            saved = 0
            for url in links:
                try:
                    saved += int(scrape_article(session, url, output_dir, day))
                except requests.RequestException as exc:
                    print(f"  skipped {url}: {exc}")
                time.sleep(random.uniform(*delay))
            print(f"  saved {saved} articles")
        except requests.RequestException as exc:
            print(f"{day}: archive failed: {exc}")
        day += timedelta(days=1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape permitted TOI archive dates")
    parser.add_argument("--start", required=True, help="YYYY-MM-DD")
    parser.add_argument("--end", required=True, help="YYYY-MM-DD")
    parser.add_argument("--output", default="data/raw", help="Output directory")
    args = parser.parse_args()
    scrape(date.fromisoformat(args.start), date.fromisoformat(args.end), Path(args.output))

