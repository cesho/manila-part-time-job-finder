# Manila Part-Time Job Finder — Gmail + Google Sheets

## Overview
Python searches public Google News RSS results for part-time opportunities in
Manila / Metro Manila and remote Philippines roles. Google Apps Script deduplicates
results, writes new jobs to a Google Sheet, and emails a digest through Gmail.

## Limitations
- RSS search is a discovery method, not an official API for job boards. Coverage
  is incomplete and indexing can be delayed.
- Listings can be expired or misclassified. Verify every job with the employer.
- No login, private-page scraping, or access-control bypass is performed.
- Google Apps Script / Gmail have free quotas that Google may change.
- Your computer must be on and online at the scheduled time.

## A. Set up Google Apps Script
1. Sign in to the Google account that should receive the emails.
2. Visit https://script.google.com/ and create a New project.
3. Replace the contents of Code.gs with `google_apps_script/Code.gs` from this ZIP.
4. Edit the two constants at the top:
   - NOTIFICATION_EMAIL = your Gmail address.
   - SHARED_SECRET = a long random secret (at least 32 characters). Make your own.
5. Save. Select `setup` from the function dropdown and click Run.
6. Approve Google permissions. A spreadsheet is created automatically.
7. Open the Apps Script execution log to find the spreadsheet URL.
8. Deploy > New deployment > select Web app.
9. Execute as: Me. Who has access: Anyone. Deploy and authorize if asked.
10. Copy the deployed URL ending in `/exec`. Do not use the `/dev` URL.

The endpoint is reachable publicly but rejects requests without the matching
shared secret. Keep the URL and secret private. If the secret leaks, replace it
in both places and update/redeploy the web app.

## B. Install Python
Requires Python 3.10+.

```bash
cd manila_job_finder_gmail_sheets
python3 -m venv .venv
source .venv/bin/activate
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env`:
```env
APPS_SCRIPT_URL=https://script.google.com/macros/s/YOUR_DEPLOYMENT_ID/exec
SHARED_SECRET=the_same_secret_as_in_Code_gs
```

The email address is set in Apps Script, not in `.env`.

## C. Test and run
```bash
python job_finder.py
```
The first run may add multiple matching listings and send a larger digest.
Subsequent runs only email new unique URLs. If there are no new jobs, no email
is sent. The scan output includes the spreadsheet URL.

## D. Schedule daily at 8 AM Manila time (Mac/Linux)
Find the absolute project path, then run `crontab -e` and add:

```cron
CRON_TZ=Asia/Manila
0 8 * * * cd /ABSOLUTE/PATH/manila_job_finder_gmail_sheets && .venv/bin/python job_finder.py >> job_finder.log 2>&1
```

If your cron does not support CRON_TZ, configure your machine timezone or use
the equivalent local time. Your computer must be awake and connected.

### Windows Task Scheduler
Create a daily task at 8:00 AM. Program: full path to `.venv\\Scripts\\python.exe`.
Arguments: full path to `job_finder.py`. Start in: project folder.

## Free components
Python, local SQLite (standard library), Google Apps Script, Google Sheets, Gmail
within current free quotas, Google News RSS (no API key), cron / Task Scheduler.
No paid hosting, SMTP app password, Telegram, or Google Cloud service account.

## Troubleshooting
- Unauthorized: shared secret mismatch.
- Run setup() first: run `setup` in Apps Script and check execution log.
- HTML instead of JSON: ensure deployed `/exec` URL, not editor or `/dev` URL.
- Permission errors: web app must execute as Me; authorize the script.
- No email: only new unique listings trigger email. Check Apps Script executions,
  Gmail Spam, and current Google quotas.
- No results: broaden queries in job_finder.py or increase LOOKBACK_DAYS in .env.

## Safety
Never publish `.env` or the Apps Script secret. Be cautious of job offers asking
for upfront fees, deposits, banking credentials, or identity documents before
employer verification.
