import json
import requests
from bs4 import BeautifulSoup

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

_BASE = "https://www.levels.fyi/jobs/location/united-states"

_WORK_TYPE_MAP = {
    "remote":    "remote",
    "hybrid":    "hybrid",
    "office":    "onsite",
    "on-site":   "onsite",
    "onsite":    "onsite",
    "in-person": "onsite",
}


def _fetch_jobs(offset: int) -> tuple[list, int]:
    """Return (list_of_raw_company_results, total_jobs_count)."""
    resp = requests.get(
        _BASE,
        params={"offset": offset},
        headers=_HEADERS,
        timeout=15,
    )
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    tag  = soup.find("script", id="__NEXT_DATA__")
    if not tag:
        return [], 0

    data      = json.loads(tag.string)
    jobs_data = data["props"]["pageProps"]["initialJobsData"]
    return jobs_data.get("results", []), jobs_data.get("totalMatchingJobs", 0)


def scrape_levelsfyi(filters: dict) -> list:
    """Fetch US tech jobs from Levels.fyi via __NEXT_DATA__ JSON."""
    all_jobs: list = []
    seen:     set  = set()

    try:
        results, total = _fetch_jobs(offset=0)
    except Exception as exc:
        print(f"[Levels.fyi] {exc}")
        return []

    for company_block in results:
        company_name = company_block.get("companyName", "").strip()
        for job in company_block.get("jobs", []):
            job_id  = job.get("id", "")
            title   = str(job.get("title") or "").strip()
            app_url = str(job.get("applicationUrl") or "").strip()
            # Use the levels.fyi listing URL as canonical URL so we can dedup reliably
            lvl_url = f"https://www.levels.fyi/jobs/location/united-states?jobId={job_id}"
            url     = lvl_url if job_id else app_url
            if not title or not url or url in seen:
                continue
            seen.add(url)

            locs      = job.get("locations") or []
            location  = ", ".join(locs) if locs else "United States"

            raw_wt    = str(job.get("workArrangement") or "").lower()
            work_type = _WORK_TYPE_MAP.get(raw_wt, "onsite")

            sal_min   = job.get("minTotalSalary") or job.get("minBaseSalary")
            sal_max   = job.get("maxTotalSalary") or job.get("maxBaseSalary")
            currency  = job.get("baseSalaryCurrency") or "USD"
            symbol    = "$" if currency == "USD" else currency + " "
            if sal_min and sal_max:
                salary = f"{symbol}{int(sal_min):,} – {symbol}{int(sal_max):,}"
            elif sal_min:
                salary = f"{symbol}{int(sal_min):,}+"
            else:
                salary = ""

            date_posted = str(job.get("postingDate") or "").strip()

            all_jobs.append({
                "title":       title,
                "company":     company_name,
                "location":    location,
                "description": "",
                "url":         url,
                "source":      "Levels.fyi",
                "job_type":    "full-time",
                "work_type":   work_type,
                "salary":      salary,
                "date_posted": date_posted,
                "tags":        [],
            })

    print(f"[Levels.fyi] fetched {len(all_jobs)} jobs (site total: {total})")
    return all_jobs[:100]
