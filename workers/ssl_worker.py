import requests
import sys
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

def get_leads_to_check(limit=50):
    # Simplified fetch for GitHub Actions (no custom DictCursor needed if using basic psycopg2)
    import psycopg2
    conn = psycopg2.connect(DATABASE_URL)
    cur = conn.cursor()
    cur.execute("""
        SELECT id, domain FROM leads 
        WHERE domain IS NOT NULL AND domain != ''
        ORDER BY id DESC LIMIT %s
    """, (limit,))
    rows = cur.fetchall()
    conn.close()
    return rows

def check_ssl(domain):
    import ssl
    import socket
    import datetime
    
    hostname = domain.replace("https://", "").replace("http://", "").split("/")[0]
    context = ssl.create_default_context()
    try:
        with socket.create_connection((hostname, 443), timeout=5) as sock:
            with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
                expire_str = cert['notAfter']
                expire_dt = datetime.datetime.strptime(expire_str, '%b %d %H:%M:%S %Y %Z')
                return expire_dt
    except:
        return None

def run():
    leads = get_leads_to_check(100)
    import psycopg2
    conn = psycopg2.connect(DATABASE_URL)
    cur = conn.cursor()
    
    for lead_id, domain in leads:
        print(f"Checking SSL for {domain}...")
        expiry = check_ssl(domain)
        if expiry:
            import json
            payload = json.dumps({"expiry": expiry.isoformat()})
            cur.execute("""
                INSERT INTO lead_signals (lead_id, signal_type, payload)
                VALUES (%s, 'ssl.expiry', %s)
            """, (lead_id, payload))
            conn.commit()
    conn.close()

if __name__ == "__main__":
    run()
