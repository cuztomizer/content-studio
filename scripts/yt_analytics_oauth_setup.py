#!/usr/bin/env python3
"""One-time OAuth helper for YouTube Analytics refresh tokens.

Stdlib only. Authorizes one brand channel in the browser, then prints a JSON
object mapping that channel slug to the refresh token. Paste the JSON into the
GitHub Actions secret YT_ANALYTICS_REFRESH_TOKENS_JSON. Never commit the output.

Required environment:
  YT_OAUTH_CLIENT_ID
  YT_OAUTH_CLIENT_SECRET

Example:
  python3 scripts/yt_analytics_oauth_setup.py --slug multiverse-what-ifs
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any


AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
REDIRECT_URI = "http://127.0.0.1:8765"
LISTEN_HOST = "127.0.0.1"
LISTEN_PORT = 8765
# youtube.readonly is required by reports.query; yt-analytics.readonly covers Analytics.
SCOPES = (
    "https://www.googleapis.com/auth/yt-analytics.readonly "
    "https://www.googleapis.com/auth/youtube.readonly"
)
REQUEST_TIMEOUT = 30


def log(message: str) -> None:
    print(message, file=sys.stderr)


def authorization_url(client_id: str, state: str) -> str:
    query = urllib.parse.urlencode(
        {
            "client_id": client_id,
            "redirect_uri": REDIRECT_URI,
            "response_type": "code",
            "scope": SCOPES,
            "access_type": "offline",
            "prompt": "consent",
            "state": state,
        }
    )
    return f"{AUTH_URL}?{query}"


def exchange_code(client_id: str, oauth_secret: str, code: str) -> dict[str, Any]:
    body = urllib.parse.urlencode(
        {
            "code": code,
            "client_id": client_id,
            "client_secret": oauth_secret,
            "redirect_uri": REDIRECT_URI,
            "grant_type": "authorization_code",
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        TOKEN_URL,
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"token exchange failed with HTTP {exc.code}") from None
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        raise RuntimeError(f"token exchange failed: {exc.__class__.__name__}") from None
    if not isinstance(payload, dict):
        raise RuntimeError("token exchange returned an unexpected payload")
    return payload


class OAuthCallbackHandler(BaseHTTPRequestHandler):
    server: "OAuthCallbackServer"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A003
        return

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)
        error = (params.get("error") or [""])[0]
        state = (params.get("state") or [""])[0]
        code = (params.get("code") or [""])[0]
        if error:
            self.server.result = {"error": error}
            body = b"Authorization failed. You can close this tab."
        elif state != self.server.expected_state:
            self.server.result = {"error": "state_mismatch"}
            body = b"Authorization state mismatch. You can close this tab."
        elif not code:
            self.server.result = {"error": "missing_code"}
            body = b"Authorization code missing. You can close this tab."
        else:
            self.server.result = {"code": code}
            body = b"Authorization complete. You can close this tab and return to the terminal."
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class OAuthCallbackServer(HTTPServer):
    def __init__(self, expected_state: str) -> None:
        super().__init__((LISTEN_HOST, LISTEN_PORT), OAuthCallbackHandler)
        self.expected_state = expected_state
        self.result: dict[str, str] | None = None


def wait_for_callback(state: str) -> dict[str, str]:
    server = OAuthCallbackServer(state)
    try:
        while server.result is None:
            server.handle_request()
    finally:
        server.server_close()
    return server.result or {"error": "missing_callback"}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Authorize one YouTube channel for Analytics watch hours.")
    parser.add_argument("--slug", required=True, help="Channel slug used in docs/data.json, e.g. multiverse-what-ifs")
    parser.add_argument("--no-browser", action="store_true", help="Print the consent URL instead of opening a browser")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    client_id = (os.environ.get("YT_OAUTH_CLIENT_ID") or "").strip()
    oauth_secret = (os.environ.get("YT_OAUTH_CLIENT_SECRET") or "").strip()
    if not client_id or not oauth_secret:
        log("Set YT_OAUTH_CLIENT_ID and YT_OAUTH_CLIENT_SECRET in the environment first.")
        return 1
    slug = args.slug.strip()
    if not slug:
        log("Channel slug is required.")
        return 1

    state = secrets.token_urlsafe(24)
    url = authorization_url(client_id, state)
    log("Authorize the brand channel in the Google account picker.")
    log(f"Listening on {REDIRECT_URI}")
    if args.no_browser:
        log(url)
    else:
        opened = webbrowser.open(url, new=1, autoraise=True)
        if not opened:
            log("Open this URL in a browser:")
            log(url)

    result = wait_for_callback(state)
    if result.get("error"):
        log(f"Authorization failed: {result['error']}")
        return 1
    try:
        payload = exchange_code(client_id, oauth_secret, result["code"])
    except RuntimeError as exc:
        log(str(exc))
        return 1
    refresh_token = payload.get("refresh_token")
    if not isinstance(refresh_token, str) or not refresh_token:
        log("Google did not return a refresh token. Re-run and keep prompt=consent.")
        return 1
    print(json.dumps({slug: refresh_token}, indent=2))
    log("Merge this object into the existing YT_ANALYTICS_REFRESH_TOKENS_JSON secret.")
    log("Do not commit the JSON, tokens, client ID, or client secret.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
