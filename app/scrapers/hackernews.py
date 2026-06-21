import requests
from bs4 import BeautifulSoup


def scrape_hackernews(filters: dict) -> list:
    """
    Fetch jobs from HackerNews via Algolia's public search API.
    Targets the official HN jobs board (YC-backed companies).
    """
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (compatible; JobTracker/1.0)",
            "Accept": "application/json",
        }

        roles = filters.get("roles", [])
        query = " ".join(roles) if roles else "engineer developer designer"

        resp = requests.get(
            "https://hn.algolia.com/api/v1/search",
            headers=headers,
            params={
                "tags": "job",
                "query": query,
                "hitsPerPage": 50,
            },
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()

        jobs = []
        for hit in data.get("hits", []):
            title = str(hit.get("title", "")).strip()
            url = str(hit.get("url", "")).strip()
            author = str(hit.get("author", "")).strip()
            created_at = str(hit.get("created_at", "")).strip()
            story_text = hit.get("story_text") or ""

            if not title:
                continue

            if not url:
                hn_id = hit.get("objectID", "")
                url = f"https://news.ycombinator.com/item?id={hn_id}" if hn_id else ""

            # Strip HTML from story text
            description = ""
            if story_text:
                try:
                    soup = BeautifulSoup(story_text, "html.parser")
                    description = soup.get_text(separator=" ", strip=True)[:3000]
                except Exception:
                    description = story_text[:3000]

            jobs.append({
                "title": title,
                "company": author,
                "location": "Remote",
                "description": description,
                "url": url,
                "source": "HackerNews",
                "job_type": "full-time",
                "work_type": "remote",
                "salary": "",
                "date_posted": created_at,
                "tags": ["YC", "Startup"],
            })

        return jobs

    except Exception as exc:
        print(f"[HackerNews] {exc}")
        return []
