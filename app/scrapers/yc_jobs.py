import requests
import concurrent.futures
from bs4 import BeautifulSoup


def _fetch_item(job_id: int) -> dict | None:
    try:
        resp = requests.get(
            f"https://hacker-news.firebaseio.com/v0/item/{job_id}.json",
            timeout=8,
        )
        resp.raise_for_status()
        return resp.json()
    except Exception:
        return None


def scrape_yc_jobs(filters: dict) -> list:
    """
    Fetch YC-funded company job postings from the official HN jobs board
    (news.ycombinator.com/jobs) via the HN Firebase realtime API.
    These are direct YC company postings, distinct from the monthly 'Who is hiring' thread.
    """
    try:
        roles = [r.lower().strip() for r in filters.get("roles", [])]

        resp = requests.get(
            "https://hacker-news.firebaseio.com/v0/jobstories.json",
            timeout=10,
        )
        resp.raise_for_status()
        job_ids: list = resp.json()[:40]

        # Fetch all items in parallel
        items = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            for item in ex.map(_fetch_item, job_ids):
                if item:
                    items.append(item)

        jobs = []
        for item in items:
            title = str(item.get("title", "")).strip()
            if not title:
                continue

            url = str(item.get("url", "")).strip()
            if not url:
                url = f"https://news.ycombinator.com/item?id={item.get('id', '')}"

            # Parse company name — YC titles follow "Company (YC SXX) is hiring…"
            company = ""
            if "(" in title and "yc" in title.lower():
                company = title.split("(")[0].strip()

            raw_text = str(item.get("text", "") or "")
            if raw_text:
                try:
                    description = BeautifulSoup(raw_text, "html.parser").get_text(" ", strip=True)[:3000]
                except Exception:
                    description = raw_text[:3000]
            else:
                description = ""

            # Convert Unix timestamp to ISO string
            ts = item.get("time", 0)
            from datetime import datetime, timezone
            date_posted = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if ts else ""

            jobs.append({
                "title":       title,
                "company":     company,
                "location":    "Remote",
                "description": description,
                "url":         url,
                "source":      "YC Jobs",
                "job_type":    "full-time",
                "work_type":   "remote",
                "salary":      "",
                "date_posted": date_posted,
                "tags":        ["YC", "Startup"],
            })

        return jobs
    except Exception as exc:
        print(f"[YC Jobs] {exc}")
        return []
