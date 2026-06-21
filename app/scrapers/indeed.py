import feedparser
import requests
import urllib.parse

_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; JobTrackerBot/1.0)"}


def scrape_indeed(filters: dict) -> list:
    """
    Fetch jobs from Indeed's public RSS feed.
    Note: Indeed occasionally blocks automated requests; failures are handled gracefully.
    """
    try:
        roles = filters.get("roles", [])
        query = " OR ".join(roles) if roles else "software engineer developer"
        job_type_filter = filters.get("job_type", "any")
        work_type_filter = filters.get("work_type", "any")

        location = "remote"
        if work_type_filter == "onsite":
            locations_list = filters.get("locations", [])
            location = locations_list[0] if locations_list else "United States"

        params = {
            "q":    query,
            "l":    location,
            "sort": "date",
            "limit": 50,
        }
        if job_type_filter == "part-time":
            params["jt"] = "parttime"
        elif job_type_filter == "full-time":
            params["jt"] = "fulltime"

        feed_url = "https://www.indeed.com/rss?" + urllib.parse.urlencode(params)
        resp = requests.get(feed_url, headers=_HEADERS, timeout=10)
        resp.raise_for_status()
        feed = feedparser.parse(resp.content)

        if not feed.entries:
            return []

        jobs = []
        seen: set = set()
        for entry in feed.entries:
            title = str(entry.get("title", "")).strip()
            url   = str(entry.get("link", "")).strip()
            if not title or not url or url in seen:
                continue
            seen.add(url)

            description = str(entry.get("summary", "") or "").strip()[:3000]
            date_posted = str(entry.get("published", "")).strip()
            company     = str(entry.get("author", "") or "").strip()

            work_type = "remote" if "remote" in (title + description).lower() else "onsite"

            jobs.append({
                "title":       title,
                "company":     company,
                "location":    location.title(),
                "description": description,
                "url":         url,
                "source":      "Indeed",
                "job_type":    job_type_filter if job_type_filter != "any" else "full-time",
                "work_type":   work_type,
                "salary":      "",
                "date_posted": date_posted,
                "tags":        [],
            })

        return jobs[:100]
    except Exception as exc:
        print(f"[Indeed] {exc}")
        return []
