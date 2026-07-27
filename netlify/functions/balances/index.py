import json
import hashlib
import time
import requests

API_BASE = "https://api.arkm.com"
SITE_BASE = "https://arkm.com"
CLIENT_KEY = "gh67j345kl6hj5k432"

def sign(path, timestamp, key=CLIENT_KEY):
    inner = hashlib.sha256(f"{path}:{timestamp}:{key}".encode()).hexdigest()
    return hashlib.sha256(f"{key}:{inner}".encode()).hexdigest()

session = requests.Session()
session.headers.update({
    "accept": "application/json",
    "origin": SITE_BASE,
    "referer": f"{SITE_BASE}/",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/150.0.0.0 Safari/537.36",
})

LAMBDA_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Allow-Methods": "GET, OPTIONS",
    "Content-Type": "application/json",
}

def handler(event, context):
    if event.get("httpMethod") == "OPTIONS":
        return {"statusCode": 204, "headers": LAMBDA_HEADERS, "body": ""}

    params = event.get("queryStringParameters") or {}
    entity = params.get("entity", "").strip()
    if not entity:
        return {"statusCode": 400, "headers": LAMBDA_HEADERS, "body": json.dumps({"error": "Missing entity name"})}

    try:
        path = f"/balances/entity/{entity}"
        ts = str(int(time.time()))
        sig_headers = {"X-Timestamp": ts, "X-Payload": sign(path, ts)}
        url = f"{API_BASE}{path}?cheap=false"
        resp = session.get(url, headers=sig_headers, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        balances = data.get("balances", data)
        return {"statusCode": 200, "headers": LAMBDA_HEADERS, "body": json.dumps(balances, indent=2)}
    except Exception as e:
        return {"statusCode": 502, "headers": LAMBDA_HEADERS, "body": json.dumps({"error": str(e)})}
