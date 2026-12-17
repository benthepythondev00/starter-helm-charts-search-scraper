# Helm Charts Search Scraper Starter: Python and Node.js CLI for Artifact Hub Helm Charts

Fetch Helm chart records from the Artifact Hub charts search API with the [Helm Charts Search Scraper Apify Actor](https://apify.com/benthepythondev/helm-charts-search-scraper) in one terminal command. Each row returns `id`, `name` (the repository name), `url` (the repository URL), `description`, `packageurl` (the Artifact Hub package page), `source` and `scraped_at`, plus starter fields `chart_name`, `repo_slug`, `repo_host`, `is_oci`, `has_description`, `artifacthub_url` and run-level totals. Python 3.9+ and Node.js 18+ clients share the same flags and have no third-party dependencies. The Actor reads the keyless Artifact Hub Helm charts search endpoint through the `hub.helm.sh` redirect, so you need only a free Apify API token.

The upstream endpoint returned 19,340 chart records on December 17, 2026. The Actor sends no query parameter and does not paginate; it saves the first `maxResults` records from the upstream response in feed order. The default input is `{"maxResults": 3}` and returns `mya/12factor`, `jeffresc/13ft` and `gabibbo97/389ds`. The Actor fails the run if the upstream response yields no rows.

Last verified: December 17, 2026 against live Actor `96sPOKItmB2CPQHho`, build `1.0.1`, run `NOtxeNZFvfYOhgr3r` (3 rows, dataset `XeuP392d1yJ4VewiX`).

## Quick start

1. Create a free Apify account and copy an API token from [Apify Console - API and Integrations](https://console.apify.com/settings/integrations). The Free plan includes $5 of monthly platform usage.
2. Export the token in your shell:

```bash
export APIFY_TOKEN="apify_api_..."
```

3. Fetch the default 3 rows with Python or Node.js:

```bash
python3 python/helm_charts_cli.py
node node/helm_charts_cli.mjs
```

4. Fetch 20 charts and write JSON plus CSV:

```bash
python3 python/helm_charts_cli.py --max-results 20 --output charts.json --csv charts.csv
```

5. Preview the request and worst-case charge without calling Apify:

```bash
node node/helm_charts_cli.mjs --max-results 20 --dry-run
```

Both commands print a JSON array of chart rows. Add `--output charts.json` to save the full rows or `--csv charts.csv` to write a flat table for a spreadsheet, database or join.

### curl equivalent

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~helm-charts-search-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00755&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"maxResults":3}'
```

For 20 rows use `maxResults=20` and `maxTotalChargeUsd=0.05005`.

## What is included

| File | Purpose |
| --- | --- |
| `python/helm_charts_cli.py` | Zero-dependency Python 3.9+ CLI for `run-sync-get-dataset-items`, with `--max-results`, dry-run preview, computed charge cap, JSON and CSV output |
| `node/helm_charts_cli.mjs` | Zero-dependency Node.js 18+ ESM CLI with the same flags, validation, charge cap and dry-run output |
| `examples/sample-input.json` | Ready input for the default 3 chart rows |
| `examples/sample-output.json` | Three real rows from live Actor run `NOtxeNZFvfYOhgr3r` on December 17, 2026 (dataset `XeuP392d1yJ4VewiX`), plus starter derived fields |
| `tests/test_starter.py` | Offline unit tests for input clamping, cost caps, derived fields, CSV output, sample contracts, schema copies and both CLIs in dry-run mode |
| `docs/starter-research.md` | Live pricing, adjacent listings, upstream behavior, data rights and verification notes |
| `schema/input-schema.json` | Input schema copied from the Actor package |
| `schema/dataset-schema.json` | Dataset view schema copied from the Actor package |
| `schema/output-schema.json` | Output schema copied from the Actor package |
| `schema/actor-snapshot.json` | Live Actor identity, per-plan pricing, sample run and upstream snapshot |
| `skills/helm-charts-search-scraper-starter/SKILL.md` | Agent Skill for coding assistants |
| `llms.txt` | Short machine-readable map for coding agents |

## CLI options

| Option | Python | Node.js | Description |
| --- | --- | --- | --- |
| Max results | `--max-results 3` | `--max-results 3` | Maximum records saved by the Actor, 1 to 1000 (default 3). |
| Spending cap | `--max-charge 0.01` | `--max-charge 0.01` | Sent as Apify `maxTotalChargeUsd`. Default: computed worst case from `maxResults` and memory. |
| Timeout | `--timeout 300` | `--timeout 300` | Apify run timeout in seconds. |
| Memory | `--memory 512` | `--memory 512` | Apify run memory in MB (default 512, keeps `apify-actor-start` at one event). |
| Token | `--token ...` | `--token ...` | Apify token. Default: `APIFY_TOKEN` environment variable. |
| JSON file | `--output charts.json` | `--output charts.json` | Write full rows to a file. |
| CSV file | `--csv charts.csv` | `--csv charts.csv` | Write the flat chart table. |
| Dry run | `--dry-run` | `--dry-run` | Print the exact request, input and charge cap without calling Apify. |

Examples:

```bash
# Preview the request and spending cap before running
python3 python/helm_charts_cli.py --dry-run

# Fetch 20 charts and write JSON plus CSV
node node/helm_charts_cli.mjs --max-results 20 --output charts.json --csv charts.csv

# Set a lower spending ceiling than the computed worst case
python3 python/helm_charts_cli.py --max-results 20 --max-charge 0.02

# Pass a token explicitly instead of using APIFY_TOKEN
node node/helm_charts_cli.mjs --token apify_api_... --max-results 3
```

## Output and derived fields

Every row keeps the Actor fields:

| Field | Meaning |
| --- | --- |
| `id` | Artifact Hub chart identifier in `repo/chart` form, for example `mya/12factor`. |
| `name` | Repository name from `attributes.repo.name`; despite the field name, it is the chart repository, not the chart name. |
| `url` | Repository URL from `attributes.repo.url`, for example `https://mya.sh` or an `oci://` registry address. |
| `description` | Chart description from `attributes.description`. |
| `packageurl` | Artifact Hub package page from `artifactHub.packageUrl`. |
| `source` | Constant `Helm Hub charts`. |
| `scraped_at` | UTC ISO timestamp when the Actor built the row. |

The starter adds fields that make a chart export easier to join, filter and load into a spreadsheet or database:

| Field | Meaning |
| --- | --- |
| `chart_name` | Part after the first `/` in `id` (for example `12factor` from `mya/12factor`); equal to `id` when there is no slash, or `null` when `id` is empty. |
| `repo_slug` | Part before the first `/` in `id` (for example `mya`), or `null` when `id` has no slash or is empty. |
| `repo_host` | Lowercase hostname from `url` (for example `mya.sh` or `registry-1.docker.io`), or `null` when `url` is missing or has no scheme. |
| `is_oci` | `true` when `url` starts with `oci://`, otherwise `false`. |
| `has_description` | `true` when `description` contains non-whitespace text. |
| `artifacthub_url` | `packageurl` when present; otherwise built as `https://artifacthub.io/packages/helm/{repo_slug}/{chart_name}` when both parts exist, else `null`. |
| `records_returned` | Number of chart rows in the run. |
| `unique_repos` | Number of distinct non-empty `repo_slug` values in the returned rows. |
| `oci_returned` | Rows whose `url` starts with `oci://`. |
| `missing_description_returned` | Rows where `has_description` is `false`. |

The Actor stores the upstream values as it receives them. The starter preserves every Actor field and adds the derived fields rather than rewriting Actor output.

## Query behavior, coverage and limits

The installed Actor build requests `https://hub.helm.sh/api/chartsvc/v1/charts/search`, which redirects to `https://artifacthub.io/api/chartsvc/v1/charts/search`. The client passes empty query params, which drops the configured `?q=nginx` suffix, so the effective request has no `q` parameter. The endpoint answered with 19,340 chart records on December 17, 2026, ordered alphabetically by `id`, and the Actor saves the first `maxResults` rows.

The input schema exposes only `maxResults`. There is no keyword input, no field filter, no date filter and no pagination in the Actor. A default run returns the first 3 records in feed order (`mya/12factor`, `jeffresc/13ft`, `gabibbo97/389ds` on December 17, 2026), not charts matching a search term. If you need charts matching a keyword, filter the returned rows client-side or query Artifact Hub directly.

When the upstream response yields no rows, the Actor raises a `RuntimeError` and the run fails instead of writing a placeholder row. Both starter CLIs do not hide this: they print the Apify API error and exit non-zero.

## Cost formula

The Actor uses pay-per-event pricing with no monthly fee:

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.0025 | $0.00225 | $0.002125 | $0.002 | $0.001875 | $0.00175 |

The Free plan price is $2.50 per 1,000 results. The Store page lists "from $2.00 / 1,000 results", which is the Gold plan rate; the Diamond plan rate is $1.75 per 1,000 results. The start event is charged once per GB of memory, minimum one event.

The starter requests `memory=512` so the start event is charged once and sends `maxTotalChargeUsd` equal to `ceil(memory / 1024) * $0.00005 + maxResults * $0.0025` on the Free plan. For the default `maxResults=3` the cap is `$0.00755`; for `maxResults=1` it is `$0.00255`; for `maxResults=20` it is `$0.05005`; for the schema maximum `maxResults=1000` it is `$2.50005`. The cap is a ceiling, not a fixed charge: Apify charges only for the result rows the Actor actually saves. Use `--dry-run` to inspect the exact request and cap before running, and `--max-charge` to set your own lower ceiling.

## What the Actor does, and what it does not do

The Actor validates `maxResults` as an integer clamped to 1 to 1000 (default 3), sends a GET request to the Helm Hub charts search URL with a 90 second timeout and redirects enabled, retries transient timeouts, 408, 425, 429, 500, 502, 503 and 504 responses up to 4 attempts with linear backoff, normalizes each row into `id`, `name`, `url`, `description`, `packageurl`, `source` and `scraped_at`, slices to `maxResults` and saves each row separately to the default dataset.

It does not return chart versions, app versions, chart maintainers, repository stars, downloads, keywords, README text, values files, dependencies or OCI digests. It does not send a `q` search term, does not paginate beyond the first upstream response and does not accept an Artifact Hub API key or account.

## Data rights and attribution

The Actor reads the public Artifact Hub API through the `hub.helm.sh` redirect without a key. Artifact Hub is a CNCF project that indexes chart metadata published by chart repositories. See [Artifact Hub API docs](https://artifacthub.io/docs/api/), [Artifact Hub Terms of Use](https://artifacthub.io/terms-of-use) and [Artifact Hub Helm charts documentation](https://artifacthub.io/docs/topics/repositories/helm-charts/) for current access and use terms. Check each chart repository's license and the [Helm charts documentation](https://helm.sh/docs/topics/charts/) before republishing chart metadata.

Preserve `source`, `scraped_at` and `packageurl` when republishing rows, and verify consequential decisions against the linked Artifact Hub package page. This starter is an independent MIT-licensed project and is not affiliated with or endorsed by Artifact Hub, CNCF, Helm or Apify.

## Who is this for?

Developers building a Kubernetes catalog, platform inventory or chart dashboard; DevOps teams exporting a quick CSV snapshot of Artifact Hub chart records; data engineers joining chart rows to repository or OCI registry data; and spreadsheet users who want normalized Helm chart rows without writing an Apify client by hand.

## FAQ

### What is the Helm Charts Search Scraper API?

It is an Apify Actor that returns Helm chart records from the Artifact Hub charts search API as normalized JSON. Each row contains `id`, `name`, `url`, `description`, `packageurl`, `source` and `scraped_at`. You call it with a free Apify API token; the Artifact Hub endpoint needs no key.

### Does the Actor search by keyword?

No. The input schema has only `maxResults`, and the effective upstream request has no query parameter. The Actor saves the first `maxResults` records from the feed, which on December 17, 2026 were ordered alphabetically by `id`. Filter the returned rows in your own code if you need a keyword subset.

### How many charts are upstream?

The Artifact Hub charts search endpoint without query parameters returned 19,340 chart records on December 17, 2026. The Actor does not paginate, so one run reads that single response and saves at most `maxResults` rows (schema maximum 1000).

### Why is `name` the repository name instead of the chart name?

The Actor maps `name` from `attributes.repo.name`, which is the chart repository name. The chart name is the part after `/` in `id`, and the starter adds it as `chart_name` (for example `mya/12factor` gives `name: mya` and `chart_name: 12factor`). The original Actor field is preserved unchanged.

### How do I get the Artifact Hub package link?

Every live sample row has `packageurl` pointing at an Artifact Hub package page such as `https://artifacthub.io/packages/helm/mya/12factor`. The starter adds `artifacthub_url`, which uses `packageurl` when present and otherwise builds the same path from `repo_slug` and `chart_name`.

### How much does a run cost?

On the Apify Free plan, `$0.00005` for the start event plus `$0.0025` per result row ($2.50 per 1,000 results). The starter's default `maxResults=3` sets a worst-case cap of `$0.00755`, while `maxResults=20` sets `$0.05005` and `maxResults=1000` sets `$2.50005`. The Store page lists "from $2.00 / 1,000 results" on the Gold plan. Preview the request with `--dry-run` before running.

### Can I export the rows to CSV?

Yes. Add `--csv charts.csv`. The CSV columns are `id, name, url, description, packageurl, source, scraped_at, chart_name, repo_slug, repo_host, is_oci, has_description, artifacthub_url, records_returned, unique_repos, oci_returned, missing_description_returned`. Booleans are written as `true` and `false`.

### Does the Actor need an Artifact Hub account or API key?

No. The Actor reads the public Artifact Hub charts search endpoint without a key. You need only a free Apify API token. Artifact Hub's terms still apply to how you use and share the data.

### Can I schedule it or run it from a workflow?

Yes. Save an Apify task with your `maxResults`, schedule it in Apify, or call the documented Apify API endpoint from your own service, cron job, n8n, Make or Zapier. Both scripts have no third-party dependencies and exit non-zero on input or API errors.

### Is this an official product of Artifact Hub, CNCF, Helm or Apify?

No. This is an independent MIT-licensed starter and an independent Apify Actor that read the public Artifact Hub charts search API. It is not affiliated with or endorsed by Artifact Hub, CNCF, the Helm project or Apify. Check the current Artifact Hub terms and chart repository licenses before commercial use or redistribution.

## Attribution and data source

- Apify Actor: [Helm Charts Search Scraper](https://apify.com/benthepythondev/helm-charts-search-scraper)
- Upstream source: [Artifact Hub](https://artifacthub.io/) and the [Artifact Hub packages page](https://artifacthub.io/packages/search?kind=0)
- Upstream API used by the Actor: [artifacthub.io/api/chartsvc/v1/charts/search](https://artifacthub.io/api/chartsvc/v1/charts/search)
- Artifact Hub docs: [API docs](https://artifacthub.io/docs/api/), [Terms of Use](https://artifacthub.io/terms-of-use), [Helm charts repositories](https://artifacthub.io/docs/topics/repositories/helm-charts/)
- Helm docs: [Helm charts](https://helm.sh/docs/topics/charts/) and [helm search hub](https://helm.sh/docs/helm/helm_search_hub/)
- Independent MIT-licensed starter, not an official Artifact Hub, CNCF, Helm or Apify product.

## Related links

- [Helm Charts Search Scraper on Apify Store](https://apify.com/benthepythondev/helm-charts-search-scraper)
- [Actor markdown twin](https://apify.com/benthepythondev/helm-charts-search-scraper.md)
- [Actor OpenAPI definition](https://apify.com/benthepythondev/helm-charts-search-scraper/api/openapi)
- [Apify API token and integrations](https://console.apify.com/settings/integrations)
- [Apify run-sync-get-dataset-items API](https://docs.apify.com/api/v2#/reference/actors/run-collection/run-sync-get-dataset-items)
- [Other Apify Actors by benthepythondev](https://apify.com/benthepythondev)
- [Artifact Hub Packages Scraper on Apify Store](https://apify.com/benthepythondev/artifacthub-packages-scraper)

## Development

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

The tests call no external API. Live checks use `APIFY_TOKEN`, and `--dry-run` never reads it. MIT licensed.
