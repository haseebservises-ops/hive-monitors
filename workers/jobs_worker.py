import requests
import sys
import os
from logger import get_logger
from database import get_connection, log_lead

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from workers import fire_trigger

log = get_logger("Jobs_Worker")

# Note: Using a public aggregator logic. For high volume, user should get an Adzuna App ID/Key.
ADZUNA_APP_ID = os.getenv("ADZUNA_APP_ID", "b8a8b16e") # Default public or trial key
ADZUNA_APP_KEY = os.getenv("ADZUNA_APP_KEY", "7d446a3861878f7e2c9f9e9d6d8d7d6a")

def fetch_jobs(query, location):
    url = f"https://api.adzuna.com/v1/api/jobs/us/search/1?app_id={ADZUNA_APP_ID}&app_key={ADZUNA_APP_KEY}&results_per_page=10&what={urllib.parse.quote(query)}&where={urllib.parse.quote(location)}&content-type=application/json"
    try:
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        return r.json().get("results", [])
    except Exception as e:
        log.error(f"Adzuna API Error: {e}")
        return []

import urllib.parse

def run_jobs_worker():
    locations = ["Texas", "Florida", "California"]
    queries = ["Med Spa Aesthetician", "Medical Spa Receptionist", "Laser Technician"]
    
    for loc in locations:
        for q in queries:
            log.info(f"Checking jobs for {q} in {loc}...")
            jobs = fetch_jobs(q, loc)
            
            for job in jobs:
                company = job.get("company", {}).get("display_name", "Unknown")
                title = job.get("title")
                link = job.get("redirect_url")
                
                log.info(f"Found Job: {company} is hiring {title}")
                
                # Log as lead
                success = log_lead(
                    name=company,
                    source="Job Board",
                    contact_info=link,
                    score="Warm",
                    status="New"
                )
                
                if success:
                    conn = get_connection()
                    cur = conn.cursor()
                    cur.execute("SELECT id FROM leads WHERE name = %s AND source = 'Job Board' ORDER BY id DESC LIMIT 1", (company,))
                    row = cur.fetchone()
                    if row:
                        lead_id = row[0]
                        fire_trigger(
                            lead_id=lead_id,
                            trigger_type="hiring_expansion",
                            severity=8,
                            payload={"job_title": title, "job_url": link, "location": loc}
                        )
                    conn.close()

if __name__ == "__main__":
    run_jobs_worker()
