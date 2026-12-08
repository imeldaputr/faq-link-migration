import time
import requests
import pandas as pd

from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlsplit, unquote


INPUT_FILE = "german_page_urls.csv"
OUTPUT_FILE = "faq_link_candidates.csv"

OLD_FAQ_PATH = "/pages/faq-viball-medizinische-liebeskugeln"

KEYWORDS = [
    "faq",
    "viball",
    "liebeskugel",
    "kugel",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; FAQLinkAudit/1.0)"
}

TIMEOUT = 20
REQUEST_DELAY = 0.2


def normalize_path(url):
    return unquote(urlsplit(url).path).rstrip("/").lower()


def is_theros_url(url):
    host = (urlsplit(url).hostname or "").lower()
    return host in {"theros.de", "www.theros.de"}


def contains_keyword(text):
    text = (text or "").lower()
    return any(keyword in text for keyword in KEYWORDS)


def main():
    pages = pd.read_csv(INPUT_FILE)

    session = requests.Session()
    session.headers.update(HEADERS)

    candidates = []
    checked_urls = {}

    for index, row in pages.iterrows():
        page_url = row["url"]

        print(f"[{index + 1}/{len(pages)}] {page_url}")

        try:
            response = session.get(page_url, timeout=TIMEOUT)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            for link in soup.find_all("a", href=True):
                href = link["href"].strip()
                destination = urljoin(response.url, href)

                anchor_text = link.get_text(" ", strip=True)

                # Only inspect internal Theros links
                if not is_theros_url(destination):
                    continue

                # Find links with relevant URL keywords
                if not contains_keyword(destination):
                    continue

                # Follow each unique candidate URL only once
                if destination not in checked_urls:
                    try:
                        target_response = session.get(
                            destination,
                            timeout=TIMEOUT,
                            allow_redirects=True
                        )

                        checked_urls[destination] = {
                            "final_url": target_response.url,
                            "status_code": target_response.status_code,
                            "error": "",
                        }

                    except requests.RequestException as error:
                        checked_urls[destination] = {
                            "final_url": "",
                            "status_code": "",
                            "error": str(error),
                        }

                    time.sleep(REQUEST_DELAY)

                result = checked_urls[destination]
                final_path = normalize_path(result["final_url"])

                candidates.append({
                    "source_url": page_url,
                    "original_link": destination,
                    "anchor_text": anchor_text,
                    "final_url": result["final_url"],
                    "status_code": result["status_code"],
                    "redirected": (
                        destination.rstrip("/") !=
                        result["final_url"].rstrip("/")
                    ),
                    "points_to_old_faq": (
                        final_path == OLD_FAQ_PATH
                    ),
                    "error": result["error"],
                })

        except requests.RequestException as error:
            print("    ERROR:", error)

    df = pd.DataFrame(candidates)
    df = df.drop_duplicates(
        subset=["source_url", "original_link", "anchor_text"]
    )

    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")

    print("\n========== SUMMARY ==========")
    print("Candidate occurrences:", len(df))
    print("Unique candidate URLs:", len(checked_urls))

    if not df.empty:
        print(
            "Links redirecting to old FAQ:",
            df["points_to_old_faq"].sum()
        )

        print("\nCandidate URLs by source page:")
        print(df["source_url"].value_counts())

    print("\nSaved:", OUTPUT_FILE)


if __name__ == "__main__":
    main()