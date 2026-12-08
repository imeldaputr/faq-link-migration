
import requests
import xml.etree.ElementTree as ET
import pandas as pd

# German sitemap files only
SITEMAPS = {
    "products": "https://theros.de/sitemap_products_1.xml?from=6828892422227&to=15075549970764",
    "pages": "https://theros.de/sitemap_pages_1.xml?from=85156134995&to=732459368780",
    "collections": "https://theros.de/sitemap_collections_1.xml?from=630060122444&to=631227482444",
    "blogs": "https://theros.de/sitemap_blogs_1.xml",
    "articles": "https://theros.de/sitemap_articles_1.xml",
}

all_pages = []

def get_page_urls(category, sitemap_url):
    print("Reading:", category)

    response = requests.get(sitemap_url, timeout=20)
    response.raise_for_status()

    root = ET.fromstring(response.content)

    for item in root:
        loc = item.find("{*}loc")

        if loc is not None and loc.text:
            all_pages.append({
                "category": category,
                "url": loc.text.strip()
            })


# Read each German sitemap
for category, sitemap_url in SITEMAPS.items():
    get_page_urls(category, sitemap_url)


# Remove duplicate URLs
df = pd.DataFrame(all_pages)
df = df.drop_duplicates(subset=["url"])

# Save results
df.to_csv("german_page_urls.csv", index=False)

print("\nFinished!")
print("Unique German URLs:", len(df))
print("\nURLs by category:")
print(df["category"].value_counts())
print("\nSaved to: german_page_urls.csv")
