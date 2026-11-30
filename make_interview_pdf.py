from __future__ import annotations

import os
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages


OUT = Path("output/pdf/toi_news_project_interview_guide.pdf")
OUT.parent.mkdir(parents=True, exist_ok=True)

BLUE = "#123B5D"
TEAL = "#0E7490"
INK = "#1F2937"
MUTED = "#5B6773"
LIGHT = "#EAF2F7"


def page_header(ax, title, page_no):
    ax.text(0.07, 0.965, "TOI NEWS TRENDS", fontsize=8, color=TEAL, weight="bold", va="top")
    ax.text(0.93, 0.965, f"{page_no:02d}", fontsize=8, color=MUTED, ha="right", va="top")
    ax.plot([0.07, 0.93], [0.947, 0.947], color="#D4DEE7", lw=0.8)
    ax.text(0.07, 0.055, "Interview guide | Interpret results as media coverage, not crime incidence", fontsize=7, color=MUTED)


def draw_page(pdf, title, blocks, page_no, subtitle=None):
    fig = plt.figure(figsize=(8.5, 11), facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    page_header(ax, title, page_no)
    y = 0.90
    if subtitle:
        ax.text(0.07, y, subtitle, fontsize=10, color=MUTED, va="top")
        y -= 0.045
    for kind, text in blocks:
        if kind == "h":
            y -= 0.012
            ax.text(0.07, y, text, fontsize=15, color=BLUE, weight="bold", va="top")
            y -= 0.034
        elif kind == "sub":
            y -= 0.006
            ax.text(0.07, y, text, fontsize=10.5, color=TEAL, weight="bold", va="top")
            y -= 0.024
        elif kind == "callout":
            lines = textwrap.wrap(text, width=92)
            height = 0.027 * len(lines) + 0.030
            ax.add_patch(plt.Rectangle((0.07, y-height+0.007), 0.86, height, color=LIGHT, ec="none"))
            ax.text(0.09, y-0.012, "\n".join(lines), fontsize=9.2, color=INK, va="top", linespacing=1.35)
            y -= height + 0.018
        elif kind == "code":
            lines = textwrap.wrap(text, width=90, replace_whitespace=False, drop_whitespace=False)
            ax.add_patch(plt.Rectangle((0.07, y-0.024*len(lines)-0.022), 0.86, 0.024*len(lines)+0.028, color="#F5F7F9", ec="#E0E7ED"))
            ax.text(0.09, y-0.012, "\n".join(lines), family="DejaVu Sans Mono", fontsize=7.7, color=INK, va="top", linespacing=1.25)
            y -= 0.024*len(lines) + 0.045
        else:
            lines = textwrap.wrap(text, width=94)
            ax.text(0.07, y, "\n".join(lines), fontsize=9.2, color=INK, va="top", linespacing=1.45)
            y -= 0.023 * len(lines) + 0.018
        if y < 0.10:
            break
    pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)


def title_page(pdf):
    fig = plt.figure(figsize=(8.5, 11), facecolor="#F7FAFC")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    ax.add_patch(plt.Rectangle((0, 0.63), 1, 0.37, color=BLUE))
    ax.text(0.08, 0.88, "TOI NEWS TRENDS", fontsize=12, color="#A7F3D0", weight="bold")
    ax.text(0.08, 0.77, "Complete Project\nInterview Guide", fontsize=29, color="white", weight="bold", linespacing=1.08)
    ax.text(0.08, 0.68, "From archive URLs to city-level topic and crime-coverage trends", fontsize=12, color="#D9EAF5")
    ax.text(0.08, 0.54, "What this guide gives you", fontsize=15, color=TEAL, weight="bold")
    items = [
        "A clear end-to-end explanation of the project",
        "The purpose and impact of every procedure",
        "The corrected technical design and data schema",
        "How to discuss BART, validation, and limitations",
        "Interview-ready answers and resume wording",
    ]
    y = 0.49
    for item in items:
        ax.text(0.10, y, "- " + item, fontsize=11, color=INK)
        y -= 0.042
    ax.text(0.08, 0.20, "Important dataset fact", fontsize=12, color=TEAL, weight="bold")
    ax.text(0.08, 0.16, "The available news.xlsx covers 2001-01-02 to 2011-01-23.\nIt does not currently support 2021-2024 analysis.", fontsize=11, color=INK, linespacing=1.5)
    ax.text(0.08, 0.07, "Prepared from the TOI scraping and headline-analysis notebooks", fontsize=8.5, color=MUTED)
    pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)


