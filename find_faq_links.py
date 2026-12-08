
import time
import requests
import pandas as pd

from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlsplit, unquote


INPUT_FILE = "german_page_urls.csv"

OLD_FAQ_URL = (
    "https://theros.de/pages/"
    "faq-viball-medizinische-liebeskugeln"
)

OUTPUT_FILE = "faq_link_occurrences.csv"
ERROR_FILE = "crawl_errors.csv"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; FAQLinkAudit/1.0)"
}

TIMEOUT = 20
REQUEST_DELAY = 0.3


def normalize_url(url):
    """Normalize a URL for comparison, ignoring query and fragment."""
    parsed = urlsplit(url)

    hostname = (parsed.hostname or "").lower()
    path = unquote(parsed.path).rstrip("/").lower()

    return hostname, path


OLD_FAQ_HOST, OLD_FAQ_PATH = normalize_url(OLD_FAQ_URL)


def is_old_faq_link(href, page_url):
    """Check whether a link points to the old German FAQ."""
    if not href:
        return False

    destination = urljoin(page_url, href)
    host, path = normalize_url(destination)

    return (
        host in {"theros.de", "www.theros.de"}
        and path == OLD_FAQ_PATH
    )


def get_context(link):
    """Extract the text surrounding a link."""
    # Prefer a paragraph or list item as context
    container = link.find_parent(["p", "li", "blockquote"])

    # Otherwise, use the nearest div
    if container is None:
        container = link.find_parent("div")

    if container is None:
        container = link.parent

    return container.get_text(" ", strip=True) if container else ""


def get_nearest_heading(link):
    """Find the closest preceding H1, H2, or H3 heading."""
    heading = link.find_previous(["h1", "h2", "h3"])

    return heading.get_text(" ", strip=True) if heading else ""


def get_page_location(link):
    """Identify whether a link is inside navigation, header, or footer."""
    for parent in [link] + list(link.parents):
        if getattr(parent, "name", None) in {"nav", "header", "footer"}:
            return parent.name

    return "content_or_other"


def extract_faq_links(soup, page_url, final_url):
    """Extract every occurrence of the old FAQ link from one page."""
    occurrences = []

    for link in soup.find_all("a", href=True):
        href = link["href"]

        if not is_old_faq_link(href, final_url):
            continue

        anchor_text = link.get_text(" ", strip=True)

        # Some links may contain an image instead of text
        if not anchor_text:
            anchor_text = (
                link.get("aria-label")
                or link.get("title")
                or ""
            )

        occurrences.append({
            "source_url": page_url,
            "final_page_url": final_url,
            "old_link": urljoin(final_url, href),
            "anchor_text": anchor_text,
            "context": get_context(link),
            "nearest_heading": get_nearest_heading(link),
            "page_location": get_page_location(link),
            "parent_tag": link.parent.name if link.parent else "",
            "parent_classes": " ".join(
                link.parent.get("class", [])
            ) if link.parent else "",
        })

    return occurrences


def main():
    pages = pd.read_csv(INPUT_FILE)

    session = requests.Session()
    session.headers.update(HEADERS)

    all_occurrences = []
    errors = []

    total = len(pages)

    for index, row in pages.iterrows():
        page_url = row["url"]
        category = row["category"]

        print(f"[{index + 1}/{total}] {page_url}")

        try:
            response = session.get(
                page_url,
                timeout=TIMEOUT,
                allow_redirects=True
            )

            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            occurrences = extract_faq_links(
                soup,
                page_url,
                response.url
            )

            for occurrence_number, occurrence in enumerate(
                occurrences, start=1
            ):
                occurrence["category"] = category
                occurrence["occurrence_number"] = occurrence_number

                all_occurrences.append(occurrence)

            if occurrences:
                print(f"    Found {len(occurrences)} FAQ link(s)")

        except requests.RequestException as error:
            errors.append({
                "source_url": page_url,
                "category": category,
                "error": str(error)
            })

            print(f"    ERROR: {error}")

        time.sleep(REQUEST_DELAY)

    # Save all FAQ link occurrences
    columns = [
        "category",
        "source_url",
        "final_page_url",
        "occurrence_number",
        "old_link",
        "anchor_text",
        "context",
        "nearest_heading",
        "page_location",
        "parent_tag",
        "parent_classes",
    ]

    df = pd.DataFrame(all_occurrences, columns=columns)
    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")

    error_df = pd.DataFrame(
        errors,
        columns=["source_url", "category", "error"]
    )
    error_df.to_csv(ERROR_FILE, index=False, encoding="utf-8-sig")

    print("\n========== SUMMARY ==========")
    print("Pages processed:", total)
    print("FAQ link occurrences:", len(df))
    print("Pages with errors:", len(errors))
    print("Saved:", OUTPUT_FILE)
    print("Saved:", ERROR_FILE)

    if not df.empty:
        print("\nOccurrences by category:")
        print(df["category"].value_counts())


if __name__ == "__main__":
    main()
