#!/usr/bin/env node
// Zero-dependency CLI starter for the Helm Charts Search Scraper Apify Actor.
//
// Usage:
//   export APIFY_TOKEN="apify_api_..."
//   node node/helm_charts_cli.mjs
//   node node/helm_charts_cli.mjs --max-results 20 --output charts.json --csv charts.csv
//   node node/helm_charts_cli.mjs --dry-run

import { writeFileSync } from "node:fs";

const ACTOR_ID = "benthepythondev~helm-charts-search-scraper";
const API_BASE = "https://api.apify.com/v2";
const PRODUCT_URL = "https://apify.com/benthepythondev/helm-charts-search-scraper";
const TOKEN_URL = "https://console.apify.com/settings/integrations";
const ARTIFACT_HUB_PACKAGE_BASE = "https://artifacthub.io/packages/helm";
const DEFAULT_MAX_RESULTS = 3;
const MAX_RESULTS_LIMIT = 1000;
const START_EVENT_USD = 0.00005;
const RESULT_EVENT_USD = 0.0025;
const DEFAULT_MEMORY_MB = 512;

const ACTOR_FIELDS = [
  "id",
  "name",
  "url",
  "description",
  "packageurl",
  "source",
  "scraped_at",
];

const DERIVED_FIELDS = [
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
];

const CSV_COLUMNS = [...ACTOR_FIELDS, ...DERIVED_FIELDS];

function buildInput(maxResults = DEFAULT_MAX_RESULTS) {
  let maxInt = Number.parseInt(String(maxResults), 10);
  if (Number.isNaN(maxInt)) maxInt = DEFAULT_MAX_RESULTS;
  const clamped = Math.max(1, Math.min(MAX_RESULTS_LIMIT, maxInt));
  return { maxResults: clamped };
}

function estimateCap(actorInput, memoryMb = DEFAULT_MEMORY_MB) {
  const results = Math.max(0, Number.parseInt(String(actorInput.maxResults ?? 0), 10) || 0);
  const startEvents = Math.max(1, Math.ceil(Number(memoryMb) / 1024));
  return Number((startEvents * START_EVENT_USD + results * RESULT_EVENT_USD).toFixed(6));
}

function buildRunUrl(maxChargeUsd = null, timeoutSecs = null, memoryMb = null, apiBase = API_BASE) {
  const params = new URLSearchParams();
  if (maxChargeUsd !== null) params.set("maxTotalChargeUsd", Number(maxChargeUsd).toFixed(5));
  if (timeoutSecs !== null) params.set("timeout", String(Number.parseInt(timeoutSecs, 10)));
  if (memoryMb !== null) params.set("memory", String(Number.parseInt(memoryMb, 10)));
  const query = params.toString();
  return `${apiBase}/acts/${ACTOR_ID}/run-sync-get-dataset-items${query ? `?${query}` : ""}`;
}

function splitChartId(value) {
  if (value === null || value === undefined) return [null, null];
  const text = String(value).trim();
  if (!text) return [null, null];
  const slash = text.indexOf("/");
  if (slash === -1) return [null, text];
  const repo = text.slice(0, slash);
  const chart = text.slice(slash + 1);
  return [repo || null, chart || null];
}

function repoSlug(chartId) {
  return splitChartId(chartId)[0];
}

function chartName(chartId) {
  return splitChartId(chartId)[1];
}

function repoHost(url) {
  if (url === null || url === undefined) return null;
  const text = String(url).trim();
  if (!text || !text.includes("://")) return null;
  try {
    const parsed = new URL(text);
    return parsed.hostname ? parsed.hostname.toLowerCase() : null;
  } catch (error) {
    return null;
  }
}

function isOci(url) {
  if (url === null || url === undefined) return false;
  return String(url).trim().toLowerCase().startsWith("oci://");
}

function hasDescription(row) {
  const value = row.description;
  return value !== null && value !== undefined && String(value).trim() !== "";
}

function artifacthubUrl(row) {
  if (row.packageurl !== null && row.packageurl !== undefined && String(row.packageurl).trim()) {
    return String(row.packageurl).trim();
  }
  const repo = repoSlug(row.id);
  const chart = chartName(row.id);
  if (!repo || !chart) return null;
  return `${ARTIFACT_HUB_PACKAGE_BASE}/${encodeURIComponent(repo)}/${encodeURIComponent(chart)}`;
}

function rowFields(row) {
  return {
    chart_name: chartName(row.id),
    repo_slug: repoSlug(row.id),
    repo_host: repoHost(row.url),
    is_oci: isOci(row.url),
    has_description: hasDescription(row),
    artifacthub_url: artifacthubUrl(row),
  };
}

function runStats(rows) {
  const repos = new Set();
  let oci = 0;
  let missing = 0;
  for (const row of rows) {
    if (row.repo_slug) repos.add(row.repo_slug);
    if (row.is_oci === true) oci += 1;
    if (row.has_description !== true) missing += 1;
  }
  return {
    records_returned: rows.length,
    unique_repos: repos.size,
    oci_returned: oci,
    missing_description_returned: missing,
  };
}

function normalizeRows(rows) {
  const normalized = [];
  for (const row of rows) {
    if (row === null || typeof row !== "object" || Array.isArray(row)) continue;
    normalized.push({ ...row, ...rowFields(row) });
  }
  const stats = runStats(normalized);
  return normalized.map((row) => ({ ...row, ...stats }));
}

