import requests
from bs4 import BeautifulSoup


def scrape_remotive(filters: dict) -> list:
    """Fetch remote jobs from Remotive's free public API."""
    try:
        roles = filters.get("roles", [])
        params = {"limit": 100}
        if roles:
            params["search"] = " ".join(roles)

        resp = requests.get(
            "https://remotive.com/api/remote-jobs",
            params=params,
            headers={"User-Agent": "Mozilla/5.0 (compatible; JobTracker/1.0)"},
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()

        job_type_filter = filters.get("job_type", "any")
        jobs = []
        for item in data.get("jobs", []):
            title   = str(item.get("title", "")).strip()
            url     = str(item.get("url", "")).strip()
            if not title or not url:
                continue

            raw_jt  = str(item.get("job_type", "full_time")).lower()
            job_type = "part-time" if "part" in raw_jt else "full-time"
            if job_type_filter not in ("any", job_type):
                continue

            raw_desc = item.get("description", "") or ""
            try:
                description = BeautifulSoup(raw_desc, "html.parser").get_text(" ", strip=True)[:3000]
            except Exception:
                description = raw_desc[:3000]

            jobs.append({
                "title":       title,
                "company":     str(item.get("company_name", "")).strip(),
                "location":    str(item.get("candidate_required_location", "Remote")).strip() or "Remote",
                "description": description,
                "url":         url,
                "source":      "Remotive",
                "job_type":    job_type,
                "work_type":   "remote",
                "salary":      str(item.get("salary", "")).strip(),
                "date_posted": str(item.get("publication_date", "")).strip(),
                "tags":        [str(t) for t in (item.get("tags") or []) if t][:10],
            })

        return jobs[:100]
    except Exception as exc:
        print(f"[Remotive] {exc}")
        return []
