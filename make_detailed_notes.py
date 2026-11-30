from __future__ import annotations

from pathlib import Path
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages


OUT = Path("output/pdf/toi_news_detailed_interview_notes.pdf")
OUT.parent.mkdir(parents=True, exist_ok=True)

NAVY = "#123B5D"
TEAL = "#0E7490"
INK = "#17202A"
MUTED = "#607080"
PALE = "#EEF5F8"
CODE_BG = "#F5F7F9"
LINE = "#D7E1E8"


def wrap_lines(text, width=100):
    return textwrap.wrap(text, width=width, break_long_words=False, break_on_hyphens=False) or [""]


def header(ax, page_no, title):
    ax.text(0.065, 0.965, "TOI NEWS TRENDS | DETAILED INTERVIEW NOTES", fontsize=7.5, color=TEAL, weight="bold", va="top")
    ax.text(0.935, 0.965, f"{page_no:02d}", fontsize=8, color=MUTED, ha="right", va="top")
    ax.plot([0.065, 0.935], [0.947, 0.947], color=LINE, lw=0.8)
    ax.text(0.065, 0.915, title, fontsize=16, color=NAVY, weight="bold", va="top")


def draw_page(pdf, page_no, title, sections):
    fig = plt.figure(figsize=(8.5, 11), facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    header(ax, page_no, title)
    y = 0.875

    def need(amount):
        return y - amount > 0.105

    def advance(amount):
        nonlocal y
        y -= amount

    for section in sections:
        kind = section[0]
        if kind == "h":
            advance(0.018)
            ax.text(0.065, y, section[1], fontsize=10.5, color=TEAL, weight="bold", va="top")
            advance(0.028)
        elif kind == "p":
            lines = wrap_lines(section[1])
            ax.text(0.065, y, "\n".join(lines), fontsize=8.8, color=INK, va="top", linespacing=1.35)
            advance(0.018 * len(lines) + 0.014)
        elif kind == "bullet":
            lines = wrap_lines(section[1], 92)
            ax.text(0.082, y, "- " + lines[0] + ("\n" + "\n".join("  " + x for x in lines[1:]) if len(lines) > 1 else ""), fontsize=8.6, color=INK, va="top", linespacing=1.3)
            advance(0.017 * len(lines) + 0.012)
        elif kind == "code":
            lines = wrap_lines(section[1], 92)
            h = 0.017 * len(lines) + 0.022
            ax.add_patch(plt.Rectangle((0.065, y-h+0.005), 0.87, h, color=CODE_BG, ec=LINE, lw=0.6))
            ax.text(0.08, y-0.010, "\n".join(lines), family="DejaVu Sans Mono", fontsize=7.25, color=INK, va="top", linespacing=1.25)
            advance(h + 0.012)
        elif kind == "callout":
            lines = wrap_lines(section[1], 90)
            h = 0.0175 * len(lines) + 0.030
            ax.add_patch(plt.Rectangle((0.065, y-h+0.006), 0.87, h, color=PALE, ec="none"))
            ax.text(0.082, y-0.012, "\n".join(lines), fontsize=8.7, color=NAVY, va="top", linespacing=1.35)
            advance(h + 0.015)
        elif kind == "table":
            rows = section[1]
            row_h = 0.027
            x0, x1, x2 = 0.065, 0.31, 0.935
            h = row_h * len(rows)
            ax.add_patch(plt.Rectangle((x0, y-h+0.006), x2-x0, h, color="white", ec=LINE, lw=0.6))
            for i, row in enumerate(rows):
                yy = y - i*row_h - 0.019
                if i == 0:
                    ax.add_patch(plt.Rectangle((x0, y-(i+1)*row_h+0.006), x2-x0, row_h, color=PALE, ec="none"))
                ax.text(x0+0.012, yy, row[0], fontsize=7.6, color=NAVY if i == 0 else INK, weight="bold" if i == 0 else "normal", va="center")
                ax.text(x1+0.012, yy, row[1], fontsize=7.6, color=NAVY if i == 0 else INK, weight="bold" if i == 0 else "normal", va="center")
            ax.plot([x1, x1], [y-h+0.006, y+0.006], color=LINE, lw=0.5)
            advance(h + 0.016)
        if y < 0.11:
            break
    ax.text(0.065, 0.055, "Interview notes | Be precise: the project measures TOI coverage, not crime incidence", fontsize=7, color=MUTED)
    pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)


