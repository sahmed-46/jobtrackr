import re
import os
from collections import Counter, defaultdict
from typing import Optional, List
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func, or_, and_, text

from .database import engine, get_db, Base
from . import models
from .scrapers import run_all_scrapers

def _parse_date(s: str):
    """Parse ISO-8601, RFC-2822, or Unix-timestamp strings into aware UTC datetime."""
    if not s:
        return None
    # Unix timestamp (integer seconds, e.g. RemoteOK "1748476800")
    try:
        ts = int(s)
        return datetime.fromtimestamp(ts, tz=timezone.utc)
    except (ValueError, OSError):
        pass
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S.%fZ",
                "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(s[:len(fmt)], fmt).replace(tzinfo=timezone.utc)
        except Exception:
            pass
    try:
        return parsedate_to_datetime(s).astimezone(timezone.utc)
    except Exception:
        return None


# ── Bootstrap DB ──────────────────────────────────────────────────────────────
Base.metadata.create_all(bind=engine)

# Add posted_at column to existing DBs that pre-date the model change
with engine.connect() as _conn:
    try:
        _conn.execute(text("ALTER TABLE scraped_jobs ADD COLUMN posted_at DATETIME"))
        _conn.commit()
    except Exception:
        pass  # column already exists

app = FastAPI(title="JobTrackr API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files
STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
async def root():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


# ── Match-Score Helpers ────────────────────────────────────────────────────────

_STOP_WORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "as", "is", "was", "are", "were", "be",
    "been", "have", "has", "had", "do", "does", "did", "will", "would",
    "could", "should", "may", "might", "this", "that", "these", "those",
    "it", "its", "we", "our", "you", "your", "they", "their", "not", "no",
    "more", "also", "any", "all", "each", "than", "other", "about", "which",
    "very", "just", "some", "can", "get", "work", "team", "new", "use",
    "able", "across", "including", "ability", "join", "help", "great",
    "strong", "good", "well", "make", "build", "looking", "experience",
}


def _tokenize(text: str) -> list:
    tokens = re.findall(r"\b[a-zA-Z][a-zA-Z0-9+#.]*\b", text.lower())
    return [t for t in tokens if t not in _STOP_WORDS and len(t) > 1]


def calculate_match_score(
    job_description: str,
    resume_text: str,
    skills: list,
) -> float:
    if not resume_text and not skills:
        return 0.0

    profile_combined = f"{resume_text} {' '.join(skills)}"
    profile_tokens = set(_tokenize(profile_combined))
    job_tokens = set(_tokenize(job_description or ""))

    if not profile_tokens:
        return 0.0

    matched = profile_tokens & job_tokens
    base_score = (len(matched) / len(profile_tokens)) * 100.0

    # Boost for exact skill phrase hits
    skill_bonus = 0.0
    if skills:
        jd_lower = (job_description or "").lower()
        skill_hits = sum(1 for s in skills if s.lower().strip() in jd_lower)
        skill_bonus = (skill_hits / len(skills)) * 40.0

    return round(min(100.0, base_score * 0.6 + skill_bonus), 1)


def _job_to_dict(job: models.ScrapedJob, resume_text: str, skills: list) -> dict:
    return {
        "id": job.id,
        "title": job.title,
        "company": job.company,
        "location": job.location,
        "description": job.description,
        "url": job.url,
        "source": job.source,
        "job_type": job.job_type,
        "work_type": job.work_type,
        "salary": job.salary,
        "date_posted": job.date_posted,
        "scraped_at": job.scraped_at.isoformat() if job.scraped_at else None,
        "tags": job.tags or [],
        "match_score": calculate_match_score(
            job.description or "", resume_text, skills
        ),
    }


def _tracked_to_dict(job: models.TrackedJob) -> dict:
    return {
        "id": job.id,
        "title": job.title,
        "company": job.company,
        "salary_range": job.salary_range,
        "job_url": job.job_url,
        "notes": job.notes,
        "date_applied": job.date_applied,
        "status": job.status,
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "updated_at": job.updated_at.isoformat() if job.updated_at else None,
    }


