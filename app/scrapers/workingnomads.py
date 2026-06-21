import requests
from bs4 import BeautifulSoup


def scrape_workingnomads(filters: dict) -> list:
    """Working Nomads free public JSON API — remote jobs worldwide."""
    try:
        resp = requests.get(
            "https://www.workingnomads.com/api/exposed_jobs/",
            headers={"User-Agent": "Mozilla/5.0 (compatible; JobTracker/1.0)"},
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()

        job_type_filter = filters.get("job_type", "any")
        jobs = []
        for item in data if isinstance(data, list) else data.get("jobs", []):
            title = str(item.get("title", "")).strip()
            url   = str(item.get("url", "")).strip()
            if not title or not url:
                continue

            raw_desc = item.get("description", "") or ""
            try:
                description = BeautifulSoup(raw_desc, "html.parser").get_text(" ", strip=True)[:3000]
            except Exception:
                description = raw_desc[:3000]

            job_type = "full-time"
            if job_type_filter not in ("any", job_type):
                continue

            jobs.append({
                "title":       title,
                "company":     str(item.get("company", "")).strip(),
                "location":    str(item.get("location", "Remote")).strip() or "Remote",
                "description": description,
                "url":         url,
                "source":      "WorkingNomads",
                "job_type":    job_type,
                "work_type":   "remote",
                "salary":      "",
                "date_posted": str(item.get("pub_date", "")).strip(),
                "tags":        [str(item.get("category", ""))] if item.get("category") else [],
            })

        return jobs[:100]
    except Exception as exc:
        print(f"[WorkingNomads] {exc}")
        return []