function csvValue(value) {
  if (value === null || value === undefined) return "";
  if (typeof value === "boolean") return value ? "true" : "false";
  const text = String(value);
  if (/[",\r\n]/.test(text)) return `"${text.replaceAll('"', '""')}"`;
  return text;
}

function writeCsv(rows, path) {
  const lines = [CSV_COLUMNS.join(",")];
  for (const row of rows) {
    lines.push(CSV_COLUMNS.map((column) => csvValue(row[column])).join(","));
  }
  writeFileSync(path, `${lines.join("\n")}\n`, "utf8");
}

function summarize(rows) {
  if (!rows.length) return "0 chart records returned";
  const stats = runStats(rows);
  return (
    `${stats.records_returned} chart record(s), ` +
    `${stats.unique_repos} unique repo(s), ` +
    `${stats.oci_returned} OCI, ` +
    `${stats.missing_description_returned} without description`
  );
}

function parseArgs(argv) {
  const args = {
    maxResults: DEFAULT_MAX_RESULTS,
    maxCharge: null,
    timeout: null,
    memory: DEFAULT_MEMORY_MB,
    token: null,
    output: null,
    csvPath: null,
    dryRun: false,
  };
  const valueFlags = new Map([
    ["--max-results", "maxResults"],
    ["--max-charge", "maxCharge"],
    ["--timeout", "timeout"],
    ["--memory", "memory"],
    ["--token", "token"],
    ["--output", "output"],
    ["--csv", "csvPath"],
  ]);
  for (let i = 0; i < argv.length; i += 1) {
    const item = argv[i];
    if (item === "--dry-run") {
      args.dryRun = true;
      continue;
    }
    if (item === "--help" || item === "-h") {
      printHelp();
      process.exit(0);
    }
    if (!valueFlags.has(item)) {
      fail(`unknown option ${item}`);
    }
    const key = valueFlags.get(item);
    i += 1;
    if (i >= argv.length) fail(`${item} requires a value`);
    const raw = argv[i];
    if (["maxResults", "timeout", "memory"].includes(key)) {
      if (!/^-?\d+$/.test(raw)) fail(`${item} requires an integer`);
      args[key] = Number.parseInt(raw, 10);
    } else if (key === "maxCharge") {
      const num = Number(raw);
      if (!Number.isFinite(num)) fail(`${item} requires a number`);
      args[key] = num;
    } else {
      args[key] = raw;
    }
  }
  return args;
}

function printHelp() {
  console.log(
    [
      "Fetch Helm chart records with the Helm Charts Search Scraper Apify Actor.",
      "",
      "Options:",
      "  --max-results N      Maximum records saved by the Actor, 1-1000 (default 3)",
      "  --max-charge USD     Apify maxTotalChargeUsd cap; defaults to the computed worst case",
      "  --timeout SECS       Apify run timeout in seconds",
      "  --memory MB          Apify run memory in MB (default 512)",
      "  --token TOKEN        Apify token (default: APIFY_TOKEN environment variable)",
      "  --output FILE        Write the full JSON rows to this file",
      "  --csv FILE           Write a flat CSV to this file",
      "  --dry-run            Print the request without calling Apify",
      "",
      `Actor page: ${PRODUCT_URL}`,
    ].join("\n"),
  );
}

function fail(message) {
  console.error(`Input error: ${message}`);
  process.exit(2);
}

async function fetchRows(actorInput, token, maxChargeUsd, timeoutSecs, memoryMb) {
  const url = buildRunUrl(maxChargeUsd, timeoutSecs, memoryMb);
  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        "User-Agent": "starter-helm-charts-search-scraper/1.0",
      },
      body: JSON.stringify(actorInput),
    });
  } catch (error) {
    throw new Error(`Could not reach the Apify API: ${error.message}`);
  }
  const text = await response.text();
  if (!response.ok) {
    throw new Error(`Apify API returned HTTP ${response.status}: ${text.slice(0, 500)}`);
  }
  let payload;
  try {
    payload = JSON.parse(text);
  } catch (error) {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  if (!Array.isArray(payload)) {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  return payload;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.memory < 128) fail("--memory must be at least 128");
  const payload = buildInput(args.maxResults);
  const computedCap = estimateCap(payload, args.memory);
  const cap = args.maxCharge !== null ? args.maxCharge : computedCap;
  if (!(cap > 0)) fail("--max-charge must be greater than 0");
  const url = buildRunUrl(cap, args.timeout, args.memory);
  if (args.dryRun) {
    console.log(
      JSON.stringify(
        {
          url,
          input: payload,
          max_total_charge_usd: cap,
          estimated_max_charge_usd: computedCap,
        },
        null,
        2,
      ),
    );
    return;
  }
  const token = args.token || process.env.APIFY_TOKEN || "";
  if (!token) {
    console.error(
      `Missing APIFY_TOKEN. Get a free token at ${TOKEN_URL} and export APIFY_TOKEN.`,
    );
    process.exit(2);
  }
  let rows;
  try {
    rows = await fetchRows(payload, token, cap, args.timeout, args.memory);
  } catch (error) {
    console.error(error.message);
    process.exit(1);
  }
  const normalized = normalizeRows(rows);
  if (args.output) {
    writeFileSync(args.output, `${JSON.stringify(normalized, null, 2)}\n`, "utf8");
  }
  if (args.csvPath) {
    writeCsv(normalized, args.csvPath);
  }
  if (args.output || args.csvPath) {
    console.error(summarize(normalized));
    if (args.output) console.error(`JSON: ${args.output}`);
    if (args.csvPath) console.error(`CSV: ${args.csvPath}`);
  } else {
    console.log(JSON.stringify(normalized, null, 2));
  }
}

await main();
