"""The company-core upsert must not send empty website/career URLs.

Regression: company.json has ``"website": []`` and the workflows built the
payload with ``jq -r '.website[0]'`` -> the string "null" -> the API rejected
the whole upsert with ``{"error":"Invalid website URL: null"}``.
"""

import json
import subprocess
import sys
from pathlib import Path

from scraper.company_payload import build_company_payload, clean_urls

ROOT = Path(__file__).resolve().parents[2]

CFG = {
    "id": "03213771",
    "company": "DANNY COM ALS SRL",
    "brand": "Danny Com Als",
    "location": ["Dobroești"],
    "website": [],
    "career": ["https://mediere.anofm.ro/app/module/mediere/jobs"],
    "scraperFile": "https://github.com/x/y/actions/workflows/job-seeker-ro-spider.yml",
}


def test_empty_website_is_omitted_not_null():
    payload = build_company_payload(CFG, today="2026-12-14")
    assert "website" not in payload
    assert "null" not in json.dumps(payload)
    assert payload["career"] == ["https://mediere.anofm.ro/app/module/mediere/jobs"]


def test_empty_career_is_omitted_too():
    payload = build_company_payload({**CFG, "career": []}, today="2026-12-14")
    assert "career" not in payload


def test_present_website_is_kept():
    payload = build_company_payload({**CFG, "website": ["https://example.ro"]}, today="2026-12-14")
    assert payload["website"] == ["https://example.ro"]


def test_placeholders_are_dropped():
    assert clean_urls(None) == []
    assert clean_urls([]) == []
    assert clean_urls(["", " null ", None, "undefined"]) == []
    assert clean_urls("https://a.ro") == ["https://a.ro"]
    assert clean_urls(["https://a.ro", ""]) == ["https://a.ro"]


def test_overrides_and_required_fields():
    payload = build_company_payload(CFG, today="2026-12-14", company="X SRL", location=["Str. A 1"])
    assert payload["id"] == "03213771"
    assert payload["company"] == "X SRL"
    assert payload["location"] == ["Str. A 1"]
    assert payload["status"] == "activ"
    assert payload["lastScraped"] == "2026-12-14"
    assert payload["scraperFile"] == CFG["scraperFile"]


def test_module_cli_prints_valid_json_without_null_website():
    """The workflows run `python3 -m scraper.company_payload > company_data.json`."""
    out = subprocess.run(
        [sys.executable, "-m", "scraper.company_payload"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True,
    ).stdout
    payload = json.loads(out)
    assert payload["id"]
    for field in ("website", "career"):
        assert payload.get(field, ["ok"]) and "null" not in payload.get(field, [])
