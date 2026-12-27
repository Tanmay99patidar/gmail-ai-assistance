# Gmail AI Assistant
#### Video Demo: <URL https://youtu.be/pRgsa_hqWbg>
#### Description:

Gmail AI Assistant is an autonomous background agent that reads my inbox, uses a large language model to work out what each email is about, and turns the important ones into Google Calendar events without me doing anything. I built it because my university inbox is flooded with placement offers, internship links, hackathon registrations, assignment notices and event invitations, and the deadlines buried inside them are easy to miss. Instead of a chat tool I have to remember to open, this is a program that wakes up every 15 minutes, finds new email, classifies it, extracts any deadline, checks any links, and drops a reminder into my calendar. A small Flask dashboard lets me see what the agent has done, but the real interface is Google Calendar itself.

## How it works

Every 15 minutes the scheduler runs one pipeline:

1. Fetch the 10 most recent inbox emails through the Gmail API.
2. Drop every email whose ID is already in the database, so only new mail is processed and no API calls are wasted on old mail.
3. Send each new email to an LLM, which returns a category (`internship`, `university` or `general`), a two-sentence summary, a deadline and a list of links.
4. Save the result in SQLite.
5. For internship emails, check whether each link is still reachable.
6. If a deadline was found, create an all-day Google Calendar event with reminders and save the event ID so it is never created twice.

## What each file does

- **`run.py`** is the entry point. It builds the Flask app, starts the background scheduler, and serves the dashboard on port 5000. One command starts everything.
- **`app/__init__.py`** is the Flask application factory. It initialises the database and registers the routes.
- **`app/routes.py`** defines the dashboard pages (`/`, `/internships`, `/university`, `/general`, `/calendar`) and JSON endpoints (`/api/emails`, `/api/stats`, `/api/emails/<category>`) that read from SQLite.
- **`app/models.py`** holds the SQLite schema and every database helper. There are three tables: `emails` (one row per processed email), `links` (each URL found, with an active/dead flag) and `events` (the calendar events created). Foreign keys tie links and events back to their email.
- **`app/gmail_client.py`** handles Google OAuth and fetches emails. It stores the login token in `token.json`, refreshes it automatically, walks the nested MIME structure of each message to find the plain-text body, and truncates long bodies to save tokens.
- **`app/ai_classifier.py`** builds the prompt and calls the LLM. It asks for a strict JSON object, validates the reply, falls back to `general` if the model returns an unknown category, and retries once on a rate-limit error.
- **`app/calendar_client.py`** parses the deadline string into a date and creates the Google Calendar event, colour-coded by category.
- **`app/link_checker.py`** tests whether a URL still responds, so an expired application link is flagged instead of trusted.
- **`app/scheduler.py`** wires the steps above into one pipeline and runs it on a 15-minute interval using APScheduler, with the first run happening immediately at startup.
- **`app/templates/`** contains the Jinja templates for the dashboard.
- **`requirements.txt`** lists the Python dependencies.

## Design choices

**A background agent with a small web dashboard.** My first plan was a Chrome extension, then a full web app. I realised the thing I actually want is for nothing to need opening: the useful output is an event appearing in my calendar. So the core is a scheduled agent, and Flask is a thin read-only status view over the same SQLite database. The JSON endpoints also leave room for a browser extension later.

**SQLite.** The project is single-user and runs locally, so a hosted database like Supabase would add setup and a network dependency for no benefit. SQLite also makes deduplication simple: an email ID is the primary key.

**Filtering before classifying.** An early version classified all 10 emails on every run and skipped duplicates afterwards. That burned free-tier quota on mail it had already seen. Checking the database first means most runs make zero LLM calls.

**Changing LLM providers.** I tried NVIDIA's free API (frequent 503s, and the reasoning model was very slow), Gemini's free tier (the quota for the model I picked was zero), and a local Ollama model on a friend's RTX 4050. I settled on Groq's free tier because it is fast, needs no card, and speaks the OpenAI chat format. Because the client uses the OpenAI SDK with a configurable base URL, switching providers took a few lines each time, which is why the model call lives in its own module.

**Robust structured output.** LLMs sometimes return broken JSON. I use the API's JSON mode, give the model a large enough token limit that replies are not cut off mid-string, tell it today's date so "5th December" resolves to the correct year, and validate every field before saving, so one bad response cannot crash a run.

**Link checking.** Many sites reject bare `HEAD` requests or unknown user agents, which made live pages look dead. The checker sends a browser-like user agent, falls back to `GET`, and treats "forbidden" or "rate limited" responses as proof the page exists.

**Secrets.** API keys come from environment variables, and `credentials.json`, `token.json` and `database.db` are excluded through `.gitignore`.

## Setup

1. Create a Google Cloud project, enable the Gmail and Google Calendar APIs, configure the OAuth consent screen with your own account as a test user, and download an OAuth desktop client file as `credentials.json` in the project root.
2. Get a free API key from Groq and run `export GROQ_API_KEY='your-key'`.
3. Run `pip install -r requirements.txt`, then `python run.py`. A browser window opens the first time for Google login.
4. Open `http://localhost:5000` to see the dashboard.

## Limitations and future work

It supports one user, and events are all-day rather than timed. Deadlines the model cannot resolve to a date are skipped, and I only look at the 10 newest emails per run. Next steps I would like to take are timed events, a daily digest message, multi-user support with per-user OAuth tokens stored in the database, and a Chrome extension that shows summaries inside Gmail.

## Use of AI tools

As the course permits for the final project, I used Claude as a coding helper for boilerplate, debugging and reviewing my design. The design decisions, the testing, and the debugging of the API and rate-limit problems described above are mine, and AI-assisted code is marked in comments at the top of each file.
