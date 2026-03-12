#!/usr/bin/env python3
"""Star Office UI smoke test (non-destructive).

Checks the current auth-first deployment flow:
- public health endpoint
- login redirect / protected API rejection when unauthenticated
- admin login + authenticated reads/writes
- OpenClaw bridge secret enforcement

Usage:
  python scripts/smoke_test.py --base-url http://127.0.0.1:19000 --admin-password '...'

Optional env:
  SMOKE_ADMIN_PASSWORD=...
  SMOKE_BRIDGE_SECRET=...
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from http.cookiejar import CookieJar


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class NoRedirectProcessor(urllib.request.HTTPErrorProcessor):
    def http_response(self, request, response):
        return response

    https_response = http_response


def build_opener() -> urllib.request.OpenerDirector:
    jar = CookieJar()
    return urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(jar),
        NoRedirectHandler(),
        NoRedirectProcessor(),
    )


def req(
    opener: urllib.request.OpenerDirector,
    method: str,
    url: str,
    body: dict | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, str, str, dict[str, str]]:
    data = None
    req_headers = {"Accept": "application/json, text/html;q=0.9, */*;q=0.8"}
    if headers:
        req_headers.update(headers)
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        req_headers["Content-Type"] = "application/json"

    request = urllib.request.Request(url=url, method=method, data=data, headers=req_headers)
    try:
        with opener.open(request, timeout=8) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")
            return resp.status, raw, resp.geturl(), dict(resp.headers.items())
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="ignore") if hasattr(exc, "read") else str(exc)
        return exc.code, raw, exc.geturl(), dict(exc.headers.items())
    except Exception as exc:
        return 0, str(exc), url, {}


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:19000", help="Base URL of Star Office UI service")
    parser.add_argument("--admin-password", default=os.getenv("SMOKE_ADMIN_PASSWORD", "").strip(), help="Admin password for login test")
    parser.add_argument("--bridge-secret", default=os.getenv("SMOKE_BRIDGE_SECRET", "").strip(), help="Bridge secret for positive OpenClaw push test")
    args = parser.parse_args()

    base = args.base_url.rstrip("/")
    opener = build_opener()
    failures: list[str] = []

    print(f"[smoke] base={base}")

    code, _, _, _ = req(opener, "GET", base + "/health", headers={"Accept": "application/json"})
    require(code == 200, f"GET /health: expected 200, got {code}", failures)
    if code == 200:
        print("  OK  GET /health -> 200")

    code, body, final_url, _ = req(opener, "GET", base + "/")
    require(code in {302, 303, 307, 308}, f"GET / unauthenticated: expected redirect, got {code}, url={final_url}, body={body[:160]}", failures)
    if code in {302, 303, 307, 308}:
        print(f"  OK  GET / unauthenticated -> {code}")

    for path in ("/status", "/agents", "/yesterday-memo"):
        code, body, _, _ = req(opener, "GET", base + path, headers={"Accept": "application/json"})
        require(code == 401, f"GET {path} unauthenticated: expected 401, got {code}, body={body[:160]}", failures)
        if code == 401:
            print(f"  OK  GET {path} unauthenticated -> 401")

    code, body, _, _ = req(opener, "POST", base + "/api/openclaw/agent-state", {
        "agent_id": "smoke-main",
        "display_name": "Smoke Main",
        "state_key": "idle",
        "detail": "smoke bridge denied check",
        "updated_at": "2026-03-12T00:00:00Z",
        "is_main": True,
    })
    require(code in {403, 503}, f"POST /api/openclaw/agent-state without secret: expected 403/503, got {code}, body={body[:160]}", failures)
    if code in {403, 503}:
        print(f"  OK  POST /api/openclaw/agent-state without secret -> {code}")

    if not args.admin_password:
        failures.append("Admin password is required for authenticated smoke checks (--admin-password or SMOKE_ADMIN_PASSWORD).")
    else:
        code, body, _, _ = req(opener, "POST", base + "/auth/login", {"password": args.admin_password})
        require(code == 200, f"POST /auth/login: expected 200, got {code}, body={body[:160]}", failures)
        if code == 200:
            print("  OK  POST /auth/login -> 200")

        code, body, _, _ = req(opener, "GET", base + "/auth/session", headers={"Accept": "application/json"})
        session_ok = False
        if code == 200:
            try:
                session_ok = bool(json.loads(body).get("authenticated"))
            except Exception:
                session_ok = False
        require(code == 200 and session_ok, f"GET /auth/session after login: expected authenticated session, got {code}, body={body[:160]}", failures)
        if code == 200 and session_ok:
            print("  OK  GET /auth/session after login -> authenticated")

        for path in ("/status", "/agents", "/yesterday-memo"):
            code, body, _, _ = req(opener, "GET", base + path, headers={"Accept": "application/json"})
            require(code == 200, f"GET {path} after login: expected 200, got {code}, body={body[:160]}", failures)
            if code == 200:
                print(f"  OK  GET {path} after login -> 200")

        code, body, _, _ = req(opener, "POST", base + "/set_state", {"state": "idle", "detail": "smoke-check"})
        require(code == 200, f"POST /set_state after login: expected 200, got {code}, body={body[:160]}", failures)
        if code == 200:
            print("  OK  POST /set_state after login -> 200")

        code, body, _, _ = req(opener, "POST", base + "/auth/logout", {})
        require(code == 200, f"POST /auth/logout: expected 200, got {code}, body={body[:160]}", failures)
        if code == 200:
            print("  OK  POST /auth/logout -> 200")

        code, body, _, _ = req(opener, "GET", base + "/status", headers={"Accept": "application/json"})
        require(code == 401, f"GET /status after logout: expected 401, got {code}, body={body[:160]}", failures)
        if code == 401:
            print("  OK  GET /status after logout -> 401")

    if args.bridge_secret:
        code, body, _, _ = req(
            opener,
            "POST",
            base + "/api/openclaw/agent-state",
            {
                "agent_id": "smoke-main",
                "display_name": "Smoke Main",
                "state_key": "idle",
                "detail": "smoke bridge allowed check",
                "updated_at": "2026-03-12T00:00:01Z",
                "is_main": True,
            },
            headers={"X-OpenClaw-Secret": args.bridge_secret},
        )
        require(code == 200, f"POST /api/openclaw/agent-state with secret: expected 200, got {code}, body={body[:160]}", failures)
        if code == 200:
            print("  OK  POST /api/openclaw/agent-state with secret -> 200")
    else:
        print("  SKIP bridge positive check (set --bridge-secret or SMOKE_BRIDGE_SECRET to enable)")

    if failures:
        print("\n[smoke] FAIL")
        for failure in failures:
            print(" -", failure)
        return 1

    print("\n[smoke] PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
