import requests


def scrape_themuse(filters: dict) -> list:
    """Fetch jobs from The Muse's free public API (no key required)."""
    try:
        roles = [r.lower().strip() for r in filters.get("roles", [])]
        job_type_filter = filters.get("job_type", "any")

        all_jobs = []
        for page in range(3):
            resp = requests.get(
                "https://www.themuse.com/api/public/jobs",
                params={"page": page, "per_page": 100},
                headers={"User-Agent": "Mozilla/5.0 (compatible; JobTracker/1.0)"},
                timeout=15,
            )
            resp.raise_for_status()
            results = resp.json().get("results", [])
            if not results:
                break

            for item in results:
                title = str(item.get("name", "")).strip()
                url   = (item.get("refs") or {}).get("landing_page", "").strip()
                if not title or not url:
                    continue

                raw_jt   = str(item.get("type", "")).lower()
                job_type = "part-time" if "part" in raw_jt else "full-time"
                if job_type_filter not in ("any", job_type):
                    continue

                locs     = item.get("locations") or []
                location = locs[0].get("name", "Unknown") if locs else "Unknown"
                work_type = "remote" if any(k in location.lower() for k in ("remote", "flexible", "anywhere")) else "onsite"

                all_jobs.append({
                    "title":       title,
                    "company":     str((item.get("company") or {}).get("name", "")).strip(),
                    "location":    location,
                    "description": "",
                    "url":         url,
                    "source":      "The Muse",
                    "job_type":    job_type,
                    "work_type":   work_type,
                    "salary":      "",
                    "date_posted": str(item.get("publication_date", "")).strip(),
                    "tags":        [c.get("name", "") for c in (item.get("categories") or [])][:8],
                })

        return all_jobs[:60]
    except Exception as exc:
        print(f"[TheMuse] {exc}")
        return []
