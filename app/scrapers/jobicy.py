import feedparser
import requests
from bs4 import BeautifulSoup

_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; JobTrackerBot/1.0)"}


def scrape_jobicy(filters: dict) -> list:
    """Fetch jobs from Jobicy's public RSS feed."""
    try:
        roles = [r.lower().strip() for r in filters.get("roles", [])]

        resp = requests.get("https://jobicy.com/?feed=job_feed", headers=_HEADERS, timeout=10)
        resp.raise_for_status()
        feed = feedparser.parse(resp.content)

        jobs = []
        for entry in feed.entries:
            title = str(entry.get("title", "")).strip()
            url = str(entry.get("link", "")).strip()
            date_posted = str(entry.get("published", "")).strip()
            company = str(entry.get("author", "")).strip()

            # Get description – may be HTML
            raw_desc = ""
            content_list = entry.get("content", [])
            if content_list:
                raw_desc = content_list[0].get("value", "")
            if not raw_desc:
                raw_desc = entry.get("summary", "")

            description = ""
            if raw_desc:
                try:
                    soup = BeautifulSoup(raw_desc, "html.parser")
                    description = soup.get_text(separator=" ", strip=True)[:3000]
                except Exception:
                    description = raw_desc[:3000]

            tags_raw = entry.get("tags", [])
            tags = [t.get("term", "") for t in tags_raw if t.get("term")][:10]

            # Try to pull location from tags
            location = "Remote"
            for tag in tags:
                if any(kw in tag.lower() for kw in ("usa", "uk", "europe", "worldwide", "global", "remote")):
                    location = tag
                    break

            if not title or not url:
                continue

            jobs.append({
                "title": title,
                "company": company,
                "location": location,
                "description": description,
                "url": url,
                "source": "Jobicy",
                "job_type": "full-time",
                "work_type": "remote",
                "salary": "",
                "date_posted": date_posted,
                "tags": tags,
            })

        return jobs[:100]

    except Exception as exc:
        print(f"[Jobicy] {exc}")
        return []
