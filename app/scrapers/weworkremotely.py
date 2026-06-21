import feedparser
import requests

_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; JobTrackerBot/1.0)"}

WWR_FEEDS = [
    "https://weworkremotely.com/remote-jobs.rss",
    "https://weworkremotely.com/categories/remote-programming-jobs.rss",
    "https://weworkremotely.com/categories/remote-devops-sysadmin-jobs.rss",
    "https://weworkremotely.com/categories/remote-design-jobs.rss",
]


def scrape_weworkremotely(filters: dict) -> list:
    """Fetch jobs from WeWorkRemotely RSS feeds."""
    roles = [r.lower().strip() for r in filters.get("roles", [])]
    job_type_filter = filters.get("job_type", "any")

    jobs = []
    seen_urls: set = set()

    for feed_url in WWR_FEEDS:
        try:
            resp = requests.get(feed_url, headers=_HEADERS, timeout=10)
            resp.raise_for_status()
            feed = feedparser.parse(resp.content)
            for entry in feed.entries:
                raw_title = entry.get("title", "").strip()
                url = entry.get("link", "").strip()
                description = entry.get("summary", "").strip()
                date_posted = entry.get("published", "").strip()

                # WWR titles follow "COMPANY: Job Title [Location]" pattern
                company = ""
                title = raw_title
                if ": " in raw_title:
                    parts = raw_title.split(": ", 1)
                    company = parts[0].strip()
                    title = parts[1].strip()

                # Strip bracketed location at end: "Title [Anywhere]"
                if title.endswith("]") and "[" in title:
                    bracket_start = title.rfind("[")
                    title = title[:bracket_start].strip()

                if not title or not url or url in seen_urls:
                    continue
                seen_urls.add(url)

                if job_type_filter == "part-time":
                    continue

                jobs.append({
                    "title": title,
                    "company": company,
                    "location": "Remote",
                    "description": description[:3000],
                    "url": url,
                    "source": "WeWorkRemotely",
                    "job_type": "full-time",
                    "work_type": "remote",
                    "salary": "",
                    "date_posted": date_posted,
                    "tags": [],
                })
        except Exception as exc:
            print(f"[WWR] {feed_url}: {exc}")

    return jobs[:100]
