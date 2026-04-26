import dns.resolver
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

def get_dns(domain):
    hostname = domain.replace("https://", "").replace("http://", "").split("/")[0]
    records = {"mx": [], "a": []}
    try:
        mx = dns.resolver.resolve(hostname, 'MX')
        records["mx"] = [str(r.exchange) for r in mx]
        a = dns.resolver.resolve(hostname, 'A')
        records["a"] = [str(r) for r in a]
    except: pass
    return records

def run():
    conn = psycopg2.connect(DATABASE_URL)
    cur = conn.cursor()
    cur.execute("SELECT id, domain FROM leads WHERE domain != '' LIMIT 100")
    leads = cur.fetchall()
    
    for lid, dom in leads:
        print(f"Checking DNS for {dom}...")
        res = get_dns(dom)
        if res["mx"] or res["a"]:
            import json
            cur.execute("INSERT INTO lead_signals (lead_id, signal_type, payload) VALUES (%s, 'dns.records', %s)", (lid, json.dumps(res)))
            conn.commit()
    conn.close()

if __name__ == "__main__":
    run()
