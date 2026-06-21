import requests
from bs4 import BeautifulSoup


def scrape_linkedin(filters: dict) -> list:
    """
    Scrape LinkedIn's unauthenticated guest job-search endpoint.
    No login required — uses the same public feed the LinkedIn homepage shows
    to logged-out visitors.
    """
    try:
        roles = filters.get("roles", [])
        query = " ".join(roles) if roles else "software engineer"

        work_type_filter = filters.get("work_type", "any")
        # LinkedIn f_WT param: 2 = remote, 1 = onsite, 3 = hybrid
        wt_map = {"remote": "2", "onsite": "1", "hybrid": "3"}
        wt_param = wt_map.get(work_type_filter, "")

        params = {
            "keywords": query,
            "location": "Worldwide",
            "geoId": "",
            "trk": "public_jobs_jobs-search-bar_search-submit",
            "position": 1,
            "pageNum": 0,
            "start": 0,
        }
        if wt_param:
            params["f_WT"] = wt_param

        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "en-US,en;q=0.9",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Referer": "https://www.linkedin.com/jobs/search/",
        }

        resp = requests.get(
            "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search",
            headers=headers,
            params=params,
            timeout=15,
        )
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "html.parser")
        jobs = []

        for card in soup.find_all("li"):
            title_el    = card.find(class_="base-search-card__title")
            company_el  = card.find(class_="base-search-card__subtitle")
            location_el = card.find(class_="job-search-card__location")
            link_el     = card.find("a", class_="base-card__full-link") or card.find("a", href=True)
            date_el     = card.find("time")

            if not title_el or not link_el:
                continue

            url = (link_el.get("href") or "").split("?")[0].strip()
            if not url:
                continue

            jobs.append({
                "title":       title_el.get_text(strip=True),
                "company":     company_el.get_text(strip=True) if company_el else "",
                "location":    location_el.get_text(strip=True) if location_el else "Remote",
                "description": "",
                "url":         url,
                "source":      "LinkedIn",
                "job_type":    "full-time",
                "work_type":   work_type_filter if work_type_filter != "any" else "remote",
                "salary":      "",
                "date_posted": date_el.get("datetime", "") if date_el else "",
                "tags":        [],
            })

        return jobs[:60]
    except Exception as exc:
        print(f"[LinkedIn] {exc}")
        return []