def cover(pdf):
    fig = plt.figure(figsize=(8.5, 11), facecolor="#F5F9FB")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    ax.add_patch(plt.Rectangle((0, 0.60), 1, 0.40, color=NAVY))
    ax.text(0.08, 0.88, "TOI NEWS TRENDS", fontsize=12, color="#A7F3D0", weight="bold")
    ax.text(0.08, 0.76, "Detailed Interview\nNotes", fontsize=31, color="white", weight="bold", linespacing=1.08)
    ax.text(0.08, 0.65, "A to Z understanding of the data, NLP, modeling, and analysis pipeline", fontsize=11.5, color="#D9EAF5")
    ax.text(0.08, 0.51, "Use this order when explaining the project", fontsize=14, color=TEAL, weight="bold")
    items = [
        "Problem and research question",
        "TOI archive collection and metadata",
        "Dataset construction and cleaning",
        "BART zero-shot classification",
        "Crime sub-classification",
        "City/year aggregation and plots",
        "Validation, bugs, limitations, and next steps",
    ]
    y = 0.465
    for item in items:
        ax.text(0.10, y, "- " + item, fontsize=10.5, color=INK)
        y -= 0.035
    ax.text(0.08, 0.12, "Current data reality", fontsize=12, color=TEAL, weight="bold")
    ax.text(0.08, 0.08, "news.xlsx: 1,048,575 rows; dates 2001-01-02 to 2011-01-23.\nIt does not currently contain 2021-2024 data.", fontsize=10.5, color=INK, linespacing=1.45)
    pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)


