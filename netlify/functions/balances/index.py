import json
import hashlib
import time
import urllib.request
import urllib.error

API_BASE = "https://api.arkm.com"
SITE_BASE = "https://arkm.com"
CLIENT_KEY = "gh67j345kl6hj5k432"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/150.0.0.0 Safari/537.36"
)


def sign(path: str, timestamp: str, key: str = CLIENT_KEY) -> str:
    """Return the X-Payload header value for a request path + timestamp."""
    inner = hashlib.sha256(f"{path}:{timestamp}:{key}".encode()).hexdigest()
    return hashlib.sha256(f"{key}:{inner}".encode()).hexdigest()


def fetch_json(url: str, extra_headers: dict) -> dict:
    """Fetch JSON from an HTTPS URL using only stdlib (no external deps)."""
    req = urllib.request.Request(url, headers=extra_headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


LAMBDA_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Allow-Methods": "GET, OPTIONS",
    "Content-Type": "application/json",
}

BASE_HEADERS = {
    "accept": "application/json, text/plain, */*",
    "accept-language": "en-US,en;q=0.9",
    "origin": SITE_BASE,
    "referer": f"{SITE_BASE}/",
    "user-agent": USER_AGENT,
}


def handler(event, context):
    if event.get("httpMethod") == "OPTIONS":
        return {"statusCode": 204, "headers": LAMBDA_HEADERS, "body": ""}

    params = event.get("queryStringParameters") or {}
    entity = params.get("entity", "").strip()
    if not entity:
        return {
            "statusCode": 400,
            "headers": LAMBDA_HEADERS,
            "body": json.dumps({"error": "Missing entity name"}),
        }

    try:
        path = f"/balances/entity/{entity}"
        ts = str(int(time.time()))
        sig_headers = {
            "X-Timestamp": ts,
            "X-Payload": sign(path, ts),
        }
        req_headers = {**BASE_HEADERS, **sig_headers}
        url = f"{API_BASE}{path}?cheap=false"
        data = fetch_json(url, req_headers)
        return {
            "statusCode": 200,
            "headers": LAMBDA_HEADERS,
            "body": json.dumps(data, indent=2),
        }
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:500]
        return {
            "statusCode": e.code,
            "headers": LAMBDA_HEADERS,
            "body": json.dumps({"error": f"Arkham API error {e.code}", "detail": detail}),
        }
    except Exception as e:
        return {
            "statusCode": 502,
            "headers": LAMBDA_HEADERS,
            "body": json.dumps({"error": str(e)}),
        }
