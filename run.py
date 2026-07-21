# run.py — temporary test script for Phase 1
from app.gmail_client import fetch_recent_emails

emails = fetch_recent_emails(max_results=5)

for e in emails:
    print(f"From:    {e['sender']}")
    print(f"Subject: {e['subject']}")
    print(f"Body preview: {e['body'][:200]}")
    print("-" * 50)
