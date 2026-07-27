#!/usr/bin/env python3
"""
Minimal Python client for arkm.com's internal web API (api.arkm.com).

Scope: read-only fetching of an entity's *balances* only.

--------------------------------------------------------------------------
The signing scheme (x-payload / x-timestamp)
--------------------------------------------------------------------------
Every api.arkm.com call sends two headers:

    X-Timestamp: <unix seconds>
    X-Payload:   <64 hex chars>   # SHA-256 digest, hex

Reconstructed from the site's own JS bundle:

    inner     = sha256_hex(f"{path}:{timestamp}:{CLIENT_KEY}")
    x-payload = sha256_hex(f"{CLIENT_KEY}:{inner}")

The query string is excluded from the signed message (the site signs
new URL(url).pathname). CLIENT_KEY is a NEXT_PUBLIC_ value baked into the
client bundle, so this is client-side request shaping, not a real secret.

Requires: pip install requests
Run with Python 3.9+ (e.g. `py -3 arkm_client.py balances bitget`).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from typing import Any, Optional
from urllib.parse import urlencode

import requests

API_BASE = "https://api.arkm.com"
SITE_BASE = "https://arkm.com"

# Public client key from the site bundle (NEXT_PUBLIC_WEBAPP_CLIENT_KEY).
CLIENT_KEY = "gh67j345kl6hj5k432"

# A normal desktop-Chrome UA, matching what the browser sent.
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/150.0.0.0 Safari/537.36"
)


def sign(path: str, timestamp: str, key: str = CLIENT_KEY) -> str:
    """Return the X-Payload value for a request path + unix-seconds timestamp.

    `path` must be the URL path only (no query string), e.g.
    "/intelligence/entity/bitget".
    """
    inner = hashlib.sha256(f"{path}:{timestamp}:{key}".encode()).hexdigest()
    return hashlib.sha256(f"{key}:{inner}".encode()).hexdigest()


class ArkmClient:
    def __init__(
        self,
        client_key: str = CLIENT_KEY,
        warm_cookies: bool = True,
    ) -> None:
        """
        client_key:   the NEXT_PUBLIC_WEBAPP_CLIENT_KEY used for signing.
        warm_cookies: hit the homepage first so the session picks up the same
                      cookies a browser would (some endpoints expect them).
        """
        self.client_key = client_key
        self.session = requests.Session()
        self.session.headers.update(
            {
                "accept": "application/json, text/plain, */*",
                "accept-language": "en-US,en;q=0.9",
                "origin": SITE_BASE,
                "referer": f"{SITE_BASE}/",
                "user-agent": USER_AGENT,
                "sec-ch-ua": '"Not;A=Brand";v="8", "Chromium";v="150", '
                '"Google Chrome";v="150"',
                "sec-ch-ua-mobile": "?0",
                "sec-ch-ua-platform": '"Windows"',
                "sec-fetch-dest": "empty",
                "sec-fetch-mode": "cors",
                "sec-fetch-site": "same-site",
            }
        )
        if warm_cookies:
            try:
                self.session.get(f"{SITE_BASE}/", timeout=15)
            except requests.RequestException:
                pass  # cookies are best-effort

    # -- signing -----------------------------------------------------------
    def _sign_headers(self, path: str) -> dict[str, str]:
        ts = str(int(time.time()))
        return {"X-Timestamp": ts, "X-Payload": sign(path, ts, self.client_key)}

    # -- core request ------------------------------------------------------
    def _get(
        self,
        path: str,
        params: Optional[dict[str, Any]] = None,
    ) -> Any:
        # IMPORTANT: the signature covers the path only. Params go on the URL
        # but are excluded from the signed message (matching the site's JS,
        # which signs new URL(url).pathname).
        url = f"{API_BASE}{path}"
        if params:
            url = f"{url}?{urlencode(params)}"
        headers = self._sign_headers(path)
        resp = self.session.get(url, headers=headers, timeout=30)
        resp.raise_for_status()
        return resp.json()

    # -- balances ----------------------------------------------------------
    def balances(self, entity: str, cheap: bool = False, **kw) -> Any:
        return self._get(
            f"/balances/entity/{entity}",
            params={"cheap": str(cheap).lower()},
            **kw,
        )


# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------
def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="arkm_client.py",
        description="Fetch an entity's balances from the Arkham (arkm.com) web API.",
    )
    p.add_argument(
        "command",
        choices=["balances"],
        help="what to fetch",
    )
    p.add_argument(
        "target",
        help="entity id (e.g. bitget)",
    )
    p.add_argument(
        "-o", "--out",
        metavar="FILE",
        help="write JSON to FILE instead of stdout",
    )
    p.add_argument(
        "--cheap", action="store_true",
        help="request the 'cheap' balances variant",
    )
    p.add_argument(
        "--no-warm", action="store_true",
        help="skip the homepage cookie warm-up request",
    )
    return p


def _run_cli(argv: list[str]) -> int:
    args = _build_parser().parse_args(argv)
    client = ArkmClient(warm_cookies=not args.no_warm)

    try:
        data = client.balances(args.target, cheap=args.cheap)
    except requests.HTTPError as e:
        print(f"Request failed: {e}", file=sys.stderr)
        return 1

    text = json.dumps(data, indent=2)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"Wrote {len(text):,} bytes to {args.out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 1:
        # No args: run a demo balances fetch.
        client = ArkmClient()
        try:
            data = client.balances("bitget")
            print("balances(bitget):", str(data)[:400])
        except requests.HTTPError as e:
            print("Request failed:", e)
        print("\nTip: pass a command, e.g.  py arkm_client.py balances bitget")
    else:
        raise SystemExit(_run_cli(sys.argv[1:]))