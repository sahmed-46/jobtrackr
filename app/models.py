from sqlalchemy import Column, Integer, String, Text, DateTime, JSON
from sqlalchemy.sql import func
from .database import Base


class ScrapedJob(Base):
    __tablename__ = "scraped_jobs"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    company = Column(String(255), default="")
    location = Column(String(255), default="")
    description = Column(Text, default="")
    url = Column(String(1000), unique=True, index=True)
    source = Column(String(100), default="")
    job_type = Column(String(50), default="full-time")   # full-time, part-time, contract
    work_type = Column(String(50), default="remote")     # remote, hybrid, onsite
    salary = Column(String(200), default="")
    date_posted = Column(String(100), default="")
    posted_at   = Column(DateTime, nullable=True)          # parsed from date_posted
    scraped_at  = Column(DateTime, server_default=func.now())
    tags = Column(JSON, default=list)


class TrackedJob(Base):
    __tablename__ = "tracked_jobs"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    company = Column(String(255), default="")
    salary_range = Column(String(200), default="")
    job_url = Column(String(1000), default="")
    notes = Column(Text, default="")
    date_applied = Column(String(100), default="")
    status = Column(String(50), default="to_apply")  # to_apply, applied, interviewing, offer, rejected
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    resume_text = Column(Text, default="")
    skills = Column(JSON, default=list)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
