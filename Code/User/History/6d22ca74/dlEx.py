import subprocess, os, json, re
from datetime import datetime, timezone
from xml.etree import ElementTree as ET

import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

CSV_FILE = "jobs.csv"
RESUME_FILE = "resume.json"
FEEDS = [
    "https://weworkremotely.com/remote-jobs.rss",
    "https://himalayas.app/jobs/rss",
    "https://www.realworkfromanywhere.com/rss.xml",
    "https://rss.app/feeds/0bUVsJgEz3RTTsKm.xml",
]

# THE UNIVERSAL TIMESTAMP: One ID for the entire run
################################
current_run_ts = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

# Initialize hit counter for logging
new_hits = 0

# Load Resume Skills, Constraints & Preferences
with open(RESUME_FILE, "r") as f:
    resume = json.load(f)
    target_roles = [s.lower() for s in resume["target_roles"]]
    logger.debug(f"{target_roles=}")
    skills = [s.lower() for s in resume["technical_skills"]["skills"]]
    logger.debug(f"{skills=}")
    prefs = resume["personal_info"]["preferences"]
    logger.debug(f"{prefs=}")
    loc = resume["personal_info"]["location"]
    my_city, my_country = loc.get("city", "").lower(), loc.get("country", "").lower()


def clean_text(text):
    if not text:
        return ""
    clean = re.sub(r"<[^>]+>", " ", text)
    return " ".join(clean.split()).replace(",", " ")


# Fetch Existing Job Posting Links From the CSV
existing_links = set()
if os.path.exists(CSV_FILE):
    with open(CSV_FILE, "r", encoding="utf-8") as f:
        existing_links = {line.strip().split(",")[-1] for line in f if "," in line}

# Initialize CSV File if Doesn't Exist
if not os.path.exists(CSV_FILE):
    with open(CSV_FILE, "w", encoding="utf-8") as f:
        f.write("time,title,description,link\n")

# Parse RSS URLs
for url in FEEDS:
    try:
        xml_raw = subprocess.check_output(f'curl -sL "{url}"', shell=True, text=True)
        root = ET.fromstring(xml_raw)
        items = root.findall(".//{*}item")

        for item in items:
            link = item.findtext(".//{*}link")
            if not link or link in existing_links:
                continue

            title = (item.findtext(".//{*}title") or "").lower()
            logger.debug(f"{title=}")
            raw_desc = (
                item.findtext(".//{*}description")
                or item.findtext(".//{*}content")
                or ""
            ).lower()
            location_context = title + " " + raw_desc[:300]

            # FILTER 1: LOCATION (Remote/Local check)
            is_remote = any(
                re.search(rf"\b{word}\b", location_context)
                for word in ["remote", "anywhere", "wfh"]
            )
            is_local = my_city in location_context or my_country in location_context
            regions = [
                "us",
                "usa",
                "united states",
                "uk",
                "united kingdom",
                "canada",
                "europe",
                "americas",
            ]
            lockouts = [f"{r} only" for r in regions if r != my_country]
            lockouts += [f"remote {r}" for r in regions if r != my_country]
            is_locked_out = any(lock in location_context for lock in lockouts)

            location_ok = False
            if prefs.get("relocation", False):
                location_ok = True
            else:
                if prefs.get("remote") and is_remote and not is_locked_out:
                    location_ok = True
                if prefs.get("hybrid") and is_local:
                    location_ok = True

            if not location_ok:
                continue

            # FILTER 2: Titles
            if any(s in (title) for s in target_roles):
                safe_title = clean_text(item.findtext(".//{*}title"))
                safe_desc = clean_text(raw_desc)[:1500]
                with open(CSV_FILE, "a", encoding="utf-8") as f:
                    f.write(f"{current_run_ts},{safe_title},{safe_desc},{link}\n")
                existing_links.add(link)
                new_hits += 1  # Increment hits

            # # FILTER 2: TECHNICAL SKILLS
            # if any(s in (title) for s in skills):
            #     safe_title = clean_text(item.findtext(".//{*}title"))
            #     safe_desc = clean_text(raw_desc)[:1500]

            #     with open(CSV_FILE, "a", encoding="utf-8") as f:
            #         f.write(f"{current_run_ts},{safe_title},{safe_desc},{link}\n")

            #     existing_links.add(link)
            #     new_hits += 1  # Increment hits
    except:
        continue

# STRATEGIC AUDIT PRINT
if new_hits > 0:
    print(f"Jobs: Found and added {new_hits} new technical listings.")
else:
    print("Jobs: No new matches found in this sweep.")
