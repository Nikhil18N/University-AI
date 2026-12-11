"""render.yaml (Render static site) and frontend/vercel.json serve the same app while both hosts are live (docs/81).

A header changed on one host only (for example a new backend address in the Content-Security-Policy) would break the
chat on the other one, so the two lists must stay the same.
"""
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def _render_site() -> dict:
    blueprint = yaml.safe_load((ROOT / "render.yaml").read_text(encoding="utf-8"))
    sites = [s for s in blueprint["services"] if s.get("runtime") == "static"]
    assert len(sites) == 1
    return sites[0]


def _vercel() -> dict:
    return json.loads((ROOT / "frontend" / "vercel.json").read_text(encoding="utf-8"))


def _vercel_path(source: str) -> str:
    return "/*" if source == "/(.*)" else source.replace("(.*)", "*")


def test_render_and_vercel_send_the_same_headers():
    render = {(h["path"], h["name"], str(h["value"])) for h in _render_site()["headers"]}
    vercel = {(_vercel_path(rule["source"]), h["key"], h["value"])
              for rule in _vercel()["headers"] for h in rule["headers"]}
    assert render == vercel


def test_render_site_builds_the_frontend_and_serves_files_before_the_app():
    site = _render_site()
    vercel = _vercel()
    assert site["rootDir"] == "frontend"
    assert site["staticPublishPath"] == vercel["outputDirectory"] == "dist"
    assert "npm run build" in site["buildCommand"]
    assert site["routes"] == [{"type": "rewrite", "source": "/*", "destination": "/index.html"}]


def test_render_site_talks_to_the_production_backend_and_keeps_private_values_out_of_the_repo():
    env = {e["key"]: e for e in _render_site()["envVars"]}
    assert env["VITE_API_BASE_URL"]["value"] == "https://university-ai-luwe.onrender.com"
    assert int(str(env["NODE_VERSION"]["value"]).split(".")[0]) >= 22
    for key in ("VITE_ADMIN_PATH", "VITE_ADMISSIONS_PHONE", "VITE_ADMISSIONS_WHATSAPP"):
        assert env[key] == {"key": key, "sync": False}
    csp = next(h["value"] for h in _render_site()["headers"] if h["name"] == "Content-Security-Policy")
    assert env["VITE_API_BASE_URL"]["value"] in csp
    assert "frame-ancestors 'self' https://sru.edu.in https://*.sru.edu.in" in csp
