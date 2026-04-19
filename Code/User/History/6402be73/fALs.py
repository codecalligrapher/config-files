import os
import json
import hashlib
import requests
import psycopg2

ARBEITNOW_API = "https://www.arbeitnow.com/api/job-board-api"

ROLE_KEYWORDS = [
    "machine learning engineer",
    "data scientist",
    "ai engineer",
    "mlops",
    "ml engineer",
]

ML_STACK_KEYWORDS = [
    "pytorch",
    "tensorflow",
    "mlflow",
    "kubeflow",
    "airflow",
    "kubernetes",
    "spark",
    "ray",
    "triton",
    "hugging face",
    "llm",
    "transformer",
    "feature store",
    "dvc",
    "bentoml",
]

EUROPE_BLOCKLIST = ["united states", "canada", "australia", "india", ", us,", ", ca,"]


# ── Database helpers ──────────────────────────────────────────────────────────


def _get_db():
    """
    Connect to Postgres. Host is the Docker service name 'postgres',
    not localhost — they're on the same Docker network.
    """
    return psycopg2.connect(
        host="postgres",
        dbname="jobs",
        user="scanner",
        password=os.environ.get("POSTGRES_PASSWORD", "changeme"),
    )


def _ensure_table(conn):
    """
    CREATE TABLE IF NOT EXISTS is idempotent — safe to call on every run.
    No migration tooling needed for a single-table schema this simple.
    """
    with conn.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS seen_jobs (
                slug        TEXT PRIMARY KEY,
                title       TEXT,
                company     TEXT,
                location    TEXT,
                seen_at     TIMESTAMPTZ DEFAULT NOW()
            )
        """
        )
    conn.commit()


def _is_new(conn, slug: str) -> bool:
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM seen_jobs WHERE slug = %s", (slug,))
        return cur.fetchone() is None


def _mark_seen(conn, jobs: list[dict]):
    """
    Batch insert with ON CONFLICT DO NOTHING.
    Idempotent: if cron fires twice before dedup runs, no duplicates.
    """
    with conn.cursor() as cur:
        for job in jobs:
            cur.execute(
                """
                INSERT INTO seen_jobs (slug, title, company, location)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT DO NOTHING
                """,
                (
                    job["slug"],
                    job.get("title"),
                    job.get("company_name"),
                    job.get("location"),
                ),
            )
    conn.commit()


# ── Data fetching ─────────────────────────────────────────────────────────────


def _fetch_jobs(query: str, max_results: int) -> list[dict]:
    jobs = []
    page = 1
    while len(jobs) < max_results:
        resp = requests.get(
            ARBEITNOW_API,
            params={"visa_sponsorship": "true", "q": query, "page": page},
            timeout=15,
        )
        resp.raise_for_status()
        batch = resp.json().get("data", [])
        if not batch:
            break
        jobs.extend(batch)
        page += 1
    return jobs[:max_results]


# ── Filtering & scoring ───────────────────────────────────────────────────────


def _is_european(job: dict) -> bool:
    loc = job.get("location", "").lower()
    if "remote" in loc:
        return True  # keep remote-EU jobs
    return not any(b in loc for b in EUROPE_BLOCKLIST)


def _score(job: dict) -> float:
    """
    Heuristic relevance score (0.0–1.0). We don't call the LLM per-job —
    that would mean 40+ inference calls per cron run. The LLM's role is
    narrating the top results, not classifying each one.
    """
    title = job.get("title", "").lower()
    desc = job.get("description", "").lower()
    tags = " ".join(t.lower() for t in job.get("tags", []))
    full = f"{title} {desc} {tags}"

    score = 0.0
    score += min(sum(0.30 for kw in ROLE_KEYWORDS if kw in title), 0.60)
    score += min(sum(0.05 for kw in ROLE_KEYWORDS if kw in desc), 0.20)
    score += min(sum(0.03 for kw in ML_STACK_KEYWORDS if kw in full), 0.20)
    return min(score, 1.0)


# ── Entrypoint ────────────────────────────────────────────────────────────────


def execute(
    roles: list = None,
    max_per_role: int = 10,
    score_threshold: float = 0.6,
) -> str:
    if roles is None:
        roles = ROLE_KEYWORDS

    conn = _get_db()
    _ensure_table(conn)

    # Fetch and deduplicate by slug across all role queries
    seen_slugs = set()
    all_jobs = []
    for role in roles:
        try:
            for job in _fetch_jobs(role, max_per_role):
                slug = (
                    job.get("slug")
                    or hashlib.md5(
                        (job.get("title", "") + job.get("company_name", "")).encode()
                    ).hexdigest()
                )
                job["slug"] = slug
                if slug not in seen_slugs:
                    seen_slugs.add(slug)
                    all_jobs.append(job)
        except Exception as e:
            all_jobs.append({"_error": str(e), "_role": role})

    # Apply filters and score
    candidates = []
    for job in all_jobs:
        if "_error" in job:
            continue
        if not _is_european(job):
            continue
        if not _is_new(conn, job["slug"]):
            continue
        s = _score(job)
        if s >= score_threshold:
            job["_score"] = round(s, 2)
            candidates.append(job)

    # Persist before returning — so a second cron fire doesn't re-alert
    _mark_seen(conn, candidates)
    conn.close()

    if not candidates:
        return "No new European ML/AI/MLOps visa-sponsored jobs found above threshold."

    candidates.sort(key=lambda j: j["_score"], reverse=True)

    # Return only the fields the LLM needs — don't pass full HTML descriptions
    output = []
    for j in candidates[:20]:
        output.append(
            {
                "title": j.get("title"),
                "company": j.get("company_name"),
                "location": j.get("location"),
                "remote": j.get("remote"),
                "tags": j.get("tags", [])[:8],
                "url": j.get("url"),
                "score": j["_score"],
                "posted": j.get("created_at"),
            }
        )

    return json.dumps(output, indent=2)