PAGES = [
    ("1. The 60-second project explanation", [
        ("callout", "My project analyzes Times of India news coverage to understand which topics received attention across Indian cities and over time. The pipeline starts with TOI archive URLs or a structured headline file, extracts dates and location metadata, cleans the corpus, classifies headlines into criminal, political, or other categories using zero-shot NLP, and then sub-classifies criminal headlines into types such as homicide, rape, robbery, and cybercrime. Finally, it aggregates the results by city and year and presents them in charts and a Streamlit dashboard."),
        ("h", "What is the unit of analysis?"),
        ("p", "The primary unit is one published TOI headline/article record. Counts therefore represent media items. They do not represent unique incidents, victims, FIRs, or actual crime prevalence."),
        ("h", "One sentence to remember"),
        ("callout", "This is a longitudinal computational media-analysis project: it studies how TOI coverage changes, using NLP to convert headlines into structured topics."),
        ("h", "What makes the project technically interesting?"),
        ("bullet", "It combines web scraping, semi-structured metadata extraction, data cleaning, zero-shot NLP, hierarchical classification, time aggregation, and an interactive interface."),
        ("bullet", "It uses a large unlabelled archive, so the modeling challenge is creating useful labels without an existing supervised training set."),
    ]),
    ("2. Research objective and scope", [
        ("h", "Original research question"),
        ("p", "What topics trended in Indian media, how did city-level news attention differ, and how did the visibility of crime and other topics change over time?"),
        ("h", "Operational questions"),
        ("bullet", "Which city categories have the most TOI coverage?"),
        ("bullet", "What share of city headlines are criminal, political, or other?"),
        ("bullet", "Which crime subtypes receive the most media attention?"),
        ("bullet", "Does the composition of coverage change by year?"),
        ("h", "Scope distinction"),
        ("table", [("Intended scope", "Actual evidence currently available"), ("2001-2024 media trends", "news.xlsx ends on 23 January 2011"), ("All Indian society", "One media source: TOI"), ("Crime prevalence", "Media coverage of crime headlines"), ("All articles and comments", "Comments were attempted but not reliably collected")]),
        ("callout", "In an interview, do not claim 2021-2024 results until the missing years are collected and checked."),
    ]),
    ("3. Where the two notebooks fit", [
        ("h", "Scraping notebook"),
        ("p", "Copy_of_TOI_Website_Scrap.ipynb is the collection prototype. It visits archive pages, finds article URLs, downloads pages, extracts content and metadata, stores HTML/text/JSON, filters genres, and attempts Selenium-based comment extraction."),
        ("h", "Analysis notebook"),
        ("p", "FINAL_4_News_Headlines.ipynb is the analysis prototype. It loads news.xlsx, counts categories, filters city categories, tries word clouds, applies zero-shot classification, creates crime labels, and plots city/year trends."),
        ("h", "Missing connection"),
        ("p", "The notebooks do not document a complete step that converts the scraper's folders into news.xlsx. Therefore, the exact provenance of the Excel file must be stated carefully."),
        ("code", "scraped folders -> metadata extraction -> structured CSV/XLSX -> analysis notebook"),
        ("h", "Corrected codebase mapping"),
        ("table", [("File", "Responsibility"), ("scraper.py", "TOI archive and article collection"), ("build_dataset.py", "metadata.json files to analysis CSV"), ("toi_analysis.py", "cleaning, classification, aggregation"), ("app.py", "Streamlit dashboard"), ("README.md", "setup, interpretation, resume wording")]),
    ]),
    ("4. TOI archive scraping: step by step", [
        ("h", "Step 1: construct the archive URL"),
        ("p", "The archive URL contains year, month, day, and a TOI-specific starttime. The notebook first tried an ordinal offset and later used a known reference date, 1 June 2013 with starttime 41426, then added the day difference."),
        ("code", "starttime(day) = 41426 + days_between(day, 2013-06-01)"),
        ("h", "Step 2: request the archive page"),
        ("p", "requests.get downloads the page. raise_for_status catches HTTP failures. BeautifulSoup parses the returned HTML."),
        ("h", "Step 3: find article links"),
        ("p", "The scraper scans anchor tags and keeps URLs containing /articleshow/. A set removes duplicate links. urljoin correctly handles both absolute and relative href values."),
        ("h", "Step 4: fetch the article page"),
        ("p", "The article page is parsed for the headline, article body, author, and URL-derived genre. The full HTML is retained for auditability."),
        ("h", "Step 5: be polite and fault tolerant"),
        ("bullet", "Random delay between requests reduces request pressure."),
        ("bullet", "One failed article is logged and skipped rather than stopping the full date range."),
        ("bullet", "A User-Agent identifies the research scraper."),
    ]),
    ("5. Folder structure and data lineage", [
        ("h", "Why store raw HTML?"),
        ("p", "HTML is the source record. If the parser later misses an author or headline, the article can be re-parsed without downloading it again. This is an audit and reproducibility feature."),
        ("code", "data/raw/2013/06/22/136263617/\n    article.html\n    article.txt\n    metadata.json"),
        ("h", "Metadata fields"),
        ("table", [("Field", "Purpose"), ("url", "Trace the record to the source"), ("publish_date", "Time analysis"), ("headline_category", "Section or city grouping"), ("headline_text", "NLP input"), ("author", "Optional descriptive metadata"), ("source_path", "Local lineage"), ("article_text", "Optional richer NLP input")]),
        ("h", "Genre filter"),
        ("p", "The scraper attempted to keep city, India, and education sections. This was intended to reduce irrelevant sections and focus on local, national, and education-related social coverage."),
        ("callout", "A URL section is an editorial classification, not guaranteed proof that the event occurred in that city. Describe the result as city-level TOI coverage."),
    ]),
    ("6. The available news.xlsx file", [
        ("h", "Observed file facts"),
        ("table", [("Property", "Value"), ("Rows", "1,048,575"), ("Columns", "publish_date, headline_category, headline_text"), ("Unique categories", "349"), ("Missing values", "0 in the three columns"), ("Duplicate rows", "10,126"), ("Minimum date", "2001-01-02"), ("Maximum date", "2011-01-23")]),
        ("h", "Why the row count matters"),
        ("p", "1,048,575 is Excel's maximum number of data rows when the header occupies the first row. This strongly suggests that the file may be truncated, although that must be verified against the original source or collection process."),
        ("h", "Largest categories"),
        ("table", [("Category", "Articles"), ("india", "142,525"), ("unknown", "134,525"), ("business.india-business", "49,712"), ("city.delhi", "45,865"), ("city.mumbai", "41,974"), ("city.bengaluru", "40,305")]),
        ("callout", "This dataset can support a 2001 to early-2011 study. It cannot support a 2021 to 2024 comparison without additional data."),
    ]),
    ("7. Data cleaning and validation", [
        ("h", "Required checks"),
        ("bullet", "Validate that publish_date, headline_category, and headline_text exist."),
        ("bullet", "Parse YYYYMMDD dates and report invalid rows."),
        ("bullet", "Trim whitespace and normalize missing category values."),
        ("bullet", "Remove empty headlines."),
        ("bullet", "Deduplicate using date, category, and headline text."),
        ("bullet", "Record row counts before and after every filter."),
        ("h", "Why deduplicate?"),
        ("p", "If the same headline appears more than once, a topic count can be inflated. Deduplication protects against repeated archive links, duplicates across editions, or repeated dataset rows."),
        ("h", "Date parsing"),
        ("code", "publish_date = 20010528\ndate = 2001-05-28\nyear = 2001, month = 05, day = 28"),
        ("h", "Quality report to show in an interview"),
        ("p", "I would report input rows, invalid dates, empty headlines, duplicates removed, final rows, minimum date, maximum date, number of categories, and number of city rows."),
    ]),
    ("8. City dataset creation", [
        ("h", "How the city field is created"),
        ("p", "The original Excel file uses categories such as city.delhi. The pipeline checks whether headline_category starts with city., marks it as city news, removes the city. prefix, and converts the name into a consistent display value."),
        ("code", "headline_category = city.delhi\nis_city_news = True\ncity = Delhi"),
        ("h", "Why filter city news?"),
        ("p", "The research is interested in local urban issues. Existing TOI city sections are a practical way to create a geographic subset without trying to infer location from every headline."),
        ("h", "Known city counts from the file"),
        ("table", [("City category", "Rows"), ("city.delhi", "45,865"), ("city.mumbai", "41,974"), ("city.bengaluru", "40,305"), ("city.lucknow", "35,050"), ("city.hyderabad", "34,835"), ("city.chandigarh", "34,432"), ("city.ahmedabad", "33,816")]),
        ("h", "Sampling choice"),
        ("p", "The notebook selected the top five cities by article volume to reduce computation. This is a convenience sample, not a representative sample of Indian cities."),
    ]),
    ("9. BART and zero-shot classification", [
        ("h", "What is BART?"),
        ("p", "BART is a transformer encoder-decoder model from Facebook AI Research. The notebook uses facebook/bart-large-mnli, a version associated with natural-language inference. In zero-shot classification, the headline is compared with candidate label hypotheses."),
        ("h", "What is zero-shot classification?"),
        ("p", "Instead of training a classifier on your own labelled TOI examples, you provide labels at prediction time. The model scores how compatible the text is with each label and returns the highest-scoring label."),
        ("code", "headline = 'Police arrest suspect after bank robbery'\ncandidate_labels = ['criminal', 'political', 'other']\noutput = highest_scoring_label + confidence_score"),
        ("h", "Why use it here?"),
        ("bullet", "The original corpus did not have detailed human topic labels."),
        ("bullet", "Manual labeling over a million headlines would be expensive."),
        ("bullet", "It is useful for rapid exploratory analysis and hypothesis generation."),
        ("h", "What is the weakness?"),
        ("p", "Zero-shot performance depends on label wording, headline ambiguity, domain shift, and model confidence. It should not be treated as ground truth without validation."),
    ]),
    ("10. Broad classification design", [
        ("h", "The first classifier"),
        ("code", "candidate_labels = ['criminal', 'political', 'other']"),
        ("p", "Each city headline receives one broad label. The results can be grouped by headline_category and classification to produce stacked bar charts for cities."),
        ("h", "Why broad classification first?"),
        ("p", "It creates a hierarchical workflow. First identify the relevant broad class; then spend the more detailed modeling effort only on criminal headlines."),
        ("h", "Confidence-aware output"),
        ("table", [("Output", "Meaning"), ("classification", "Top candidate label"), ("score", "Model confidence-like score"), ("is_criminal", "classification equals criminal and passes threshold"), ("model_version", "Which model produced it"), ("label_set", "Which labels were supplied")]),
        ("h", "Threshold"),
        ("p", "A robust implementation can keep a criminal prediction only when its score exceeds a threshold selected on a manually reviewed validation sample. The threshold should not be chosen arbitrarily."),
    ]),
    ("11. Crime sub-classification", [
        ("h", "Hierarchical classification"),
        ("code", "All city headlines\n    -> criminal / other\n        -> Murder/Homicide, Rape, Robbery, Cyber Crime, ..."),
        ("h", "Candidate crime labels"),
        ("p", "Murder/Homicide, Kidnapping, Rape, Domestic Violence, Acid Attack, Robbery, Burglary, Drug Trafficking, Cyber Crime, Human Trafficking, Organized Crime, Fraud, and Other."),
        ("h", "Why not classify everything directly into crime types?"),
        ("p", "A headline about a political meeting should not be forced into a crime subtype. The broad filter protects the detailed classifier from unrelated content and makes the analysis easier to explain."),
        ("h", "One-label versus multi-label"),
        ("p", "The notebook assigns one top label. Real headlines can mention multiple crimes, such as kidnapping and murder. A production version should decide whether the research needs single-label priority or multi-label tagging and document that choice."),
        ("callout", "The old notebook bug: candidate_labels included Other, and the code retained every row whose output was in candidate_labels. The corrected logic uses is_criminal = crime_label != Other and keeps the broad stage separate."),
    ]),
    ("12. City and year trend analysis", [
        ("h", "Year extraction"),
        ("code", "publish_date // 10000 -> year\n20010528 // 10000 -> 2001"),
        ("h", "City-level questions"),
        ("bullet", "Which cities have the most total coverage?"),
        ("bullet", "Within each city, what share is criminal, political, or other?"),
        ("bullet", "Among criminal headlines, which subtypes are most visible?"),
        ("h", "Year-level questions"),
        ("bullet", "Does the share of crime-related city coverage rise or fall?"),
        ("bullet", "Do different crime subtypes show different trajectories?"),
        ("bullet", "Are apparent changes caused by raw publishing volume or by composition?"),
        ("h", "Normalized metric"),
        ("code", "crime_coverage_share(year) =\n    criminal_city_headlines(year) / all_city_headlines(year) * 100"),
        ("p", "Use raw counts for workload and visibility, but use shares for comparing years with different total publication volume."),
    ]),
    ("13. Visualization choices", [
        ("h", "Charts and their purpose"),
        ("table", [("Chart", "Question it answers"), ("Bar chart", "Which cities or crime types have more items?"), ("Stacked bar", "How is each city's coverage composed?"), ("Line chart", "How does a category change over years?"), ("Pie chart", "What is the composition at one point or subset?"), ("Small multiples", "How does each crime subtype trend separately?")]),
        ("h", "Chart rules"),
        ("bullet", "Always show the date range and number of records."),
        ("bullet", "Do not compare raw city counts without noting unequal article volume."),
        ("bullet", "Use consistent colors for labels across all charts."),
        ("bullet", "Do not show a pie chart with many tiny categories; group rare categories or use a bar chart."),
        ("bullet", "Label the y-axis as headlines or coverage, not crimes, unless external incident data is used."),
        ("callout", "Correct chart title: 'TOI crime-related headline coverage by year'. Incorrect chart title: 'Crime rate by year'."),
    ]),
    ("14. Validation: the part missing from the old work", [
        ("h", "Create a gold sample"),
        ("p", "Randomly sample headlines across cities and years. A human labels each one using written definitions. If possible, use two annotators and measure agreement."),
        ("h", "Confusion matrix"),
        ("p", "Compare human labels with model labels. The matrix shows whether criminal headlines are being missed or ordinary headlines are being incorrectly classified as criminal."),
        ("code", "precision = true_positives / (true_positives + false_positives)\nrecall = true_positives / (true_positives + false_negatives)\nF1 = 2 * precision * recall / (precision + recall)"),
        ("h", "Which metric matters?"),
        ("p", "If the goal is a high-confidence criminal corpus, precision matters because false positives contaminate the crime dataset. If the goal is to find almost every criminal headline, recall matters. F1 balances both."),
        ("h", "Error analysis"),
        ("p", "Read false positives and false negatives. Look for ambiguous words, political violence, court reporting, crime metaphors, missing context, and city names that are not event locations."),
        ("callout", "Interview answer: I would not present zero-shot labels as ground truth. I would validate a stratified sample, report precision/recall/F1, inspect errors, and tune labels or thresholds."),
    ]),
    ("15. Bugs and discrepancies you must know", [
        ("h", "1. Dataset coverage mismatch"),
        ("p", "The project was described as 2001-2024, but news.xlsx ends in January 2011. The missing years must be collected or obtained before making a 2024 claim."),
        ("h", "2. Criminal filter bug"),
        ("p", "The old code included Other in the candidate labels used to retain criminal_cases. This means a city dataset could be reported as entirely criminal. The fix is an explicit binary criminal decision followed by subtype assignment."),
        ("h", "3. Invalid Llama zero-shot setup"),
        ("p", "The Llama pipeline emitted warnings about an uninitialized classification layer and missing entailment mapping. Those outputs were not reliable zero-shot results."),
        ("h", "4. Subcategory labels not passed consistently"),
        ("p", "The crime subcategory function defined labels but did not consistently pass candidate_labels to the pipeline. The corrected implementation must pass the exact label set used for interpretation."),
        ("h", "5. Notebook state and paths"),
        ("p", "Google Drive paths changed between cells, variables were reused, and some cells relied on earlier execution order. The refactored project uses local file upload and separate modules."),
        ("h", "6. No deduplication or validation"),
        ("p", "The original analysis did not clearly remove duplicates, check dates, or evaluate model accuracy. These are now explicit pipeline stages."),
    ]),
    ("16. What the project results mean", [
        ("h", "Valid conclusions"),
        ("bullet", "TOI has 349 headline categories in the available file."),
        ("bullet", "City categories have unequal volumes, with Delhi, Mumbai, and Bengaluru among the largest."),
        ("bullet", "The pipeline can create structured city/topic/year coverage tables."),
        ("bullet", "The charts can reveal changes in TOI attention across the observed years."),
        ("h", "Invalid overclaims"),
        ("bullet", "Crime increased in India because criminal headlines increased."),
        ("bullet", "Delhi is more dangerous than Mumbai because Delhi has more headlines."),
        ("bullet", "The model discovered the true social priorities of India."),
        ("bullet", "The project covers 2021-2024 using the current Excel file."),
        ("h", "Best interpretation"),
        ("callout", "The output is a measurement of TOI editorial attention. It can generate hypotheses about social change, but it does not prove social change without external validation."),
    ]),
    ("17. The corrected software design", [
        ("h", "Module responsibilities"),
        ("table", [("Module", "What it does"), ("scraper.py", "Fetches permitted archive/article pages and saves raw evidence"), ("build_dataset.py", "Reads metadata.json recursively and writes a flat dataset"), ("toi_analysis.py", "Loads, validates, cleans, classifies, and aggregates"), ("app.py", "Uploads data and displays interactive results")]),
        ("h", "Default and optional modeling"),
        ("p", "The dashboard has an explainable keyword baseline so it works without a large model. BART is optional and should be used after installing transformers and torch. Both methods retain a method field so results are not silently mixed."),
        ("h", "Why this is better than the notebook"),
        ("bullet", "No Google Drive paths or hidden execution order."),
        ("bullet", "One schema and explicit validation."),
        ("bullet", "Duplicate removal and date-range reporting."),
        ("bullet", "Separate broad crime detection from crime subtype classification."),
        ("bullet", "Downloadable classified output."),
        ("bullet", "Coverage-share metric alongside raw counts."),
    ]),
    ("18. Mock interview: technical questions", [
        ("h", "Why did you use BeautifulSoup?"),
        ("p", "The archive and article pages are HTML. BeautifulSoup is lightweight and suitable for extracting links and static page fields. Selenium was only needed for dynamically loaded comments."),
        ("h", "Why did you save HTML?"),
        ("p", "To preserve provenance and allow parser improvements without re-requesting the website."),
        ("h", "Why use a Hugging Face Dataset?"),
        ("p", "It supports batch mapping and integrates with transformer pipelines for large-scale inference."),
        ("h", "What is the difference between zero-shot and supervised classification?"),
        ("p", "Zero-shot uses supplied labels without task-specific training. Supervised classification learns from labelled examples and can be evaluated directly on held-out data."),
        ("h", "Why did you not fine-tune BART?"),
        ("p", "The original project did not have a human-labelled training set. Fine-tuning would be the next step after creating and validating one."),
        ("h", "How would you scale inference?"),
        ("p", "Use GPU batching, cache predictions, process only new rows, store model/version metadata, and avoid reclassifying unchanged headlines."),
    ]),
    ("19. Mock interview: research questions", [
        ("h", "Can media coverage represent society?"),
        ("p", "It can represent one window into public discourse and editorial priorities, but it is not a direct sample of society. Selection bias and newsroom priorities must be acknowledged."),
        ("h", "How would you compare cities fairly?"),
        ("p", "Use coverage shares, report total sample sizes, consider population or number of editions where appropriate, and avoid ranking cities by raw article counts alone."),
        ("h", "What external data would you add?"),
        ("p", "Official crime statistics, population estimates, internet adoption, newspaper circulation, major-event calendars, and the number of TOI articles published by year."),
        ("h", "What is a confounder?"),
        ("p", "A factor that affects both the observed coverage and the interpretation. For example, digital expansion may increase article volume and make later years look more news-heavy even if the underlying topic rate is unchanged."),
        ("h", "What is the biggest limitation?"),
        ("p", "The labels are model-generated and the current data is incomplete for the claimed 2001-2024 period. Therefore the study is exploratory until coverage and validation are improved."),
    ]),
    ("20. Mock interview: behavioral and ownership questions", [
        ("h", "What did you personally learn?"),
        ("p", "I learned that an end-to-end data product is more than a model. Source lineage, schema checks, deduplication, validation, interpretation, and reproducibility are just as important as the classifier."),
        ("h", "What would you improve first?"),
        ("p", "First I would obtain the missing years and build a stratified human-labelled validation set. Without reliable date coverage and labels, more sophisticated modeling would not solve the core problem."),
        ("h", "Tell me about a mistake you found."),
        ("p", "The old crime filter treated every candidate label, including Other, as a criminal case. I found that the reported criminal count exactly matched the full city row count, traced the logic, and separated broad detection from subtype assignment."),
        ("h", "How did you make it reproducible?"),
        ("p", "I separated scraping, dataset construction, analysis, and interface code; defined a required schema; preserved source files; recorded cleaning operations; and removed hidden notebook-state dependencies."),
    ]),
    ("21. Resume and portfolio wording", [
        ("h", "Resume bullet - concise"),
        ("callout", "Built a reproducible NLP pipeline and Streamlit dashboard to analyze Times of India headline coverage by city, topic, crime subtype, and year; implemented scraping, schema validation, deduplication, confidence-aware zero-shot classification, normalized trend metrics, and downloadable outputs."),
        ("h", "Resume bullet - more technical"),
        ("p", "Developed a Python data pipeline using Requests, BeautifulSoup, Pandas, Hugging Face Transformers, and Streamlit to collect and classify TOI headlines; engineered city/year aggregation, hierarchical crime labeling, coverage-share metrics, and data-quality checks."),
        ("h", "Portfolio project description"),
        ("p", "An exploratory media-analysis system that converts TOI archive records into a city- and year-indexed topic corpus. It demonstrates web scraping, metadata extraction, NLP classification, model validation planning, visualization, and responsible interpretation of media data."),
        ("h", "Do not write"),
        ("bullet", "Predicted crime rates in India."),
        ("bullet", "Analyzed 2001-2024 data, unless the missing years are actually added."),
        ("bullet", "Achieved high classification accuracy, unless evaluated and reported."),
    ]),
    ("22. Final cheat sheet", [
        ("h", "Say these five things clearly"),
        ("bullet", "The project measures TOI media coverage, not actual crime incidence."),
        ("bullet", "The pipeline is hierarchical: broad classification first, crime subtype second."),
        ("bullet", "BART is zero-shot and must be validated with a human-labelled sample."),
        ("bullet", "The current news.xlsx ends on 23 January 2011, so 2021-2024 is not yet supported."),
        ("bullet", "The biggest old bug was treating Other as a criminal case; the corrected code separates the decisions."),
        ("h", "Final 30-second answer"),
        ("callout", "I built an end-to-end TOI media-analysis pipeline. It collects or loads dated headlines, extracts city metadata, cleans and deduplicates the records, uses zero-shot BART to classify broad topics, sub-classifies criminal headlines, and aggregates coverage by city and year. The dashboard shows raw counts and normalized coverage shares. I also audited the original prototype, found that the available Excel file only covers 2001 to early 2011 and that the old crime filter included Other, and corrected the design so the results are reproducible and interpreted as media attention rather than crime prevalence."),
        ("h", "Next implementation step"),
        ("p", "Collect and merge 2011-2024 data, validate labels on a stratified sample, and compare media trends with official statistics before making claims about social change."),
    ]),
]


with PdfPages(OUT) as pdf:
    cover(pdf)
    for page_no, (title, sections) in enumerate(PAGES, start=2):
        draw_page(pdf, page_no, title, sections)

print(OUT)