# ── Scraped Jobs ───────────────────────────────────────────────────────────────

@app.get("/api/jobs")
def get_jobs(
    q: Optional[str] = None,
    company: Optional[str] = None,
    location: Optional[str] = None,
    work_type: Optional[str] = None,
    job_type: Optional[str] = None,
    source: Optional[str] = None,
    since_date: Optional[str] = None,
    roles: List[str] = Query(default=[]),
    locations: List[str] = Query(default=[]),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = db.query(models.ScrapedJob)

    if q:
        query = query.filter(
            models.ScrapedJob.title.ilike(f"%{q}%")
            | models.ScrapedJob.company.ilike(f"%{q}%")
        )
    if company:
        query = query.filter(models.ScrapedJob.company.ilike(f"%{company}%"))
    if location:
        query = query.filter(models.ScrapedJob.location.ilike(f"%{location}%"))
    if work_type and work_type != "any":
        query = query.filter(models.ScrapedJob.work_type == work_type)
    if job_type and job_type != "any":
        query = query.filter(models.ScrapedJob.job_type == job_type)
    if source:
        query = query.filter(models.ScrapedJob.source == source)

    # Role chip filter — job title must match at least one role
    if roles:
        query = query.filter(
            or_(*[models.ScrapedJob.title.ilike(f"%{r}%") for r in roles])
        )

    # Location chip filter — match location OR include remote unless onsite-only
    if locations:
        loc_conds = [models.ScrapedJob.location.ilike(f"%{loc}%") for loc in locations]
        if work_type != "onsite":
            loc_conds.append(models.ScrapedJob.work_type == "remote")
        query = query.filter(or_(*loc_conds))

    # Date filter — prefer posted_at (actual post date), fall back to scraped_at
    if since_date:
        try:
            cutoff = datetime.strptime(since_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
            query = query.filter(
                or_(
                    models.ScrapedJob.posted_at >= cutoff,
                    and_(
                        models.ScrapedJob.posted_at.is_(None),
                        models.ScrapedJob.scraped_at >= cutoff,
                    ),
                )
            )
        except Exception:
            pass

    total = query.count()
    jobs = (
        query.order_by(models.ScrapedJob.scraped_at.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )

    profile = db.query(models.UserProfile).first()
    resume_text = profile.resume_text or "" if profile else ""
    skills = profile.skills or [] if profile else []

    return {
        "jobs": [_job_to_dict(j, resume_text, skills) for j in jobs],
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": max(1, -(-total // per_page)),  # ceiling division
    }


@app.post("/api/scrape")
def trigger_scrape(filters: dict, db: Session = Depends(get_db)):
    try:
        all_jobs, errors = run_all_scrapers(filters)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Scraper failed: {exc}")

    # ── Role filter (strict — no fallback) ───────────────────────────────────
    roles = [r.lower().strip() for r in filters.get("roles", []) if r.strip()]

    def _matches_roles(job: dict) -> bool:
        if not roles:
            return True
        title = (job.get("title") or "").lower()
        tags  = " ".join(job.get("tags") or []).lower()
        desc  = (job.get("description") or "")[:600].lower()
        combined = f"{title} {tags} {desc}"
        for role in roles:
            if role in combined:
                return True
            words = [w for w in role.split() if len(w) > 2]
            if words and all(w in f"{title} {tags}" for w in words):
                return True
        return False

    if roles:
        all_jobs = [j for j in all_jobs if _matches_roles(j)]

    # ── Location filter (strict — remote jobs always included) ───────────────
    locations = [loc.lower().strip() for loc in filters.get("locations", []) if loc.strip()]
    work_type_filter = filters.get("work_type", "any")

    def _matches_location(job: dict) -> bool:
        if not locations:
            return True
        job_loc  = (job.get("location") or "").lower()
        job_work = (job.get("work_type") or "").lower()
        # Remote jobs are location-agnostic; only exclude them when user wants onsite only
        if work_type_filter != "onsite" and ("remote" in job_loc or job_work == "remote"):
            return True
        return any(loc in job_loc for loc in locations)

    if locations:
        all_jobs = [j for j in all_jobs if _matches_location(j)]

    # ── Date filter — drop jobs older than since_date ─────────────────────────
    since_date_str = filters.get("since_date")
    if since_date_str:
        try:
            cutoff = datetime.strptime(since_date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
            kept = []
            for j in all_jobs:
                pd = _parse_date(j.get("date_posted", ""))
                if pd is None or pd >= cutoff:   # include jobs with no parseable date
                    kept.append(j)
            all_jobs = kept
        except Exception:
            pass

    # ── Deduplicate within this batch by URL ──────────────────────────────────
    seen_urls: set = set()
    unique_jobs = []
    for job_data in all_jobs:
        url = (job_data.get("url") or "").strip()
        if url and url not in seen_urls:
            seen_urls.add(url)
            unique_jobs.append(job_data)

    new_count = 0
    for job_data in unique_jobs:
        url = (job_data.get("url") or "").strip()
        if db.query(models.ScrapedJob.id).filter(models.ScrapedJob.url == url).first():
            continue
        raw_date = job_data.get("date_posted", "")
        try:
            db.add(
                models.ScrapedJob(
                    title=job_data.get("title", ""),
                    company=job_data.get("company", ""),
                    location=job_data.get("location", ""),
                    description=job_data.get("description", ""),
                    url=url,
                    source=job_data.get("source", ""),
                    job_type=job_data.get("job_type", "full-time"),
                    work_type=job_data.get("work_type", "remote"),
                    salary=job_data.get("salary", ""),
                    date_posted=raw_date,
                    posted_at=_parse_date(raw_date),
                    tags=job_data.get("tags", []),
                )
            )
            db.flush()   # catch constraint errors per-row, not per-batch
            new_count += 1
        except Exception:
            db.rollback()  # discard just this row, keep going

    try:
        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"DB commit error: {exc}")

    return {
        "success": True,
        "new_jobs": new_count,
        "total_fetched": len(all_jobs),
        "errors": errors,
    }


@app.delete("/api/jobs/clear")
def clear_scraped_jobs(db: Session = Depends(get_db)):
    count = db.query(models.ScrapedJob).count()
    db.query(models.ScrapedJob).delete()
    db.commit()
    return {"deleted": count}


# ── Manual Tracker ─────────────────────────────────────────────────────────────

@app.get("/api/tracker")
def get_tracked_jobs(
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(models.TrackedJob)
    if status:
        query = query.filter(models.TrackedJob.status == status)
    jobs = query.order_by(models.TrackedJob.created_at.desc()).all()
    return [_tracked_to_dict(j) for j in jobs]


@app.post("/api/tracker", status_code=201)
def create_tracked_job(body: dict, db: Session = Depends(get_db)):
    if not body.get("title"):
        raise HTTPException(status_code=422, detail="title is required")

    job = models.TrackedJob(
        title=body.get("title", ""),
        company=body.get("company", ""),
        salary_range=body.get("salary_range", ""),
        job_url=body.get("job_url", ""),
        notes=body.get("notes", ""),
        date_applied=body.get("date_applied", ""),
        status=body.get("status", "to_apply"),
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return _tracked_to_dict(job)


@app.put("/api/tracker/{job_id}")
def update_tracked_job(job_id: int, body: dict, db: Session = Depends(get_db)):
    job = db.query(models.TrackedJob).filter(models.TrackedJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    allowed = {"title", "company", "salary_range", "job_url", "notes", "date_applied", "status"}
    for key, value in body.items():
        if key in allowed:
            setattr(job, key, value)

    db.commit()
    db.refresh(job)
    return _tracked_to_dict(job)


@app.delete("/api/tracker/{job_id}")
def delete_tracked_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(models.TrackedJob).filter(models.TrackedJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    db.delete(job)
    db.commit()
    return {"deleted": job_id}


@app.post("/api/tracker/clone/{scraped_id}", status_code=201)
def clone_to_tracker(scraped_id: int, db: Session = Depends(get_db)):
    scraped = db.query(models.ScrapedJob).filter(models.ScrapedJob.id == scraped_id).first()
    if not scraped:
        raise HTTPException(status_code=404, detail="Scraped job not found")

    existing = (
        db.query(models.TrackedJob)
        .filter(
            models.TrackedJob.job_url == scraped.url,
            models.TrackedJob.title == scraped.title,
        )
        .first()
    )
    if existing:
        return {**_tracked_to_dict(existing), "already_exists": True}

    job = models.TrackedJob(
        title=scraped.title,
        company=scraped.company,
        salary_range=scraped.salary or "",
        job_url=scraped.url,
        notes=f"Scraped from {scraped.source}",
        date_applied="",
        status="to_apply",
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return {**_tracked_to_dict(job), "already_exists": False}


# ── Profile ────────────────────────────────────────────────────────────────────

@app.get("/api/profile")
def get_profile(db: Session = Depends(get_db)):
    profile = db.query(models.UserProfile).first()
    if not profile:
        return {"resume_text": "", "skills": []}
    return {"resume_text": profile.resume_text or "", "skills": profile.skills or []}


@app.post("/api/profile")
def save_profile(body: dict, db: Session = Depends(get_db)):
    profile = db.query(models.UserProfile).first()
    if not profile:
        profile = models.UserProfile()
        db.add(profile)
    profile.resume_text = body.get("resume_text", "")
    profile.skills = body.get("skills", [])
    db.commit()
    return {"success": True}


# ── Analytics ──────────────────────────────────────────────────────────────────

@app.get("/api/analytics")
def get_analytics(db: Session = Depends(get_db)):
    tracked = db.query(models.TrackedJob).all()

    status_counts = Counter(j.status for j in tracked)

    apps_by_date: dict = defaultdict(int)
    for j in tracked:
        if j.date_applied and j.status != "to_apply":
            key = j.date_applied[:10] if len(j.date_applied) >= 10 else j.date_applied
            apps_by_date[key] += 1

    applied = sum(1 for j in tracked if j.status in ("applied", "interviewing", "offer", "rejected"))
    interviewing = sum(1 for j in tracked if j.status in ("interviewing", "offer"))
    offered = sum(1 for j in tracked if j.status == "offer")
    rejected = sum(1 for j in tracked if j.status == "rejected")

    interview_rate = round((interviewing / applied * 100) if applied else 0, 1)
    offer_rate = round((offered / applied * 100) if applied else 0, 1)
    rejection_rate = round((rejected / applied * 100) if applied else 0, 1)

    # Jobs per source
    source_rows = (
        db.query(models.ScrapedJob.source, func.count(models.ScrapedJob.id))
        .group_by(models.ScrapedJob.source)
        .all()
    )
    scraped_by_source = {row[0]: row[1] for row in source_rows}

    return {
        "total_tracked": len(tracked),
        "total_scraped": db.query(models.ScrapedJob).count(),
        "status_counts": {
            "to_apply": status_counts.get("to_apply", 0),
            "applied": status_counts.get("applied", 0),
            "interviewing": status_counts.get("interviewing", 0),
            "offer": status_counts.get("offer", 0),
            "rejected": status_counts.get("rejected", 0),
        },
        "apps_by_date": dict(sorted(apps_by_date.items())),
        "interview_rate": interview_rate,
        "offer_rate": offer_rate,
        "rejection_rate": rejection_rate,
        "applied_count": applied,
        "interviewed_count": interviewing,
        "offered_count": offered,
        "scraped_by_source": scraped_by_source,
    }
