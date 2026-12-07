"""Check the live SRU Buddy deployment and say what is wrong (Dec 2026).

Run by .github/workflows/production-health.yml, which opens a GitHub issue when a check fails and closes it when the
checks pass again. Standard library only (no install step). Checks:
  1. the backend's /health says every service (database, Redis, vector index, model key) is healthy;
  2. the backend answers a CORS preflight from the website (otherwise every chat request fails in the browser);
  3. the website's Content-Security-Policy lets the page call the backend. A Vercel build with an old policy
     blocked every request ("Connection timed out") in Dec 2026 although the backend was healthy.

Usage:  python scripts/production_health.py --backend https://... --frontend https://... [--report report.md]
Exit code 0 when everything passes, 1 otherwise. Prints no secrets: none are used.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from urllib.parse import urlsplit

USER_AGENT = "sru-buddy-health-check/1.0"


@dataclass
class Result:
    name: str
    ok: bool
    detail: str


@dataclass
class Report:
    results: list[Result] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return all(r.ok for r in self.results)

    def markdown(self, backend: str, frontend: str) -> str:
        lines = [f"Backend: {backend}", f"Website: {frontend}", "", "| Check | Result | Detail |", "|---|---|---|"]
        for r in self.results:
            lines.append(f"| {r.name} | {'pass' if r.ok else '**FAIL**'} | {r.detail.replace('|', '/')} |")
        return "\n".join(lines) + "\n"


def _origin(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}"


def _request(url: str, method: str = "GET", headers: dict | None = None, timeout: float = 90.0):
    """(status, headers, body); status 0 when the server could not be reached."""
    req = urllib.request.Request(url, method=method, headers={"User-Agent": USER_AGENT, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return res.status, res.headers, res.read(200_000)
    except urllib.error.HTTPError as err:
        return err.code, err.headers, err.read(200_000)
    except (urllib.error.URLError, TimeoutError, OSError) as err:
        return 0, {}, str(getattr(err, "reason", err)).encode()


def check_health(backend: str, timeout: float = 90.0) -> Result:
    status, _, body = _request(f"{backend.rstrip('/')}/health", timeout=timeout)
    if status != 200:
        reason = body.decode(errors="replace")[:120] if status == 0 else f"HTTP {status}"
        return Result("Backend /health", False, f"not reachable: {reason}")
    try:
        data = json.loads(body)
    except ValueError:
        return Result("Backend /health", False, "answer is not JSON")
    services = data.get("services") or {}
    bad = {k: v for k, v in services.items() if not str(v).startswith("healthy")}
    if data.get("status") == "healthy" and not bad:
        return Result("Backend /health", True, ", ".join(f"{k}: {v}" for k, v in services.items()))
    return Result("Backend /health", False, "; ".join(f"{k}: {v}" for k, v in bad.items()) or str(data.get("status")))


def check_cors(backend: str, frontend: str, timeout: float = 60.0) -> Result:
    site = _origin(frontend)
    status, headers, _ = _request(f"{backend.rstrip('/')}/api/v1/agent/stream", method="OPTIONS", timeout=timeout,
                                  headers={"Origin": site, "Access-Control-Request-Method": "POST",
                                           "Access-Control-Request-Headers": "content-type"})
    allowed = (headers.get("access-control-allow-origin") if headers else None) or ""
    if status and allowed == site:
        return Result("CORS from the website", True, f"{site} allowed")
    return Result("CORS from the website", False,
                  f"preflight HTTP {status}: {site} not allowed (check CORS_ORIGINS / CORS_ORIGIN_REGEX on the backend)")


def check_csp(frontend: str, backend: str, timeout: float = 60.0) -> Result:
    status, headers, _ = _request(frontend, timeout=timeout)
    if status != 200:
        return Result("Website CSP allows the backend", False, f"website HTTP {status}")
    csp = (headers.get("content-security-policy") if headers else None) or ""
    if not csp:
        return Result("Website CSP allows the backend", True, "no Content-Security-Policy header")
    directives = {d.strip().split(" ", 1)[0].lower(): d.strip() for d in csp.split(";") if d.strip()}
    rule = directives.get("connect-src") or directives.get("default-src") or ""
    sources = rule.split()[1:]
    target = _origin(backend)
    if target in sources or f"{target}/" in sources or "*" in sources or "https:" in sources:
        return Result("Website CSP allows the backend", True, f"connect-src includes {target}")
    return Result("Website CSP allows the backend", False,
                  f"connect-src does not include {target}: redeploy the website (frontend/vercel.json)")


def run(backend: str, frontend: str, attempts: int = 3, wait: float = 60.0, timeout: float = 90.0) -> Report:
    """Each failing check is retried (a backend that was asleep or restarting gets time to come up)."""
    checks = (lambda: check_health(backend, timeout), lambda: check_cors(backend, frontend, timeout),
              lambda: check_csp(frontend, backend, timeout))
    report = Report()
    for check in checks:
        result = check()
        for _ in range(attempts - 1):
            if result.ok:
                break
            time.sleep(wait)
            result = check()
        report.results.append(result)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--backend", required=True)
    parser.add_argument("--frontend", required=True)
    parser.add_argument("--report", help="write the Markdown report here (for the alert issue)")
    parser.add_argument("--attempts", type=int, default=3)
    parser.add_argument("--wait", type=float, default=60.0)
    args = parser.parse_args(argv)
    report = run(args.backend, args.frontend, attempts=max(1, args.attempts), wait=args.wait)
    text = report.markdown(args.backend, args.frontend)
    print(text)
    if args.report:
        with open(args.report, "w", encoding="utf-8") as fh:
            fh.write(text)
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
