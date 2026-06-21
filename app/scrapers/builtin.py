import json
import requests
from bs4 import BeautifulSoup

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

_PAGES = [
    "https://builtin.com/jobs/remote",
    "https://builtin.com/jobs/remote?page=2",
    "https://builtin.com/jobs/remote?page=3",
    "https://builtin.com/jobs/remote?page=4",
    "https://builtin.com/jobs/remote?page=5",
]


def _extract_jobs(html: str) -> list:
    """Pull jobs from the JSON-LD ItemList embedded in the page."""
    soup = BeautifulSoup(html, "html.parser")
    jobs = []

    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data  = json.loads(tag.string or "")
            graph = data.get("@graph", [data])
            for node in graph:
                if node.get("@type") != "ItemList":
                    continue
                for item in node.get("itemListElement", []):
                    raw_name    = str(item.get("name") or "").strip()
                    url         = str(item.get("url") or "").strip()
                    description = str(item.get("description") or "").strip()[:3000]

                    if not raw_name or not url:
                        continue

                    # BuiltIn appends ", Company Name" at the end of the listing title
                    # e.g. "Senior Software Engineer, Stripe"
                    if ", " in raw_name:
                        parts   = raw_name.rsplit(", ", 1)
                        title   = parts[0].strip()
                        company = parts[1].strip()
                    else:
                        title   = raw_name
                        company = ""

                    jobs.append({
                        "title":       title,
                        "company":     company,
                        "location":    "Remote",
                        "description": description,
                        "url":         url,
                        "source":      "Built In",
                        "job_type":    "full-time",
                        "work_type":   "remote",
                        "salary":      "",
                        "date_posted": "",
                        "tags":        [],
                    })
        except Exception:
            continue

    return jobs


def scrape_builtin(filters: dict) -> list:
    """Fetch remote tech jobs from Built In's JSON-LD structured data."""
    all_jobs: list = []
    seen:     set  = set()

    for url in _PAGES:
        try:
            resp = requests.get(url, headers=_HEADERS, timeout=12)
            resp.raise_for_status()
            jobs = _extract_jobs(resp.text)
            if not jobs:
                break
            for j in jobs:
                u = j["url"]
                if u and u not in seen:
                    seen.add(u)
                    all_jobs.append(j)
        except Exception as exc:
            print(f"[BuiltIn] {url}: {exc}")
            break

    print(f"[BuiltIn] fetched {len(all_jobs)} jobs")
    return all_jobs[:100]
