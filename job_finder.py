import hashlib, html, logging, os, re, time, sys
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus, urlparse, parse_qsl, urlencode, urlunparse
import feedparser, requests
from dotenv import load_dotenv

load_dotenv()
ENDPOINT = os.getenv("APPS_SCRIPT_URL", "").strip()
SECRET = os.getenv("SHARED_SECRET", "").strip()
DAYS = int(os.getenv("LOOKBACK_DAYS", "14"))
TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "30"))
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO").upper(),
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("manila-job-finder")
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (compatible; ManilaJobFinder/2.0)"

QUERIES = [
    '"part time" jobs Manila Philippines',
    '"part-time" hiring "Metro Manila"',
    '"part time" work Quezon City OR Makati OR Taguig OR Pasig',
    '"part time" remote Philippines hiring',
    '"weekend part time" jobs Manila Philippines',
    '"freelance part time" jobs Metro Manila',
    'site:jobstreet.com.ph "part time" Manila',
    'site:ph.indeed.com "part time" Manila',
    'site:linkedin.com/jobs "part time" Manila Philippines',
    'site:onlinejobs.ph part time Philippines',
]
PART = ("part time", "part-time", "parttime", "weekend", "flexible hours", "casual")
PLACES = ("manila", "metro manila", "quezon city", "makati", "taguig", "pasig",
          "mandaluyong", "pasay", "paranaque", "parañaque", "las pinas", "las piñas",
          "muntinlupa", "marikina", "caloocan", "san juan", "navotas", "malabon",
          "valenzuela", "philippines")
REMOTE = ("remote", "work from home", "wfh", "home-based", "home based")

def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()

def norm_url(url):
    p = urlparse(url)
    q = [(k,v) for k,v in parse_qsl(p.query, keep_blank_values=True)
         if not k.lower().startswith(("utm_", "fbclid", "gclid"))]
    return urlunparse((p.scheme,p.netloc,p.path,p.params,urlencode(q),""))

def recent(s):
    try:
        dt = parsedate_to_datetime(s)
        if dt.tzinfo is None: dt = dt.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc)-dt.astimezone(timezone.utc)).total_seconds() <= DAYS*86400
    except Exception:
        return True

def classify(text):
    t = text.lower()
    r = any(x in t for x in REMOTE)
    local = any(x in t for x in PLACES if x != "philippines")
    return "Remote / Manila area" if r and local else ("Remote" if r else "On-site / location mentioned")

def fetch(q):
    url = "https://news.google.com/rss/search?q=" + quote_plus(q) + "&hl=en-PH&gl=PH&ceid=PH:en"
    for attempt in range(4):
        res = S.get(url, timeout=TIMEOUT)
        if res.status_code != 429:
            res.raise_for_status()
            break
        if attempt == 3:
            res.raise_for_status()
        retry_after = res.headers.get("Retry-After", "")
        try:
            delay = max(0, float(retry_after))
        except ValueError:
            try:
                retry_at = parsedate_to_datetime(retry_after)
                if retry_at.tzinfo is None: retry_at = retry_at.replace(tzinfo=timezone.utc)
                delay = max(0, (retry_at - datetime.now(timezone.utc)).total_seconds())
            except Exception:
                delay = 2 ** (attempt + 1)
        log.warning("Google News rate-limited query; retrying in %.1f seconds", delay)
        time.sleep(delay)
    feed = feedparser.parse(res.content)
    out = []
    for e in feed.entries:
        title, summary = clean(e.get("title","")), clean(e.get("summary",""))
        link, pub = norm_url(e.get("link","")), e.get("published","")
        text = (title+" "+summary).lower()
        if not title or not link or not recent(pub): continue
        if not any(x in text for x in PART) or not any(x in text for x in PLACES): continue
        if any(x in text for x in ("full-time only","full time only","regular full-time")): continue
        src = e.get("source", {})
        source = clean(src.get("title","")) if hasattr(src,"get") else urlparse(link).netloc
        out.append({"title":title[:300],"company_or_source":(source or urlparse(link).netloc)[:200],
                    "location":"Manila / Metro Manila (verify listing)",
                    "work_mode":classify(text),"published":pub[:100],
                    "summary":summary[:1000],"url":link})
    return out

def main():
    if not ENDPOINT or not SECRET:
        raise RuntimeError("Set APPS_SCRIPT_URL and SHARED_SECRET in .env")
    if "YOUR_DEPLOYMENT_ID" in ENDPOINT:
        raise RuntimeError("Replace YOUR_DEPLOYMENT_ID in APPS_SCRIPT_URL with the deployed Apps Script URL ending in /exec")
    unique = {}
    for i,q in enumerate(QUERIES,1):
        try:
            jobs=fetch(q)
            for j in jobs:
                unique[hashlib.sha256(j["url"].lower().encode()).hexdigest()] = j
            log.info("Query %s/%s returned %s matches",i,len(QUERIES),len(jobs))
        except Exception as ex:
            log.warning("Query failed (%s): %s",q,ex)
        time.sleep(1)
    payload={"secret":SECRET,"jobs":list(unique.values()),
             "run_at":datetime.now().astimezone().isoformat()}
    response=S.post(ENDPOINT,json=payload,timeout=TIMEOUT); response.raise_for_status()
    result=response.json()
    if not result.get("ok"): raise RuntimeError(str(result))
    print("Scanned %d matches; added %d new rows." %
          (result.get("received_count",0),result.get("new_count",0)))
    print("Google Sheet: "+result.get("spreadsheet_url",""))

if __name__=="__main__":
    try: main()
    except KeyboardInterrupt: raise SystemExit(130)
    except Exception as e:
        log.error("%s",e); raise SystemExit(1)
