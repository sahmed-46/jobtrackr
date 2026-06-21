import requests
import json
from bs4 import BeautifulSoup


def scrape_ziprecruiter(filters: dict) -> list:
    """
    Scrape ZipRecruiter public search page.
    Extracts JSON-LD structured data (JobPosting schema) injected for SEO,
    with a fallback to data-job attribute parsing on article cards.
    """
    try:
        roles = filters.get("roles", [])
        query = " ".join(roles) if roles else "software engineer"

        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }

        resp = requests.get(
            "https://www.ziprecruiter.com/jobs-search",
            params={"search": query, "location": "Remote", "form": "jobs-landing"},
            headers=headers,
            timeout=15,
        )
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        jobs = []

        # ── Strategy 1: JSON-LD (JobPosting schema) ──────────────────────────
        for script in soup.find_all("script", type="application/ld+json"):
            try:
                raw = json.loads(script.string or "")
                items = []
                if isinstance(raw, list):
                    items = raw
                elif isinstance(raw, dict):
                    if raw.get("@type") == "ItemList":
                        items = [e.get("item", {}) for e in raw.get("itemListElement", [])]
                    elif raw.get("@type") == "JobPosting":
                        items = [raw]

                for item in items:
                    if item.get("@type") != "JobPosting":
                        continue
                    title = str(item.get("title", "")).strip()
                    url   = str(item.get("url", "")).strip()
                    if not title or not url:
                        continue
                    org   = item.get("hiringOrganization") or {}
                    loc   = item.get("jobLocation") or {}
                    if isinstance(loc, list):
                        loc = loc[0] if loc else {}
                    addr  = loc.get("address") or {}
                    location = addr.get("addressLocality", "") or "Remote"

                    jobs.append({
                        "title":       title,
                        "company":     str(org.get("name", "")).strip(),
                        "location":    location,
                        "description": str(item.get("description", "")).strip()[:3000],
                        "url":         url,
                        "source":      "ZipRecruiter",
                        "job_type":    "full-time",
                        "work_type":   "remote" if "remote" in location.lower() else "onsite",
                        "salary":      "",
                        "date_posted": str(item.get("datePosted", "")).strip(),
                        "tags":        [],
                    })
            except Exception:
                continue

        # ── Strategy 2: data-job attribute on article cards ───────────────────
        if not jobs:
            for article in soup.find_all("article", attrs={"data-job": True}):
                try:
                    jd    = json.loads(article["data-job"])
                    title = str(jd.get("title", "")).strip()
                    url   = str(jd.get("job_url") or jd.get("url", "")).strip()
                    if not title or not url:
                        continue
                    company  = str((jd.get("hiring_company") or {}).get("name", "")).strip()
                    location = str(jd.get("location", "Remote")).strip()
                    jobs.append({
                        "title":       title,
                        "company":     company,
                        "location":    location,
                        "description": str(jd.get("job_description", "")).strip()[:3000],
                        "url":         url,
                        "source":      "ZipRecruiter",
                        "job_type":    "full-time",
                        "work_type":   "remote" if "remote" in location.lower() else "onsite",
                        "salary":      "",
                        "date_posted": "",
                        "tags":        [],
                    })
                except Exception:
                    continue

        return jobs[:60]
    except Exception as exc:
        print(f"[ZipRecruiter] {exc}")
        return []
