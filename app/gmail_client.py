# app/gmail_client.py
# Handles Gmail OAuth login and fetching emails
# AI-assisted boilerplate; logic written by me — Tanmay

import os
import base64
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# If you change these scopes, delete token.json and re-authenticate
SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/calendar'
]

def get_gmail_service():
    """Authenticate and return a Gmail API service object."""
    creds = None

    # token.json stores the user's access/refresh tokens after first login
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)

    # If no valid credentials, prompt user to log in
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        # Save credentials for next run
        with open('token.json', 'w') as token:
            token.write(creds.to_json())

    return build('gmail', 'v1', credentials=creds)


def fetch_recent_emails(max_results=20):
    """Fetch the most recent emails from inbox. Returns list of dicts."""
    service = get_gmail_service()
    results = service.users().messages().list(
        userId='me',
        labelIds=['INBOX'],
        maxResults=max_results
    ).execute()

    messages = results.get('messages', [])
    emails = []

    for msg in messages:
        # Fetch full message details
        full_msg = service.users().messages().get(
            userId='me',
            id=msg['id'],
            format='full'
        ).execute()

        headers = full_msg['payload']['headers']

        # Extract subject and sender from headers
        subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
        sender  = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown')

        # Extract plain text body
        body = extract_body(full_msg['payload'])

        emails.append({
            'id': msg['id'],
            'subject': subject,
            'sender': sender,
            'body': body[:3000]  # Limit to 3000 chars to save AI tokens
        })

    return emails


def extract_body(payload):
    """Recursively extract plain text body from email payload."""
    if payload.get('mimeType') == 'text/plain':
        data = payload.get('body', {}).get('data', '')
        return base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')

    # If multipart, check each part recursively
    for part in payload.get('parts', []):
        result = extract_body(part)
        if result:
            return result

    return ''
