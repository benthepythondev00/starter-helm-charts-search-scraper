# Helm Charts Search Scraper starter: research and verification notes

Checked on 2026-12-17 against the live Apify API, the live Actor build, the Actor source, the public Artifact Hub charts search API, Artifact Hub and Helm documentation, related Apify Store listings and live Actor runs.

## Product facts

- Actor: `benthepythondev/helm-charts-search-scraper` (id `96sPOKItmB2CPQHho`), page https://apify.com/benthepythondev/helm-charts-search-scraper
- Live title: "Helm Charts Search Scraper"
- Actor stats from the live API on 2026-12-17 before this job's runs: 119 total runs, 2 total users, 1 monthly user, 29 of 29 public runs succeeded in the last 30 days, no ratings or written reviews, 0 bookmarks
- Created 2026-07-28, last modified 2026-11-16; the only build is `1.0.1` (`biaoRGcDetjfJcfJw`, finished 2026-07-28T11:56:34.900Z), status SUCCEEDED
- Default run options on the Actor: build `latest`, timeout 300 seconds, memory 512 MB (the starter pins `memory=512` so the start event is charged once)
- Input schema: only `maxResults` (integer 1 to 1000, default and prefill 3)
- Output: one row per chart record with `id`, `name`, `url`, `description`, `packageurl`, `source` and `scraped_at`
- Live sample run used for example rows: run `NOtxeNZFvfYOhgr3r`, dataset `XeuP392d1yJ4VewiX`, started 2026-12-17T01:17:16.905Z, finished 2026-12-17T01:17:21.072Z, build 1.0.1, SUCCEEDED, 3 rows for `{"maxResults":3}`, reported usage $0.000185

### Live pricing (pay per event, per plan)

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.0025 | $0.00225 | $0.002125 | $0.002 | $0.001875 | $0.00175 |

The Free plan price is $2.50 per 1,000 results. The Store page lists "from $2.00 / 1,000 results", which is the Gold plan rate. The Diamond plan rate is $1.75 per 1,000 results. The start event is charged once per GB of memory, minimum one event. The pricing record started on 2026-07-28.

## Source behavior verified from helm-charts-search-scraper/apify-actor/src/main.py

- Validates `maxResults` as an integer clamped to 1 to 1000 (default 3).
- Configures `https://hub.helm.sh/api/chartsvc/v1/charts/search?q=nginx` with empty `params` and sends it with httpx and redirects enabled. In httpx 0.28, passing `params={}` replaces the URL query string with an empty one, which drops `?q=nginx`. A direct reproduction on 2026-12-17 returned 19,341 rows and URL `https://artifacthub.io/api/chartsvc/v1/charts/search` with `params={}`, versus 333 rows and URL `?q=nginx` with `params=None`.
- As a result, the effective upstream request has no query parameter. The deployed build matches the local package byte for byte (checked with `scripts/ops/live_source.py`), and live run `NOtxeNZFvfYOhgr3r` returned the first 3 records in feed order (`mya/12factor`, `jeffresc/13ft`, `gabibbo97/389ds`), matching the no-query response.
- Retries transient timeouts, 408, 425, 429, 500, 502, 503 and 504 responses up to 4 attempts with linear backoff (2, 4 and 6 seconds). A missing response after retries raises `RuntimeError` and fails the run.
- Maps 4 source paths into 5 data fields: `id` to `id`, `attributes.repo.name` to `name`, `attributes.repo.url` to `url`, `attributes.description` to `description`, and `artifactHub.packageUrl` to `packageurl`. Adds `source` (`Helm Hub charts`) and `scraped_at` (UTC ISO timestamp), then slices to `maxResults`.
- When the upstream response yields no rows, raises `RuntimeError` with the message "Helm Hub charts returned no matching records. Check the input filters and try again." and does not write a placeholder row.
- Uses no proxy, no upstream key, no Artifact Hub account and no pagination. It does not fetch chart versions, app versions, maintainers, stars, downloads, keywords, README content or OCI digests.

## Live upstream probes (2026-12-17)

