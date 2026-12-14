"""Build the company-core upsert payload from ``scraper/config/company.json``.

peviitor's ``/v1/firme/company/add/`` rejects the whole upsert with
``{"error":"Invalid website URL: null"}`` when ``website``/``career`` carry an
empty or placeholder value. The workflows used to build the payload with
``jq -r '.website[0]'``, which turns an empty ``"website": []`` into the
*string* ``"null"`` -- so a company that simply has no website never made it
into company core and every run failed. Empty URL lists are now omitted from
the payload instead.

Run as a module to print the payload JSON (used by the workflows)::

    python3 -m scraper.company_payload > company_data.json
"""

from __future__ import annotations

import datetime
import json
import sys

_URL_FIELDS = ("website", "career")
_PLACEHOLDERS = {"", "null", "none", "undefined"}


def clean_urls(value) -> list[str]:
    """Normalize a config URL field to a list of real URL strings, dropping
    empty/placeholder entries (``None``, ``""``, ``"null"`` ...)."""
    if value is None:
        return []
    items = value if isinstance(value, (list, tuple)) else [value]
    out = []
    for item in items:
        if item is None:
            continue
        text = str(item).strip()
        if text.lower() in _PLACEHOLDERS:
            continue
        out.append(text)
    return out


def build_company_payload(config: dict, *, today: str | None = None, location: list[str] | None = None,
                          company: str | None = None) -> dict:
    """Company-core payload; ``website``/``career`` are omitted when empty."""
    payload = {
        "id": config["id"],
        "company": company or config["company"],
        "brand": config.get("brand"),
        "status": "activ",
        "location": location if location else list(config.get("location") or []),
    }
    for field in _URL_FIELDS:
        urls = clean_urls(config.get(field))
        if urls:
            payload[field] = urls
    payload["lastScraped"] = today or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    if config.get("scraperFile"):
        payload["scraperFile"] = config["scraperFile"]
    return payload


def main() -> int:
    from scraper.config import company_config

    data = json.dumps(build_company_payload(company_config), ensure_ascii=False) + "\n"
    sys.stdout.buffer.write(data.encode("utf-8"))  # UTF-8 regardless of console codepage
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
