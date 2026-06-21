import concurrent.futures
from .remoteok import scrape_remoteok
from .weworkremotely import scrape_weworkremotely
from .arbeitnow import scrape_arbeitnow
from .hackernews import scrape_hackernews
from .jobicy import scrape_jobicy
from .remotive import scrape_remotive
from .linkedin import scrape_linkedin
from .dice import scrape_dice
from .themuse import scrape_themuse
from .yc_jobs import scrape_yc_jobs
from .ziprecruiter import scrape_ziprecruiter
from .workingnomads import scrape_workingnomads
from .devto import scrape_devto
from .remoteco import scrape_remoteco
from .indeed import scrape_indeed
from .authenticjobs import scrape_authenticjobs
from .levelsfyi import scrape_levelsfyi
from .builtin import scrape_builtin

SCRAPERS = [
    ("RemoteOK",       scrape_remoteok),
    ("WeWorkRemotely", scrape_weworkremotely),
    ("Arbeitnow",      scrape_arbeitnow),
    ("HackerNews",     scrape_hackernews),
    ("Jobicy",         scrape_jobicy),
    ("Remotive",       scrape_remotive),
    ("LinkedIn",       scrape_linkedin),
    ("Dice",           scrape_dice),
    ("The Muse",       scrape_themuse),
    ("YC Jobs",        scrape_yc_jobs),
    # ZipRecruiter returns 403 — kept as import but removed from active rotation
    ("WorkingNomads",  scrape_workingnomads),
    ("dev.to",         scrape_devto),
    ("Remote.co",      scrape_remoteco),
    ("Indeed",         scrape_indeed),
    ("AuthenticJobs",  scrape_authenticjobs),
    ("Levels.fyi",     scrape_levelsfyi),
    ("Built In",       scrape_builtin),
]


def run_all_scrapers(filters: dict) -> tuple:
    all_jobs: list = []
    errors: list = []

    # Use shutdown(wait=False) so hung threads never block the response.
    # Each future also gets an individual 30 s deadline via future.result(timeout=).
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=16)
    try:
        future_to_name = {
            executor.submit(fn, filters): name
            for name, fn in SCRAPERS
        }
        for future in concurrent.futures.as_completed(future_to_name, timeout=60):
            name = future_to_name[future]
            try:
                jobs = future.result(timeout=30)
                all_jobs.extend(jobs)
                print(f"[{name}] fetched {len(jobs)} jobs")
            except concurrent.futures.TimeoutError:
                errors.append(f"{name}: timed out")
                print(f"[{name}] timed out")
            except Exception as exc:
                errors.append(f"{name}: {exc}")
                print(f"[{name}] error: {exc}")
    except concurrent.futures.TimeoutError:
        errors.append("Overall scrape timeout after 60 s")
        print("[Scrapers] overall timeout — returning partial results")
    finally:
        # Don't wait for stalled threads; let them die in the background.
        executor.shutdown(wait=False)

    return all_jobs, errors
