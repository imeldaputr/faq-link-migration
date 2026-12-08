
import pandas as pd

INPUT_FILE = "faq_link_occurrences.csv"

df = pd.read_csv(INPUT_FILE)

# Separate links found in the actual page content
content_links = df[
    df["page_location"] == "content_or_other"
].copy()

# Keep navigation links separately for reference
navigation_links = df[
    df["page_location"].isin(["header", "nav", "footer"])
].copy()

# Add columns for the upcoming AI mapping
content_links["destination_type"] = ""
content_links["suggested_question"] = ""
content_links["suggested_url"] = ""
content_links["confidence"] = ""
content_links["reason"] = ""
content_links["review_status"] = "Pending"

content_links.to_csv(
    "faq_content_links.csv",
    index=False,
    encoding="utf-8-sig"
)

navigation_links.to_csv(
    "faq_navigation_links.csv",
    index=False,
    encoding="utf-8-sig"
)

print("Total occurrences:", len(df))
print("Content links:", len(content_links))
print("Navigation links:", len(navigation_links))

print("\nContent links by source page:")
print(content_links["source_url"].value_counts())

print("\nSaved:")
print("- faq_content_links.csv")
print("- faq_navigation_links.csv")
