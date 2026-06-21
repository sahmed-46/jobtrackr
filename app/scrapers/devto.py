import requests


def scrape_devto(filters: dict) -> list:
    """Fetch job listings from dev.to's free public API."""
    try:
        resp = requests.get(
            "https://dev.to/api/listings",
            params={"category": "jobs", "per_page": 100},
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; JobTracker/1.0)",
                "Accept": "application/json",
            },
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()

        job_type_filter = filters.get("job_type", "any")
        jobs = []
        for item in data:
            title = str(item.get("title", "")).strip()
            slug  = str(item.get("slug", "")).strip()
            if not title or not slug:
                continue

            url = f"https://dev.to/listings/jobs/{slug}"
            body = str(item.get("body_markdown", "") or "").strip()[:3000]
            location = str(item.get("location", "") or "Remote").strip() or "Remote"
            work_type = "remote" if "remote" in (body + location).lower() else "onsite"

            tag_list = item.get("tag_list", []) or []
            job_type = "part-time" if any("part" in t.lower() for t in tag_list) else "full-time"
            if job_type_filter not in ("any", job_type):
                continue

            jobs.append({
                "title":       title,
                "company":     str((item.get("user") or {}).get("name", "") or "").strip(),
                "location":    location,
                "description": body,
                "url":         url,
                "source":      "dev.to",
                "job_type":    job_type,
                "work_type":   work_type,
                "salary":      "",
                "date_posted": str(item.get("created_at", "")).strip(),
                "tags":        [str(t) for t in tag_list if t][:10],
            })

        return jobs[:100]
    except Exception as exc:
        print(f"[dev.to] {exc}")
        return []
