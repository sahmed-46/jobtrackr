# ⚡ JobTrackr — Job Scraper & Application Tracker

A full-stack web application for scraping job listings and tracking your job applications.  
**100% free — no paid APIs, no API keys required.**

---

## Features

| Feature | Details |
|---|---|
| 🔍 **Job Scraper** | Pulls from RemoteOK, WeWorkRemotely, Arbeitnow, HackerNews, Jobicy |
| 📌 **Kanban Tracker** | Drag-and-drop pipeline: To Apply → Applied → Interviewing → Offer / Rejected |
| ⚡ **Quick Save** | One-click cloning of any scraped job into your tracker |
| 🎯 **Resume Match Score** | TF-IDF keyword scoring against your resume & skills |
| 📊 **Analytics** | Charts for timeline, status breakdown, source distribution, and funnel |

---

## Setup & Run

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Start the server
```bash
python run.py
```

### 3. Open in browser
```
http://localhost:8000
```

---

## Project Structure

```
job-tracker/
├── app/
│   ├── main.py          # FastAPI app + all API routes
│   ├── models.py        # SQLAlchemy DB models
│   ├── database.py      # SQLite engine & session
│   └── scrapers/
│       ├── remoteok.py        # RemoteOK JSON API
│       ├── weworkremotely.py  # WeWorkRemotely RSS
│       ├── arbeitnow.py       # Arbeitnow REST API
│       ├── hackernews.py      # HackerNews Algolia API
│       └── jobicy.py          # Jobicy RSS feed
├── static/
│   └── index.html       # Self-contained SPA (Tailwind + Chart.js)
├── run.py               # Uvicorn entry point
└── requirements.txt
```

---

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/jobs` | List scraped jobs (with filters) |
| POST | `/api/scrape` | Trigger a fresh scrape |
| DELETE | `/api/jobs/clear` | Clear all scraped jobs |
| GET | `/api/tracker` | List tracked jobs |
| POST | `/api/tracker` | Add a job manually |
| PUT | `/api/tracker/{id}` | Update a tracked job |
| DELETE | `/api/tracker/{id}` | Delete a tracked job |
| POST | `/api/tracker/clone/{id}` | Quick-save scraped job to tracker |
| GET | `/api/profile` | Get resume profile |
| POST | `/api/profile` | Save resume profile |
| GET | `/api/analytics` | Get analytics data |

---

## Data Sources (all free, no auth)

| Source | Type | Notes |
|---|---|---|
| [RemoteOK](https://remoteok.io/api) | JSON API | Remote jobs, tech-heavy |
| [WeWorkRemotely](https://weworkremotely.com) | RSS Feed | Remote programming & design |
| [Arbeitnow](https://www.arbeitnow.com/api/job-board-api) | REST API | Global jobs, remote + onsite |
| [HackerNews Jobs](https://hn.algolia.com/api) | Algolia API | YC/startup jobs |
| [Jobicy](https://jobicy.com) | RSS Feed | Remote jobs worldwide |

---

## Tech Stack

- **Backend**: Python 3.10+ · FastAPI · SQLAlchemy · SQLite
- **Frontend**: HTML5 · Tailwind CSS (CDN) · Chart.js (CDN) · Vanilla JS
- **Scraping**: `requests` · `feedparser` · `beautifulsoup4`
