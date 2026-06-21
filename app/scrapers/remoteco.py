import feedparser
import requests

_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; JobTrackerBot/1.0)"}

REMOTE_CO_FEEDS = [
    "https://remote.co/remote-jobs/rss/",
    "https://remote.co/remote-jobs/developer/rss/",
    "https://remote.co/remote-jobs/engineer/rss/",
    "https://remote.co/remote-jobs/designer/rss/",
    "https://remote.co/remote-jobs/data-science/rss/",
    "https://remote.co/remote-jobs/product/rss/",
    "https://remote.co/remote-jobs/marketing/rss/",
    "https://remote.co/remote-jobs/customer-service/rss/",
    "https://remote.co/remote-jobs/sales/rss/",
]


def scrape_remoteco(filters: dict) -> list:
    """Fetch remote jobs from Remote.co RSS feeds."""
    job_type_filter = filters.get("job_type", "any")
    seen: set = set()
    jobs = []

    for feed_url in REMOTE_CO_FEEDS:
        try:
            resp = requests.get(feed_url, headers=_HEADERS, timeout=10)
            resp.raise_for_status()
            feed = feedparser.parse(resp.content)
            for entry in feed.entries:
                title = str(entry.get("title", "")).strip()
                url   = str(entry.get("link", "")).strip()
                if not title or not url or url in seen:
                    continue
                seen.add(url)

                description = str(entry.get("summary", "") or "").strip()[:3000]
                date_posted = str(entry.get("published", "")).strip()
                company     = str(entry.get("author", "") or "").strip()

                job_type = "full-time"
                if job_type_filter not in ("any", job_type):
                    continue

                jobs.append({
                    "title":       title,
                    "company":     company,
                    "location":    "Remote",
                    "description": description,
                    "url":         url,
                    "source":      "Remote.co",
                    "job_type":    job_type,
                    "work_type":   "remote",
                    "salary":      "",
                    "date_posted": date_posted,
                    "tags":        [],
                })
        except Exception as exc:
            print(f"[Remote.co] {feed_url}: {exc}")

    return jobs[:100]
