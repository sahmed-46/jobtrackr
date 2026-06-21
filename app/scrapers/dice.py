import requests


def scrape_dice(filters: dict) -> list:
    """Fetch jobs from Dice's public job-search API."""
    try:
        roles = filters.get("roles", [])
        query = " ".join(roles) if roles else "software engineer"

        work_type_filter = filters.get("work_type", "any")
        job_type_filter  = filters.get("job_type", "any")

        params = {
            "q":       query,
            "pgnum":   1,
            "pgsize":  100,
            "sort":    "date.desc",
            "language": "en",
        }
        if work_type_filter == "remote":
            params["includeRemote"] = "true"

        headers = {
            "User-Agent": "Mozilla/5.0 (compatible; JobTracker/1.0)",
            "Accept":     "application/json, text/plain, */*",
            "Referer":    "https://www.dice.com/",
            "Origin":     "https://www.dice.com",
        }

        resp = requests.get(
            "https://job-search-api.dice.com/v1/jobsearch",
            headers=headers,
            params=params,
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()

        jobs = []
        for item in data.get("data", []):
            title   = str(item.get("title", "")).strip()
            url     = str(item.get("applyUrl") or item.get("jobDetailsPageUrl") or "").strip()
            if not title or not url:
                continue

            emp_types = [str(e).lower() for e in (item.get("employmentType") or [])]
            job_type  = "part-time" if any("part" in e for e in emp_types) else "full-time"
            if job_type_filter not in ("any", job_type):
                continue

            remote_flag = item.get("isRemote") or item.get("workplaceTypes", "")
            work_type = "remote" if remote_flag else "onsite"

            jobs.append({
                "title":       title,
                "company":     str(item.get("hiringOrganization", {}).get("name", "") or "").strip(),
                "location":    str(item.get("jobLocation", {}).get("displayName", "") or "Remote").strip(),
                "description": str(item.get("descriptionFragment", "") or "").strip()[:3000],
                "url":         url,
                "source":      "Dice",
                "job_type":    job_type,
                "work_type":   work_type,
                "salary":      str(item.get("salary", "") or "").strip(),
                "date_posted": str(item.get("date", "") or "").strip(),
                "tags":        [str(s) for s in (item.get("skills") or []) if s][:10],
            })

        return jobs[:100]
    except Exception as exc:
        print(f"[Dice] {exc}")
        return []
