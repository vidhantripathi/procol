"""Scrapes all pages from nextleap.app and saves structured content to JSON."""

import json
import re
import time
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://nextleap.app"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/120.0.0.0 Safari/537.36"
}
OUTPUT_FILE = "scraped_data.json"

# Pages to scrape (discovered from site navigation)
SEED_URLS = [
    "/",
    "/about-us",
    "/manifesto",
    "/reviews",
    "/for-companies",
    "/contact-us",
    "/course/product-management-course",
    "/course/ui-ux-design-course",
    "/course/data-analyst-course",
    "/course/business-analyst-course",
    "/interview-preparation/product-management/questions",
    "/interview-preparation/product-management/books",
    "/interview-preparation/product-management",
    "/interview-preparation/ui-ux-design/books",
    "/interview-preparation/ui-ux-design",
    "/interview-preparation/sql/questions",
    "/interview-preparation/excel/questions",
    "/interview-preparation/excel/practice-online",
    "/portfolios/product-management/examples",
    "/portfolios/product-management/teardowns",
    "/portfolios/ui-ux-design/examples",
    "/showcase",
    "/jobs/product-management",
    "/jobs/ui-ux-design",
    "/jobs/data-analyst",
    "/jobs/engineering",
    "/resume/product-management/dashboard",
    "/resume/ui-ux-design/dashboard",
    "/blog/",
    "/policy/privacy-policy",
    "/policy/tos",
    "/policy/refund-policy",
]


def clean_text(text: str) -> str:
    """Remove excess whitespace and blank lines."""
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_page_content(html: str, url: str) -> dict:
    """Extract structured content from an HTML page."""
    soup = BeautifulSoup(html, "lxml")

    # Remove scripts, styles, nav, footer noise
    for tag in soup(["script", "style", "noscript", "svg", "iframe"]):
        tag.decompose()

    title = soup.title.string.strip() if soup.title and soup.title.string else ""

    # Try to get meta description
    meta_desc = ""
    meta = soup.find("meta", attrs={"name": "description"})
    if meta and meta.get("content"):
        meta_desc = meta["content"].strip()

    # Get all headings
    headings = []
    for h in soup.find_all(["h1", "h2", "h3"]):
        text = h.get_text(strip=True)
        if text:
            headings.append(text)

    # Get body text
    body_text = clean_text(soup.get_text(separator="\n"))

    return {
        "url": url,
        "title": title,
        "meta_description": meta_desc,
        "headings": headings,
        "content": body_text,
    }


def discover_links(html: str, base_url: str) -> set:
    """Find all internal nextleap.app links in a page."""
    soup = BeautifulSoup(html, "lxml")
    links = set()
    for a in soup.find_all("a", href=True):
        href = a["href"]
        full_url = urljoin(base_url, href)
        parsed = urlparse(full_url)
        if parsed.netloc in ("nextleap.app", "www.nextleap.app"):
            clean_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
            if clean_url.endswith("/") and len(clean_url) > len(BASE_URL) + 1:
                clean_url = clean_url.rstrip("/")
            links.add(clean_url)
    return links


def scrape_all():
    """Scrape all known pages and discover new ones."""
    visited = set()
    to_visit = {urljoin(BASE_URL, path) for path in SEED_URLS}
    pages = []

    session = requests.Session()
    session.headers.update(HEADERS)

    while to_visit:
        url = to_visit.pop()
        if url in visited:
            continue
        visited.add(url)

        # Skip non-essential pages (individual portfolios, jobs, companies, compilers)
        skip_patterns = ["/online-compiler/", "/login", "/signup", "/register",
                         "/dashboard", "/api/", "/auth/", "/portfolio/",
                         "/company/", "/jobs/product-management/",
                         "/jobs/ui-ux-design/", "/jobs/data-analyst/",
                         "/jobs/engineering/", "/showcase/fsh", "/showcase/fsf",
                         "/showcase/fsd"]
        if any(p in url for p in skip_patterns):
            continue

        print(f"[{len(pages)+1}/{len(visited)+len(to_visit)}] Scraping: {url}")
        try:
            resp = session.get(url, timeout=15)
            if resp.status_code != 200:
                print(f"  -> Skipped (HTTP {resp.status_code})")
                continue
            if "text/html" not in resp.headers.get("content-type", ""):
                continue

            page_data = extract_page_content(resp.text, url)
            # Only keep pages with meaningful content
            if len(page_data["content"]) > 100:
                pages.append(page_data)

            # Discover new links
            new_links = discover_links(resp.text, url)
            to_visit.update(new_links - visited)

            time.sleep(0.5)  # Be polite

        except Exception as e:
            print(f"  -> Error: {e}")

    # Save to JSON
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(pages, f, indent=2, ensure_ascii=False)

    print(f"\nDone! Scraped {len(pages)} pages -> {OUTPUT_FILE}")
    return pages


if __name__ == "__main__":
    scrape_all()
