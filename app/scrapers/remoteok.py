import requests


def scrape_remoteok(filters: dict) -> list:
    """Fetch jobs from RemoteOK's free public JSON API."""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (compatible; JobTracker/1.0; +https://github.com)",
            "Accept": "application/json",
        }
        resp = requests.get("https://remoteok.io/api", headers=headers, timeout=15)
        resp.raise_for_status()
        data = resp.json()

        if not isinstance(data, list) or len(data) < 2:
            return []

        roles = [r.lower().strip() for r in filters.get("roles", [])]
        job_type_filter = filters.get("job_type", "any")

        jobs = []
        for item in data[1:]:  # first element is legal notice
            if not isinstance(item, dict):
                continue

            title = str(item.get("position", "")).strip()
            company = str(item.get("company", "")).strip()
            location = str(item.get("location", "Remote")).strip() or "Remote"
            description = str(item.get("description", "")).strip()
            url = str(item.get("url", "")).strip()
            date_posted = str(item.get("date", "")).strip()

            tags = item.get("tags", [])
            if isinstance(tags, str):
                tags = [t.strip() for t in tags.split(",") if t.strip()]
            tags = [str(t) for t in (tags or []) if t][:10]

            sal_min = item.get("salary_min")
            sal_max = item.get("salary_max")
            salary = ""
            if sal_min and sal_max:
                salary = f"${int(sal_min):,} – ${int(sal_max):,}/yr"
            elif sal_min:
                salary = f"${int(sal_min):,}+/yr"

            if not title or not url:
                continue

            tags_lower = " ".join(tags).lower()
            job_type = "part-time" if "part-time" in tags_lower or "part time" in title.lower() else "full-time"

            if job_type_filter not in ("any", job_type):
                continue

            jobs.append({
                "title": title,
                "company": company,
                "location": location,
                "description": description,
                "url": url,
                "source": "RemoteOK",
                "job_type": job_type,
                "work_type": "remote",
                "salary": salary,
                "date_posted": date_posted,
                "tags": tags,
            })

        return jobs[:100]

    except Exception as exc:
        print(f"[RemoteOK] {exc}")
        return []
