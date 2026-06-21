import requests


def scrape_arbeitnow(filters: dict) -> list:
    """Fetch jobs from Arbeitnow's free public REST API."""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (compatible; JobTracker/1.0)",
            "Accept": "application/json",
        }

        roles = [r.lower().strip() for r in filters.get("roles", [])]
        work_type_filter = filters.get("work_type", "any")
        job_type_filter = filters.get("job_type", "any")

        all_jobs = []

        for page in range(1, 6):  # up to 5 pages
            resp = requests.get(
                "https://www.arbeitnow.com/api/job-board-api",
                headers=headers,
                params={"page": page},
                timeout=15,
            )
            resp.raise_for_status()
            data = resp.json()
            items = data.get("data", [])
            if not items:
                break

            for item in items:
                title = str(item.get("title", "")).strip()
                company = str(item.get("company_name", "")).strip()
                location = str(item.get("location", "")).strip()
                description = str(item.get("description", "")).strip()
                url = str(item.get("url", "")).strip()
                remote = bool(item.get("remote", False))
                tags = [str(t) for t in (item.get("tags") or []) if t][:10]
                job_types_raw = [str(t).lower() for t in (item.get("job_types") or [])]
                date_posted = str(item.get("created_at", "")).strip()

                if not title or not url:
                    continue

                work_type = "remote" if remote else "onsite"
                job_type = "part-time" if any("part" in t for t in job_types_raw) else "full-time"

                if work_type_filter not in ("any", work_type):
                    continue
                if job_type_filter not in ("any", job_type):
                    continue

                all_jobs.append({
                    "title": title,
                    "company": company,
                    "location": location or ("Remote" if remote else "Unknown"),
                    "description": description[:3000],
                    "url": url,
                    "source": "Arbeitnow",
                    "job_type": job_type,
                    "work_type": work_type,
                    "salary": "",
                    "date_posted": date_posted,
                    "tags": tags,
                })

        return all_jobs[:100]

    except Exception as exc:
        print(f"[Arbeitnow] {exc}")
        return []
