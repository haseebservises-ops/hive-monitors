import feedparser
import sys
import os
import urllib.parse
from logger import get_logger
from database import get_connection, log_lead

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from workers import fire_trigger

log = get_logger("News_Worker")

# Target keywords
QUERIES = [
    '"new med spa" opening Texas',
    '"new med spa" opening Florida',
    '"new med spa" opening California',
    '"aesthetic clinic" opening'
]

def run_news_worker():
    log.info("News Worker: Checking Google News for new Med Spa openings...")
    
    for query in QUERIES:
        # Google News RSS URL
        encoded_query = urllib.parse.quote(query)
        rss_url = f"https://news.google.com/rss/search?q={encoded_query}&hl=en-US&gl=US&ceid=US:en"
        
        feed = feedparser.parse(rss_url)
        log.info(f"Found {len(feed.entries)} articles for query: {query}")
        
        for entry in feed.entries:
            title = entry.title
            link = entry.link
            
            # Simple heuristic: If title contains 'opening' or 'announced'
            if any(word in title.lower() for word in ["opening", "announced", "launch", "coming soon"]):
                log.info(f"✨ Potential New Med Spa: {title}")
                
                # Log as a lead first
                # We don't have the domain yet, but we'll log the source
                success = log_lead(
                    name=title[:100], 
                    source="Google News", 
                    contact_info=link, 
                    score="Hot",
                    status="New"
                )
                
                if success:
                    # Find the newly created lead ID (latest from Google News)
                    conn = get_connection()
                    cur = conn.cursor()
                    cur.execute("SELECT id FROM leads WHERE source = 'Google News' ORDER BY id DESC LIMIT 1")
                    row = cur.fetchone()
                    if row:
                        lead_id = row[0]
                        fire_trigger(
                            lead_id=lead_id,
                            trigger_type="new_business_opening",
                            severity=10, # Highest priority: They have NO systems yet!
                            payload={"article_title": title, "article_url": link}
                        )
                    conn.close()

if __name__ == "__main__":
    run_news_worker()
