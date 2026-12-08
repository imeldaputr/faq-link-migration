import time
import requests
import pandas as pd

from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlsplit, unquote


PAGES_FILE = "german_page_urls.csv"
CANDIDATES_FILE = "faq_link_candidates.csv"
OUTPUT_FILE = "faq_review_occurrences.csv"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; FAQLinkAudit/1.0)"
}

TIMEOUT = 20
REQUEST_DELAY = 0.2


def normalize_url(url):
    """Return hostname and path, ignoring query and fragment."""
    parsed = urlsplit(url)

    hostname = (parsed.hostname or "").lower()
    path = unquote(parsed.path).rstrip("/").lower()

    return hostname, path


def get_context(link):
    """Extract text surrounding the link."""
    container = link.find_parent(["p", "li", "blockquote"])

    if container is None:
        container = link.find_parent("div")

    if container is None:
        container = link.parent

    return container.get_text(" ", strip=True) if container else ""


def get_nearest_heading(link):
    heading = link.find_previous(["h1", "h2", "h3"])

    return heading.get_text(" ", strip=True) if heading else ""


def get_page_location(link):
    for parent in [link] + list(link.parents):
        if getattr(parent, "name", None) in {
            "nav", "header", "footer"
        }:
            return parent.name

    return "content_or_other"


def main():
    pages = pd.read_csv(PAGES_FILE)
    candidates = pd.read_csv(CANDIDATES_FILE)

    # Get all URL paths already confirmed to lead to the old FAQ.
    faq_candidates = candidates[
        candidates["points_to_old_faq"] == True
    ]

    candidate_paths = {
        normalize_url(url)
        for url in faq_candidates["original_link"].dropna()
    }

    session = requests.Session()
    session.headers.update(HEADERS)

    all_occurrences = []

    for index, row in pages.iterrows():
        page_url = row["url"]

        print(f"[{index + 1}/{len(pages)}] {page_url}")

        try:
            response = session.get(
                page_url,
                timeout=TIMEOUT,
                allow_redirects=True
            )
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            for link in soup.find_all("a", href=True):
                href = link["href"].strip()
                destination = urljoin(response.url, href)

                if normalize_url(destination) not in candidate_paths:
                    continue

                anchor_text = link.get_text(" ", strip=True)

                if not anchor_text:
                    anchor_text = (
                        link.get("aria-label")
                        or link.get("title")
                        or ""
                    )

                all_occurrences.append({
                    "source_url": page_url,
                    "original_link": destination,
                    "anchor_text": anchor_text,
                    "context": get_context(link),
                    "nearest_heading": get_nearest_heading(link),
                    "page_location": get_page_location(link),
                    "parent_tag": (
                        link.parent.name if link.parent else ""
                    ),
                    "parent_classes": " ".join(
                        link.parent.get("class", [])
                    ) if link.parent else "",
                })

        except requests.RequestException as error:
            print("    ERROR:", error)

        time.sleep(REQUEST_DELAY)

    df = pd.DataFrame(all_occurrences)

    df.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    print("\n========== SUMMARY ==========")
    print("Total FAQ link occurrences:", len(df))

    if not df.empty:
        print("\nBy page location:")
        print(df["page_location"].value_counts())

        print("\nBy source category:")
        print(df["source_url"].str.extract(
            r"theros\.de/([^/]+)"
        )[0].value_counts())

    print("\nSaved:", OUTPUT_FILE)


if __name__ == "__main__":
    main()