- `https://hub.helm.sh/api/chartsvc/v1/charts/search?q=nginx` answered HTTP 301 redirecting to `https://artifacthub.io:443/api/chartsvc/v1/charts/search?q=nginx`, which answered HTTP 200 with 333 records.
- `https://artifacthub.io/api/chartsvc/v1/charts/search` (no query) answered HTTP 200 with 19,340 records in the probe used for the snapshot and 19,341 records in the httpx reproduction moments later. The first row was `mya/12factor` with `name: mya`, `url: https://mya.sh`, `description` about the 12-factor application pattern, and `packageurl: https://artifacthub.io/packages/helm/mya/12factor`.
- The third row was `gabibbo97/389ds` with a GitHub Pages repository URL and description "389 Directory Server". The second row was `jeffresc/13ft` with `url: https://charts.jeffresc.dev` and description "Custom 12ft.io replacement".
- A query with an OCI registry URL example from the `q=nginx` response (`cloudpirates-nginx/nginx`) showed `url: oci://registry-1.docker.io/cloudpirates/nginx`, which is why `repo_host` and `is_oci` are included as derived fields.
- `https://artifacthub.io/docs/api/`, `https://artifacthub.io/terms-of-use`, `https://artifacthub.io/docs/topics/repositories/helm-charts/`, `https://helm.sh/docs/topics/charts/` and `https://helm.sh/docs/helm/helm_search_hub/` all answered HTTP 200.

## Adjacent and competing Store listings (Apify Store API, 2026-12-17)

The Store search for `helm` returned 10 listings and the search for `artifacthub` returned 9 listings. Direct Helm and Artifact Hub listings are small: each checked listing had 1 monthly user and no written reviews or ratings. Our Actor had 2 total users and 1 monthly user, so discovery and first-run clarity are the main gaps.

| Actor | Price on Free plan | Users (total / 30d) | Rating | Notes |
| --- | --- | --- | --- | --- |
| https://apify.com/best_celerytop/artifact-hub-scraper | $0.00005 start plus $0.001 per package | 2 / 1 | No ratings | Helm charts, operators and Kubernetes packages; 46 total runs; created 2026-11-15 |
| https://apify.com/parseforge/artifacthub-helm-charts-scraper | $0.021 per result | 2 / 1 | No ratings | Artifact Hub Helm charts; 180 total runs; created 2026-05-26 |
| https://apify.com/beerkaydgn/artifacthub-kubernetes-helm-cloudnative-scraper | $0.1 start plus $0.014 per result | 2 / 1 | No ratings | Artifact Hub Kubernetes, Helm and CNCF records; 20 total runs; created 2026-10-29 |
| https://apify.com/b2b_lead_generation/artifact-hub-helm-charts-scraper | $0.00599 per result | 2 / 1 | No ratings | Artifact Hub Helm charts; 35 total runs; created 2026-10-24 |
| https://apify.com/benthepythondev/artifacthub-packages-scraper | $0.00005 start plus $0.002 per result | 2 / 1 | No ratings | Our related Actor for Helm and OCI package data; 132 total runs; created 2026-07-16 |
| https://apify.com/benthepythondev/helm-charts-search-scraper | $0.00005 start plus $0.0025 per result ($2.50 per 1,000; Gold $0.002) | 2 / 1 | No ratings | This Actor: 7 output fields and a first-N chart export; 119 total runs before this job's runs |

The Store API returned no written review text for these listings. Direct competitors are priced between $0.001 and $0.021 per record on the Free plan, so our $0.0025 per result is in the middle of the direct field and below the $0.014 and $0.021 listings checked above.

## Voice of the customer and market context