pages = [
    ("1. Project in one minute", [
        ("callout", "Interview answer: I built an exploratory media-analysis pipeline using Times of India archive data. I collected or loaded dated headlines, extracted city information from TOI URL/category metadata, classified headlines with zero-shot NLP, refined criminal headlines into crime subtypes, and visualized coverage by city and year."),
        ("sub", "The key interpretation"),
        ("p", "The project measures what TOI covered, not the actual number of crimes or the complete state of Indian society. A rise in criminal headlines means an increase in media attention unless it is validated against external crime statistics."),
        ("sub", "Research question"),
        ("p", "Which topics received attention in Indian media, how did city-level coverage differ, and how did TOI's coverage of crime and other topics change over time?"),
        ("sub", "Core output"),
        ("code", "city + year + main_classification + crime_subcategory + count + coverage_share"),
    ]),
    ("2. End-to-end architecture", [
        ("h", "The pipeline"),
        ("code", "Archive URL -> article URL -> article HTML -> metadata/text -> clean dataset -> city filter -> BART labels -> crime subtypes -> aggregation -> charts"),
        ("sub", "Phase 1: collection"),
        ("p", "The scraper visited TOI archive pages date by date. It found article links containing /articleshow/, normalized absolute and relative URLs, fetched the article page, and saved the original HTML plus extracted content."),
        ("sub", "Phase 2: structuring"),
        ("p", "Each article became a row or a metadata record. The important fields were publish_date, headline_category or URL-derived genre, headline_text, article text, author, URL, and source path."),
        ("sub", "Phase 3: NLP"),
        ("p", "The city subset was classified first into broad labels such as criminal, political, and other. Only the criminal subset was then assigned a detailed crime type."),
        ("sub", "Phase 4: trend analysis"),
        ("p", "The final table was grouped by city and year. Both raw counts and normalized coverage shares were plotted so that years with different publication volumes can be compared."),
    ]),
    ("3. Data collection from TOI", [
        ("sub", "How the archive scraper worked"),
        ("p", "For each day, the scraper constructed the TOI archive URL, downloaded the archive page, parsed all anchor tags with BeautifulSoup, retained article links, and requested each article page."),
        ("sub", "Why preserve three representations?"),
        ("p", "article.html preserves the source for auditability; article.txt is convenient for NLP; metadata.json makes the corpus easy to index and convert into CSV or Excel."),
        ("sub", "Why handle relative and absolute URLs?"),
        ("p", "Archive pages may contain both full URLs and paths beginning with /. Using urljoin prevents malformed URLs and duplicate domain prefixes."),
        ("sub", "Why use delays and error handling?"),
        ("p", "Random delays reduce request pressure. A failed article should be logged and skipped rather than terminating a month-long collection job."),
        ("callout", "Interview wording: I designed the scraper to be restartable and auditable. The raw HTML was retained so that extraction rules could be improved without scraping the source again."),
    ]),
    ("4. Metadata and city construction", [
        ("sub", "How city metadata was inferred"),
        ("p", "TOI URL paths and headline_category values use patterns such as city.delhi or /city/delhi/. The pipeline converts this into a normalized city field such as Delhi."),
        ("code", "headline_category = city.delhi -> city = Delhi -> is_city_news = True"),
        ("sub", "Important caveat"),
        ("p", "A TOI city section identifies the editorial edition or coverage area. It is not always proof that every event in the article occurred in that city. This is why the final result should be described as city-level media coverage."),
        ("sub", "Recommended final schema"),
        ("code", "publish_date, year, month, day, url, city, headline_category, headline_text, article_text, author, main_classification, classification_score, crime_subcategory"),
        ("sub", "Current file facts"),
        ("p", "news.xlsx has 1,048,575 rows, 349 categories, no missing values in its three columns, and 10,126 duplicate rows. Its date range is 2 January 2001 through 23 January 2011."),
    ]),
    ("5. Cleaning and quality checks", [
        ("sub", "What must happen before modeling"),
        ("p", "Validate required columns; parse dates; remove empty headlines; normalize whitespace and category text; remove duplicates; record invalid dates; report the observed date range; and keep a log of removed rows."),
        ("sub", "Why deduplicate?"),
        ("p", "Repeated headlines can artificially inflate the apparent popularity of a topic. Deduplication makes counts closer to the number of distinct published items."),
        ("sub", "Why preserve the raw file?"),
        ("p", "Cleaning should produce a new analysis table, not overwrite the raw source. This preserves reproducibility and lets you compare before and after row counts."),
        ("sub", "Date extraction"),
        ("code", "20010528 -> 2001-05-28 -> year 2001, month 5, day 28"),
        ("callout", "Do not claim 2001-2024 coverage until the actual file contains dates through 2024. The current Excel file stops in January 2011 and is exactly at Excel's maximum data-row capacity, so it may be truncated."),
    ]),
    ("6. Broad topic classification with BART", [
        ("sub", "What zero-shot classification means"),
        ("p", "The model receives text and candidate labels at inference time. It was not trained specifically on your TOI labels. It compares how well the headline entails each candidate label and returns scores."),
        ("code", "candidate_labels = ['criminal', 'political', 'other']"),
        ("sub", "Why Facebook BART was used"),
        ("p", "facebook/bart-large-mnli is trained for natural-language inference and is commonly used for zero-shot classification. It was easier to configure correctly than the attempted Llama pipeline."),
        ("sub", "Correct operational rule"),
        ("p", "Store both the predicted label and its score. Apply a threshold chosen from validation data. Do not blindly accept the top label when the model is uncertain."),
        ("sub", "Batch processing"),
        ("p", "Hugging Face Dataset.map with batches reduces Python overhead and is suitable for a large headline corpus, although the pipeline should be genuinely batched and GPU use should be monitored."),
    ]),
    ("7. Crime filtering and sub-classification", [
        ("sub", "Two separate decisions"),
        ("p", "First decide whether a headline is criminal or not. Only after that should criminal headlines receive a detailed subtype. This prevents political or ordinary city headlines from entering the crime analysis."),
        ("code", "broad_label = criminal / other\ncrime_subcategory = Murder/Homicide, Rape, Robbery, Cyber Crime, Fraud, ..."),
        ("sub", "Suggested crime labels"),
        ("p", "Murder/Homicide, Kidnapping, Rape, Domestic Violence, Acid Attack, Robbery, Burglary, Drug Trafficking, Cyber Crime, Human Trafficking, Organized Crime, Fraud, and Other."),
        ("sub", "Major notebook bug to explain honestly"),
        ("p", "The old code kept rows when classification was in candidate_labels, but candidate_labels included Other and every crime subtype. Therefore every headline could be retained as a supposed criminal case. The corrected pipeline defines is_criminal as crime_label != Other and keeps the broad and detailed stages separate."),
    ]),
    ("8. City and time aggregation", [
        ("sub", "City table"),
        ("p", "For each city, count the number of headlines by main classification and by crime subtype. Show both the count and the share of that city's coverage."),
        ("sub", "Year table"),
        ("p", "For each year, count criminal and non-criminal city headlines. Then calculate crime coverage share: criminal city headlines divided by all city headlines in that year."),
        ("code", "crime_coverage_share = criminal_city_headlines / all_city_headlines * 100"),
        ("sub", "Why normalize?"),
        ("p", "Raw counts rise if the newspaper publishes more articles. A share is more informative for comparing years, although it still measures editorial attention rather than actual crime."),
        ("sub", "Plots"),
        ("p", "Use stacked bars for city composition, line charts for yearly shares, and separate crime-subtype lines for readable trends. Always show sample size and the date range beside the chart."),
    ]),
    ("9. What the current data can and cannot answer", [
        ("sub", "It can answer"),
        ("p", "Which TOI headline categories are frequent; which cities have more coverage; how the share of classified crime coverage varies over 2001 to January 2011; and which crime labels are most visible in the available corpus."),
        ("sub", "It cannot answer by itself"),
        ("p", "Whether crime actually increased; whether one city is objectively more dangerous; whether Indian society changed in a causal sense; or what happened from 2021 to 2024, because those years are not in news.xlsx."),
        ("callout", "Best interpretation: The project is a longitudinal study of TOI's editorial attention. External sources such as official crime statistics would be needed to compare media attention with real-world incidence."),
        ("sub", "Potential confounders"),
        ("p", "Changes in TOI editorial policy, number of editions, internet adoption, major one-off events, headline-writing style, archive completeness, and model behavior can all affect the observed trend."),
    ]),
    ("10. Validation and research quality", [
        ("sub", "How to validate BART"),
        ("p", "Randomly sample headlines from each city and year. Have a human label criminal, political, other, and crime subtype. Compare model predictions with the labels."),
        ("code", "precision = correct predicted positives / all predicted positives\nrecall = correct predicted positives / all actual positives\nF1 = harmonic mean of precision and recall"),
        ("sub", "What to report"),
        ("p", "Report sample size, label definitions, human-labeling process, inter-rater agreement if more than one annotator is used, model threshold, precision, recall, F1, and examples of errors."),
        ("sub", "Why errors matter"),
        ("p", "Short headlines are ambiguous. A phrase such as case filed, attack, or arrested may be political, criminal, or ordinary reporting depending on context. Model confidence alone does not guarantee correctness."),
        ("sub", "Recommended sensitivity analysis"),
        ("p", "Repeat the trend using several thresholds or a manually reviewed subset. If the conclusion changes greatly, report that the result is unstable."),
    ]),
    ("11. Technical issues from the old notebooks", [
        ("p", "The notebooks were valuable prototypes but had state and reproducibility issues: Google Drive paths changed; variables were reused across weeks; some cells depended on earlier execution order; and warnings showed assignment to DataFrame slices."),
        ("p", "The Llama zero-shot pipeline emitted warnings about an uninitialized classification layer and missing entailment mapping. Those outputs should not be used as final results."),
        ("p", "The crime subcategory function did not consistently pass candidate labels to the pipeline. Some plot titles mentioned political labels even when the code used only criminal and other."),
        ("p", "The scraper and news.xlsx were not connected by a documented conversion step. The corrected codebase now separates scraping, metadata-to-CSV conversion, cleaning, modeling, and dashboard display."),
        ("sub", "How to say this in an interview"),
        ("callout", "The original work was an exploratory prototype. I audited it, identified logical and reproducibility issues, and refactored it into a modular pipeline with explicit schema validation, duplicate removal, confidence retention, normalized metrics, and a user-facing dashboard."),
    ]),
    ("12. Dashboard and codebase", [
        ("sub", "Files in the corrected project"),
        ("code", "scraper.py          TOI archive collection\nbuild_dataset.py    raw metadata -> structured CSV\ntoi_analysis.py     cleaning, labels, aggregation\napp.py              Streamlit interface\nREADME.md           setup and resume wording"),
        ("sub", "Dashboard flow"),
        ("p", "Upload news.csv or news.xlsx, select keyword or optional BART classification, set the year range, inspect city coverage, inspect yearly coverage share, review classified records, and download the classified CSV."),
        ("sub", "Why keep a keyword baseline?"),
        ("p", "It makes the dashboard usable without downloading a large transformer model and gives an explainable comparison point. It is not a replacement for validated human annotation."),
        ("sub", "Deployment story"),
        ("p", "The local demo runs with Streamlit. For a production version, pin dependency versions, add a data registry, cache model inference, add authentication if data is private, and store model/version/threshold metadata with every output."),
    ]),
    ("13. Interview questions and answers", [
        ("sub", "Why did you choose TOI?"),
        ("p", "TOI has a large archive and location-oriented category structure, which makes it useful for studying changes in Indian media attention. I would describe it as one media source, not a complete representation of India."),
        ("sub", "Why zero-shot classification?"),
        ("p", "The corpus did not have detailed manually labelled topics. Zero-shot classification allowed rapid exploration with candidate labels. For a final research product, I would validate it or fine-tune a model on reviewed examples."),
        ("sub", "Why not call it crime prevalence?"),
        ("p", "News coverage is affected by editorial selection, major events, and publication volume. The correct outcome is media attention. Crime prevalence requires official incident data and population normalization."),
        ("sub", "What was the biggest bug?"),
        ("p", "The old filtering logic included Other inside the set of labels treated as criminal, so every classified headline could be retained. I fixed this with an explicit is_criminal flag and a separate subtype stage."),
        ("sub", "What is the current date limitation?"),
        ("p", "The available Excel file ends on 23 January 2011. I would not claim 2021-2024 results until those years are collected and quality-checked."),
    ]),
    ("14. Strong final answer for the interview", [
        ("callout", "My project was an end-to-end computational media-analysis system for Times of India news. I worked with archive URLs and structured headline data, extracted dates and city metadata, cleaned and deduplicated the corpus, and used zero-shot BART classification to separate criminal, political, and other coverage. I then classified criminal headlines into subtypes and aggregated the results by city and year. The dashboard visualized both counts and normalized coverage shares. During the audit I found that the original dataset currently covers 2001 to January 2011, not 2024, and that the old crime filter incorrectly retained Other headlines. I corrected those issues and interpret the output as TOI media attention rather than actual crime incidence."),
        ("sub", "Resume bullet"),
        ("p", "Built a reproducible NLP pipeline and Streamlit dashboard to analyze Times of India headline coverage by city, topic, crime subtype, and year; implemented scraping, schema validation, deduplication, confidence-aware zero-shot classification, normalized trend metrics, and downloadable outputs."),
        ("sub", "If asked what you would do next"),
        ("p", "Collect the missing years, create a manually labelled validation set, benchmark BART against a supervised model, normalize by population and total publication volume, compare with official crime statistics, and add topic modeling or sentiment analysis only after the data quality is established."),
    ]),
]


with PdfPages(OUT) as pdf:
    title_page(pdf)
    for idx, (title, blocks) in enumerate(pages, start=2):
        draw_page(pdf, title, blocks, idx)

print(OUT)

