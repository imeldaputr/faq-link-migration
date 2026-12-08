
import requests
import xml.etree.ElementTree as ET

SITEMAP_URL = "https://theros.de/sitemap.xml"

# Download the sitemap
response = requests.get(SITEMAP_URL, timeout=15)
response.raise_for_status()

# Read the XML content
root = ET.fromstring(response.content)

# Get all URLs listed in the sitemap
for item in root:
    url = item.find("{*}loc")

    if url is not None:
        print(url.text)
