import feedparser
import requests
from bs4 import BeautifulSoup

_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; JobTrackerBot/1.0)"}


def scrape_authenticjobs(filters: dict) -> list:
    """
    Fetch jobs from Authentic Jobs RSS feed — design, dev, and creative roles.
    """
    try:
        resp = requests.get("https://authenticjobs.com/feed/", headers=_HEADERS, timeout=10)
        resp.raise_for_status()
        feed = feedparser.parse(resp.content)

        job_type_filter = filters.get("job_type", "any")
        jobs = []
        seen: set = set()

        for entry in feed.entries:
            title = str(entry.get("title", "")).strip()
            url   = str(entry.get("link", "")).strip()
            if not title or not url or url in seen:
                continue
            seen.add(url)

            raw_desc = entry.get("summary", "") or ""
            try:
                description = BeautifulSoup(raw_desc, "html.parser").get_text(" ", strip=True)[:3000]
            except Exception:
                description = raw_desc[:3000]

            date_posted = str(entry.get("published", "")).strip()
            company     = str(entry.get("author", "") or "").strip()

            tags_raw = entry.get("tags", []) or []
            tags = [t.get("term", "") for t in tags_raw if t.get("term")][:10]

            desc_lower = description.lower()
            work_type  = "remote" if "remote" in desc_lower else "onsite"
            job_type   = "part-time" if "part-time" in desc_lower or "part time" in desc_lower else "full-time"

            if job_type_filter not in ("any", job_type):
                continue

            jobs.append({
                "title":       title,
                "company":     company,
                "location":    "Remote" if work_type == "remote" else "United States",
                "description": description,
                "url":         url,
                "source":      "Authentic Jobs",
                "job_type":    job_type,
                "work_type":   work_type,
                "salary":      "",
                "date_posted": date_posted,
                "tags":        tags,
            })

        return jobs[:100]
    except Exception as exc:
        print(f"[AuthenticJobs] {exc}")
        return []
