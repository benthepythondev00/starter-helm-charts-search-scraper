---
name: helm-charts-search-scraper-starter
description: Fetch Artifact Hub Helm chart records with the Helm Charts Search Scraper Apify Actor. Returns JSON rows with id, name, url, description, packageurl, source, scraped_at plus derived chart_name, repo_slug, repo_host, is_oci, has_description, artifacthub_url and run totals. Use for Kubernetes chart catalogs, CSV exports and agent workflows in Python or Node.js. No Artifact Hub API key needed.
---

# Helm Charts Search Scraper Starter

## What this skill does

This skill runs the public [Helm Charts Search Scraper Apify Actor](https://apify.com/benthepythondev/helm-charts-search-scraper) and returns Helm chart records from the Artifact Hub charts search API as structured JSON. Each row carries `id`, `name`, `url`, `description`, `packageurl`, `source` and `scraped_at` plus starter fields `chart_name`, `repo_slug`, `repo_host`, `is_oci`, `has_description`, `artifacthub_url`, `records_returned`, `unique_repos`, `oci_returned` and `missing_description_returned`. The Actor reads the public keyless `https://artifacthub.io/api/chartsvc/v1/charts/search` endpoint through the `hub.helm.sh` redirect, so only a free Apify token is needed.

Use it when a task asks for Artifact Hub Helm chart records, a Kubernetes chart catalog export, or a CSV of chart metadata for a dashboard, spreadsheet, database or agent workflow. The Actor requests the charts search endpoint without a query parameter, receives the full feed (19,340 records on December 17, 2026) and saves at most `maxResults` rows (default 3, schema maximum 1000) in feed order. It does not offer keyword search, filters in the Actor, pagination, chart versions, app versions, maintainers, downloads, stars or README content.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/settings/integrations) and export it as `APIFY_TOKEN`.
2. Run the bundled starter from this repository:

```bash
python3 python/helm_charts_cli.py --max-results 3 --output charts.json --csv charts.csv
```

3. Or call the Actor directly:

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~helm-charts-search-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00755&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"maxResults":3}'
```

4. Or use the Node.js client with the same flags:

```bash
node node/helm_charts_cli.mjs --max-results 3 --output charts.json --csv charts.csv
```

## Inputs

| Field | Type | Notes |
| --- | --- | --- |
| `maxResults` | integer | 1 to 1000 records saved to the default dataset. Actor default and prefill is 3. |

The CLI also accepts `--max-charge`, `--timeout`, `--memory`, `--token`, `--output`, `--csv` and `--dry-run`. There is no query input.

## Output fields

| Field | Meaning |
| --- | --- |
| `id` | Artifact Hub chart identifier in `repo/chart` form, for example `mya/12factor`. |
| `name` | Repository name from `attributes.repo.name`, not the chart name. |
| `url` | Repository URL from `attributes.repo.url`. |
| `description` | Chart description. |
| `packageurl` | Artifact Hub package page URL. |
| `source` | Constant `Helm Hub charts`. |
| `scraped_at` | UTC ISO timestamp when the Actor built the row. |
| `chart_name` | Part after the first `/` in `id`, equal to `id` when there is no slash, or `null` when `id` is empty. |
| `repo_slug` | Part before the first `/` in `id`, or `null` when there is no slash or `id` is empty. |
| `repo_host` | Lowercase hostname from `url`, or `null` when `url` is missing or has no scheme. |
| `is_oci` | `true` when `url` starts with `oci://`, otherwise `false`. |
| `has_description` | `true` when `description` contains non-whitespace text. |
| `artifacthub_url` | `packageurl` when present, otherwise built from `repo_slug` and `chart_name`, else `null`. |
| `records_returned` | Number of chart rows returned in the run. |
| `unique_repos` | Number of distinct non-empty `repo_slug` values. |
| `oci_returned` | Rows whose `url` starts with `oci://`. |
| `missing_description_returned` | Rows where `has_description` is `false`. |

## Cost rule

The Free Apify plan charges $0.0025 per result ($2.50 per 1,000 results) plus a $0.00005 Actor Start event. Gold plans pay $0.002 per result ($2.00 per 1,000 from the Store page) and $0.00004 per start event; Diamond is $0.00175 per result. The starter computes `maxTotalChargeUsd` from `maxResults` and memory, sets `memory=512` so the start event is charged once, and prints the request with `--dry-run` before spending. Default `maxResults=3` caps at `$0.00755`; `maxResults=20` caps at `$0.05005`; `maxResults=1000` caps at `$2.50005`. Apify charges only for rows actually saved.

## Limits and data quirks

The upstream charts search endpoint returned 19,340 chart records on December 17, 2026. The Actor does not paginate, so one run reads that single response and saves its first `maxResults` rows in upstream order. The input schema has no query field, and the effective request has no `q` parameter, so a default run returns the first records in the feed rather than keyword search results. `name` is the repository name; the chart name is in `chart_name`. When the upstream response yields no rows, the Actor raises `RuntimeError` and the run fails.

## Data rights

The Actor reads the public Artifact Hub API without a key. See [Artifact Hub API docs](https://artifacthub.io/docs/api/), [Artifact Hub Terms of Use](https://artifacthub.io/terms-of-use) and [Artifact Hub Helm charts documentation](https://artifacthub.io/docs/topics/repositories/helm-charts/) for current access and use terms. Preserve `source`, `scraped_at` and `packageurl` when republishing. Check each chart repository's license before commercial use.

## Files

- `python/helm_charts_cli.py` and `node/helm_charts_cli.mjs`: zero-dependency CLIs with `--max-results`, `--dry-run`, `--output` and `--csv`
- `examples/sample-input.json` and `examples/sample-output.json`: real input and three rows from live run `NOtxeNZFvfYOhgr3r`
- `docs/starter-research.md`: live pricing, adjacent listings, upstream behavior, data rights and verification notes
- `schema/`: input, dataset, output and actor snapshot JSON
- `llms.txt`: compact repository map
