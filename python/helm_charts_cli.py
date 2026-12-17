#!/usr/bin/env python3
"""Zero-dependency CLI starter for the Helm Charts Search Scraper Apify Actor.

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/helm_charts_cli.py
    python3 python/helm_charts_cli.py --max-results 20 --output charts.json --csv charts.csv
    python3 python/helm_charts_cli.py --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import Request, urlopen

ACTOR_ID = "benthepythondev~helm-charts-search-scraper"
API_BASE = "https://api.apify.com/v2"
PRODUCT_URL = "https://apify.com/benthepythondev/helm-charts-search-scraper"
TOKEN_URL = "https://console.apify.com/settings/integrations"
ARTIFACT_HUB_PACKAGE_BASE = "https://artifacthub.io/packages/helm"
DEFAULT_MAX_RESULTS = 3
MAX_RESULTS_LIMIT = 1000
START_EVENT_USD = 0.00005
RESULT_EVENT_USD = 0.0025
DEFAULT_MEMORY_MB = 512

ACTOR_FIELDS = [
    "id",
    "name",
    "url",
    "description",
    "packageurl",
    "source",
    "scraped_at",
]

DERIVED_FIELDS = [
    "chart_name",
    "repo_slug",
    "repo_host",
    "is_oci",
    "has_description",
    "artifacthub_url",
    "records_returned",
    "unique_repos",
    "oci_returned",
    "missing_description_returned",
]

CSV_COLUMNS = ACTOR_FIELDS + DERIVED_FIELDS


def build_input(max_results: Any = DEFAULT_MAX_RESULTS) -> Dict[str, Any]:
    """Build the Actor input object, keeping only values the input schema accepts."""
    try:
        max_int = int(max_results)
    except (TypeError, ValueError):
        max_int = DEFAULT_MAX_RESULTS
    return {"maxResults": max(1, min(MAX_RESULTS_LIMIT, max_int))}


def estimate_cap(actor_input: Dict[str, Any], memory_mb: int = DEFAULT_MEMORY_MB) -> float:
    """Worst-case Free-plan charge: start events plus one result per allowed record."""
    results = max(0, int(actor_input.get("maxResults", 0) or 0))
    start_events = max(1, math.ceil(int(memory_mb) / 1024))
    return round(start_events * START_EVENT_USD + results * RESULT_EVENT_USD, 6)


def build_run_url(
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
    api_base: str = API_BASE,
) -> str:
    params: Dict[str, Any] = {}
    if max_charge_usd is not None:
        params["maxTotalChargeUsd"] = f"{float(max_charge_usd):.5f}"
    if timeout_secs is not None:
        params["timeout"] = int(timeout_secs)
    if memory_mb is not None:
        params["memory"] = int(memory_mb)
    query = f"?{urlencode(params)}" if params else ""
    return f"{api_base}/acts/{ACTOR_ID}/run-sync-get-dataset-items{query}"


def split_chart_id(value: Any) -> tuple[Optional[str], Optional[str]]:
    """Split an Artifact Hub chart id of the form repo/chart into (repo_slug, chart_name)."""
    if value is None:
        return None, None
    text = str(value).strip()
    if not text:
        return None, None
    if "/" in text:
        repo, chart = text.split("/", 1)
        return (repo or None, chart or None)
    return None, text


def repo_slug(chart_id: Any) -> Optional[str]:
    return split_chart_id(chart_id)[0]


def chart_name(chart_id: Any) -> Optional[str]:
    return split_chart_id(chart_id)[1]


def repo_host(url: Any) -> Optional[str]:
    if url is None:
        return None
    text = str(url).strip()
    if not text or "://" not in text:
        return None
    try:
        host = urlsplit(text).hostname
    except ValueError:
        return None
    return host.lower() if host else None


def is_oci(url: Any) -> bool:
    if url is None:
        return False
    return str(url).strip().lower().startswith("oci://")


def has_description(row: Dict[str, Any]) -> bool:
    value = row.get("description")
    return value is not None and str(value).strip() != ""


def artifacthub_url(row: Dict[str, Any]) -> Optional[str]:
    packageurl = row.get("packageurl")
    if packageurl is not None and str(packageurl).strip():
        return str(packageurl).strip()
    repo = repo_slug(row.get("id"))
    chart = chart_name(row.get("id"))
    if not repo or not chart:
        return None
    return (
        f"{ARTIFACT_HUB_PACKAGE_BASE}/"
        f"{quote(repo, safe='-_.~')}/{quote(chart, safe='-_.~')}"
    )


def _row_fields(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "chart_name": chart_name(row.get("id")),
        "repo_slug": repo_slug(row.get("id")),
        "repo_host": repo_host(row.get("url")),
        "is_oci": is_oci(row.get("url")),
        "has_description": has_description(row),
        "artifacthub_url": artifacthub_url(row),
    }


def run_stats(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    return {
        "records_returned": len(rows),
        "unique_repos": len({row.get("repo_slug") for row in rows if row.get("repo_slug")}),
        "oci_returned": sum(1 for row in rows if row.get("is_oci") is True),
        "missing_description_returned": sum(
            1 for row in rows if row.get("has_description") is not True
        ),
    }


def normalize_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Keep every Actor field and add derived chart and run fields."""
    normalized: List[Dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        normalized.append({**row, **_row_fields(row)})
    stats = run_stats(normalized)
    return [{**row, **stats} for row in normalized]


def normalize_row(row: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    rows = normalize_rows([row])
    return rows[0] if rows else None


def csv_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def write_csv(rows: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(CSV_COLUMNS)
        for row in rows:
            writer.writerow([csv_value(row.get(column)) for column in CSV_COLUMNS])


def fetch(
    actor_input: Dict[str, Any],
    token: str,
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
) -> List[Dict[str, Any]]:
    url = build_run_url(
        max_charge_usd=max_charge_usd,
        timeout_secs=timeout_secs,
        memory_mb=memory_mb,
    )
    body = json.dumps(actor_input).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "starter-helm-charts-search-scraper/1.0",
        },
    )
    try:
        with urlopen(request, timeout=900) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the Apify API: {exc.reason}") from exc
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected response from the Apify API: {str(payload)[:500]}")
    return payload


def summarize(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "0 chart records returned"
    stats = run_stats(rows)
    return (
        f"{stats['records_returned']} chart record(s), "
        f"{stats['unique_repos']} unique repo(s), "
        f"{stats['oci_returned']} OCI, "
        f"{stats['missing_description_returned']} without description"
    )


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch Helm chart records with the Helm Charts Search Scraper Apify Actor.",
        epilog=f"Actor page: {PRODUCT_URL}",
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=DEFAULT_MAX_RESULTS,
        help="Maximum records saved by the Actor, 1-1000 (default 3)",
    )
    parser.add_argument(
        "--max-charge",
        type=float,
        default=None,
        help="Apify maxTotalChargeUsd cap; defaults to the computed worst case",
    )
    parser.add_argument("--timeout", type=int, default=None, help="Apify run timeout in seconds")
    parser.add_argument(
        "--memory",
        type=int,
        default=DEFAULT_MEMORY_MB,
        help="Apify run memory in MB (default 512)",
    )
    parser.add_argument(
        "--token",
        default=None,
        help="Apify token (default: APIFY_TOKEN environment variable)",
    )
    parser.add_argument("--output", default=None, help="Write the full JSON rows to this file")
    parser.add_argument("--csv", dest="csv_path", default=None, help="Write a flat CSV to this file")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the request without calling Apify",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.memory < 128:
        print("Input error: --memory must be at least 128", file=sys.stderr)
        return 2
    payload = build_input(max_results=args.max_results)
    computed_cap = estimate_cap(payload, args.memory)
    cap = args.max_charge if args.max_charge is not None else computed_cap
    if cap <= 0:
        print("Input error: --max-charge must be greater than 0", file=sys.stderr)
        return 2
    url = build_run_url(max_charge_usd=cap, timeout_secs=args.timeout, memory_mb=args.memory)
    if args.dry_run:
        print(
            json.dumps(
                {
                    "url": url,
                    "input": payload,
                    "max_total_charge_usd": cap,
                    "estimated_max_charge_usd": computed_cap,
                },
                indent=2,
            )
        )
        return 0
    token = args.token or os.environ.get("APIFY_TOKEN", "")
    if not token:
        print(
            f"Missing APIFY_TOKEN. Get a free token at {TOKEN_URL} and export APIFY_TOKEN.",
            file=sys.stderr,
        )
        return 2
    try:
        rows = fetch(
            payload,
            token,
            max_charge_usd=cap,
            timeout_secs=args.timeout,
            memory_mb=args.memory,
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    normalized = normalize_rows(rows)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(normalized, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    if args.csv_path:
        write_csv(normalized, args.csv_path)
    if args.output or args.csv_path:
        print(summarize(normalized), file=sys.stderr)
        if args.output:
            print(f"JSON: {args.output}", file=sys.stderr)
        if args.csv_path:
            print(f"CSV: {args.csv_path}", file=sys.stderr)
    else:
        print(json.dumps(normalized, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