- The checked adjacent listings have no ratings or written reviews, so there is no category review text to quote.
- Apify buyer preferences recorded in the engine playbook: buyers value clean data, per-run spending caps and easy API or workflow use, and dislike costs that climb at scale and runs without a cost estimate (https://www.trustpilot.com/review/apify.com?page=3).
- The starter answers these signals with a computed `maxTotalChargeUsd` cap, a `--dry-run` preview, zero-dependency CLIs, derived chart and repo fields, explicit failure behavior and a plain statement that the Actor returns the first N records from the feed without keyword search or pagination. Exact category revenue and conversion rates are not public, so this research makes no revenue claim.

## Data rights and attribution

- The Actor calls the public Artifact Hub API through the `hub.helm.sh` redirect without a key. It does not scrape the Artifact Hub website, bypass authentication or copy a competitor implementation.
- Artifact Hub is a CNCF project that indexes chart metadata published by chart repositories. The current access and use terms live at https://artifacthub.io/terms-of-use, the API documentation at https://artifacthub.io/docs/api/ and the Helm charts documentation at https://artifacthub.io/docs/topics/repositories/helm-charts/.
- Chart metadata belongs to its publishing repositories and is subject to each chart's license. Check the repository license and the [Helm charts documentation](https://helm.sh/docs/topics/charts/) before commercial use or redistribution.
- Every row preserves `source`, `scraped_at` and `packageurl`. The starter links only to Apify pages, Apify API documentation, Artifact Hub documentation and Helm documentation. It copies no competitor code, branding, listing text or review content into the package.
- The Actor package metadata paths in `.actor/actor.json` were changed from `./Dockerfile` and `./README.md` to `../Dockerfile` and `../README.md` so apify-cli 1.15 accepts the package layout. The Actor source and Store listing text were not changed.

## Why a starter for this actor

- No public starter repository existed for this actor: `gh api repos/benthepythondev00/starter-helm-charts-search-scraper` returned 404 on 2026-12-17, and no `helm-charts-search-scraper` starter directory existed under `_marketing/ecosystem/`.
- The Actor had 1 monthly user and 2 total users while 29 of 29 public runs succeeded in the last 30 days. Direct Helm and Artifact Hub listings also had 1 monthly user each, so the gap is discovery and a clear first run rather than reliability.
- The default input returns the first 3 records from a 19,340-record feed. The starter makes the first-N behavior explicit, adds a cost cap preview, documents that `name` is the repository name, and adds derived chart and repository fields so joins and exports need less glue code.
- The Actor returns 7 fields. The starter adds `chart_name`, `repo_slug`, `repo_host`, `is_oci`, `has_description`, `artifacthub_url` and run-level counts.

## What the starter adds beyond the raw Actor

| Field | Rule |
| --- | --- |
| `chart_name` | Part after the first `/` in `id`; equal to `id` when there is no slash; `null` when `id` is empty |
| `repo_slug` | Part before the first `/` in `id`; `null` when there is no slash or `id` is empty |
| `repo_host` | Lowercase hostname from `url`; `null` when `url` is missing or has no scheme |
| `is_oci` | `true` when `url` starts with `oci://`, otherwise `false` |
| `has_description` | `true` when `description` contains non-whitespace text |
| `artifacthub_url` | `packageurl` when present; otherwise `https://artifacthub.io/packages/helm/{repo_slug}/{chart_name}` when both parts exist; else `null` |
| `records_returned` | Number of chart rows in the run |
| `unique_repos` | Number of distinct non-empty `repo_slug` values in the returned rows |
| `oci_returned` | Rows with `is_oci` equal to `true` |
| `missing_description_returned` | Rows with `has_description` equal to `false` |

The CLIs also clamp `maxResults` to 1 to 1000, compute the Free-plan worst-case `maxTotalChargeUsd` from `maxResults` and memory, set `memory=512` so the start event is one event, support JSON and CSV output with lowercase booleans, and print the exact request with `--dry-run` without reading `APIFY_TOKEN`.

## Verified commands

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
python3 python/helm_charts_cli.py --max-results 20 --dry-run
node node/helm_charts_cli.mjs --max-results 20 --dry-run
```

## Sources

- https://apify.com/benthepythondev/helm-charts-search-scraper
- https://api.apify.com/v2/acts/96sPOKItmB2CPQHho
- https://apify.com/benthepythondev/helm-charts-search-scraper.md
- https://apify.com/benthepythondev/helm-charts-search-scraper/api/openapi
- https://artifacthub.io/api/chartsvc/v1/charts/search
- https://hub.helm.sh/api/chartsvc/v1/charts/search
- https://artifacthub.io/docs/api/
- https://artifacthub.io/terms-of-use
- https://artifacthub.io/docs/topics/repositories/helm-charts/
- https://helm.sh/docs/topics/charts/
- https://helm.sh/docs/helm/helm_search_hub/
- https://apify.com/best_celerytop/artifact-hub-scraper
- https://apify.com/parseforge/artifacthub-helm-charts-scraper
- https://apify.com/beerkaydgn/artifacthub-kubernetes-helm-cloudnative-scraper
- https://apify.com/b2b_lead_generation/artifact-hub-helm-charts-scraper
- https://apify.com/benthepythondev/artifacthub-packages-scraper
- https://www.trustpilot.com/review/apify.com?page=3
- https://docs.apify.com/platform/actors/monetize/pay-per-event
