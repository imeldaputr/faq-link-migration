import pandas as pd

INPUT_FILE = "faq_review_occurrences.csv"

df = pd.read_csv(INPUT_FILE)

# Keep only links outside header, navigation, and footer
content = df[
    df["page_location"] == "content_or_other"
].copy()

# Add columns for manual review
content["review_category"] = "Pending"
content["suggested_question"] = ""
content["suggested_url"] = ""
content["review_notes"] = ""

# Sort by source page
content = content.sort_values(
    by=["source_url", "anchor_text"]
)

content.to_csv(
    "faq_content_review.csv",
    index=False,
    encoding="utf-8-sig"
)

print("Content links:", len(content))
print("Unique source pages:", content["source_url"].nunique())

print("\nLinks by source page:")
print(content["source_url"].value_counts())

print("\nSaved: faq_content_review.csv")