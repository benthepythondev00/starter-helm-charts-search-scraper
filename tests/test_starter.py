import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import helm_charts_cli  # noqa: E402

RAW_ROWS = [
    {
        "id": "mya/12factor",
        "name": "mya",
        "url": "https://mya.sh",
        "description": "Easily deploy any application that conforms to the 12-factor application patterns. Kubernetes helps provide a platform for many of the 12factor patterns. This chart attempts to help streamline the management of configuration, log streams, and execution of administrative tasks.",
        "packageurl": "https://artifacthub.io/packages/helm/mya/12factor",
        "source": "Helm Hub charts",
        "scraped_at": "2026-12-17T01:17:20.426466+00:00",
    },
    {
        "id": "jeffresc/13ft",
        "name": "jeffresc",
        "url": "https://charts.jeffresc.dev",
        "description": "Custom 12ft.io replacement",
        "packageurl": "https://artifacthub.io/packages/helm/jeffresc/13ft",
        "source": "Helm Hub charts",
        "scraped_at": "2026-12-17T01:17:20.426535+00:00",
    },
    {
        "id": "gabibbo97/389ds",
        "name": "gabibbo97",
        "url": "https://gabibbo97.github.io/charts/",
        "description": "389 Directory Server",
        "packageurl": "https://artifacthub.io/packages/helm/gabibbo97/389ds",
        "source": "Helm Hub charts",
        "scraped_at": "2026-12-17T01:17:20.426551+00:00",
    },
]

INCOMPLETE_ROW = {
    "id": "",
    "name": "",
    "url": "not-a-url",
    "description": "",
    "packageurl": "",
    "source": "Helm Hub charts",
    "scraped_at": "",
}

OCI_ROW = {
    "id": "cloudpirates-nginx/nginx",
    "name": "cloudpirates-nginx",
    "url": "oci://registry-1.docker.io/cloudpirates/nginx",
    "description": "Nginx is a high-performance HTTP server and reverse proxy.",
    "packageurl": "",
    "source": "Helm Hub charts",
    "scraped_at": "2026-12-17T01:20:00Z",
}


class HelmChartsStarterTests(unittest.TestCase):
    def test_build_input_defaults_and_clamping(self) -> None:
        self.assertEqual(helm_charts_cli.build_input(), {"maxResults": 3})
        self.assertEqual(helm_charts_cli.build_input(5000), {"maxResults": 1000})
        self.assertEqual(helm_charts_cli.build_input(0), {"maxResults": 1})
        self.assertEqual(helm_charts_cli.build_input("-4"), {"maxResults": 1})
        self.assertEqual(helm_charts_cli.build_input("20"), {"maxResults": 20})
        self.assertEqual(helm_charts_cli.build_input("not-a-number"), {"maxResults": 3})
        self.assertEqual(helm_charts_cli.build_input(None), {"maxResults": 3})

    def test_estimate_cap_and_run_url(self) -> None:
        payload = helm_charts_cli.build_input(max_results=3)
        self.assertAlmostEqual(helm_charts_cli.estimate_cap(payload), 0.00755, places=6)
        one = helm_charts_cli.build_input(max_results=1)
        self.assertAlmostEqual(helm_charts_cli.estimate_cap(one), 0.00255, places=6)
        twenty = helm_charts_cli.build_input(max_results=20)
        self.assertAlmostEqual(helm_charts_cli.estimate_cap(twenty), 0.05005, places=6)
        schema_max = helm_charts_cli.build_input(max_results=1000)
        self.assertAlmostEqual(helm_charts_cli.estimate_cap(schema_max), 2.50005, places=6)
        self.assertAlmostEqual(
            helm_charts_cli.estimate_cap(payload, memory_mb=2048),
            0.0076,
            places=6,
        )
        url = helm_charts_cli.build_run_url(max_charge_usd=0.00755, memory_mb=512)
        self.assertIn(
            "/acts/benthepythondev~helm-charts-search-scraper/run-sync-get-dataset-items?",
            url,
        )
        self.assertIn("maxTotalChargeUsd=0.00755", url)
        self.assertIn("memory=512", url)

    def test_chart_id_splitting(self) -> None:
        self.assertEqual(
            helm_charts_cli.split_chart_id("mya/12factor"), ("mya", "12factor")
        )
        self.assertEqual(
            helm_charts_cli.split_chart_id("abc/def/ghi"), ("abc", "def/ghi")
        )
        self.assertEqual(helm_charts_cli.split_chart_id("plain-chart"), (None, "plain-chart"))
        self.assertEqual(helm_charts_cli.split_chart_id("  mya/12factor  "), ("mya", "12factor"))
        self.assertEqual(helm_charts_cli.split_chart_id(""), (None, None))
        self.assertEqual(helm_charts_cli.split_chart_id(None), (None, None))
        self.assertEqual(helm_charts_cli.split_chart_id("/chart"), (None, "chart"))
        self.assertEqual(helm_charts_cli.split_chart_id("repo/"), ("repo", None))
        self.assertIsNone(helm_charts_cli.repo_slug("plain-chart"))
        self.assertEqual(helm_charts_cli.chart_name("plain-chart"), "plain-chart")

    def test_repo_host_and_oci_detection(self) -> None:
        self.assertEqual(helm_charts_cli.repo_host("https://mya.sh"), "mya.sh")
        self.assertEqual(
            helm_charts_cli.repo_host("https://MYA.SH/charts/?x=1"), "mya.sh"
        )
        self.assertEqual(
            helm_charts_cli.repo_host("oci://registry-1.docker.io/cloudpirates/nginx"),
            "registry-1.docker.io",
        )
        self.assertEqual(helm_charts_cli.repo_host("https://example.com:8443/charts"), "example.com")
        self.assertIsNone(helm_charts_cli.repo_host("mya.sh"))
        self.assertIsNone(helm_charts_cli.repo_host("not-a-url"))
        self.assertIsNone(helm_charts_cli.repo_host("http://"))
        self.assertIsNone(helm_charts_cli.repo_host(""))
        self.assertIsNone(helm_charts_cli.repo_host(None))
        self.assertTrue(helm_charts_cli.is_oci("oci://registry-1.docker.io/cloudpirates/nginx"))
        self.assertTrue(helm_charts_cli.is_oci(" OCI://registry.example.com/chart "))
        self.assertFalse(helm_charts_cli.is_oci("https://mya.sh"))
        self.assertFalse(helm_charts_cli.is_oci(""))
        self.assertFalse(helm_charts_cli.is_oci(None))

    def test_has_description_and_artifacthub_url(self) -> None:
        self.assertTrue(helm_charts_cli.has_description(RAW_ROWS[0]))
        self.assertFalse(helm_charts_cli.has_description(INCOMPLETE_ROW))
        self.assertFalse(helm_charts_cli.has_description({"description": "   "}))
        self.assertFalse(helm_charts_cli.has_description({}))
        self.assertEqual(
            helm_charts_cli.artifacthub_url(RAW_ROWS[0]),
            "https://artifacthub.io/packages/helm/mya/12factor",
        )
        self.assertEqual(
            helm_charts_cli.artifacthub_url(OCI_ROW),
            "https://artifacthub.io/packages/helm/cloudpirates-nginx/nginx",
        )
        self.assertEqual(
            helm_charts_cli.artifacthub_url(
                {"id": "repo/a b", "packageurl": "   "}
            ),
            "https://artifacthub.io/packages/helm/repo/a%20b",
        )
        self.assertIsNone(
            helm_charts_cli.artifacthub_url({"id": "plain-chart", "packageurl": ""})
        )
        self.assertIsNone(helm_charts_cli.artifacthub_url(INCOMPLETE_ROW))

    def test_normalize_rows_adds_derived_fields_and_run_stats(self) -> None:
        rows = helm_charts_cli.normalize_rows(RAW_ROWS)
        self.assertEqual(len(rows), 3)
        first = rows[0]
        self.assertEqual(first["chart_name"], "12factor")
        self.assertEqual(first["repo_slug"], "mya")
        self.assertEqual(first["repo_host"], "mya.sh")
        self.assertFalse(first["is_oci"])
        self.assertTrue(first["has_description"])
        self.assertEqual(
            first["artifacthub_url"], "https://artifacthub.io/packages/helm/mya/12factor"
        )
        self.assertEqual(first["records_returned"], 3)
        self.assertEqual(first["unique_repos"], 3)
        self.assertEqual(first["oci_returned"], 0)
        self.assertEqual(first["missing_description_returned"], 0)
        self.assertEqual(first["name"], "mya")
        self.assertEqual(first["source"], "Helm Hub charts")
        self.assertEqual(rows[2]["chart_name"], "389ds")
        self.assertEqual(rows[2]["repo_host"], "gabibbo97.github.io")
        self.assertEqual(
            rows[2]["artifacthub_url"],
            "https://artifacthub.io/packages/helm/gabibbo97/389ds",
        )

    def test_normalize_rows_handles_oci_incomplete_and_duplicate_repos(self) -> None:
        rows = helm_charts_cli.normalize_rows(
            [OCI_ROW, INCOMPLETE_ROW, {**RAW_ROWS[0], "id": "mya/other-chart"}]
        )
        self.assertEqual(len(rows), 3)
        oci = rows[0]
        self.assertTrue(oci["is_oci"])
        self.assertEqual(oci["repo_host"], "registry-1.docker.io")
        self.assertEqual(oci["chart_name"], "nginx")
        self.assertEqual(oci["repo_slug"], "cloudpirates-nginx")
        self.assertEqual(
            oci["artifacthub_url"],
            "https://artifacthub.io/packages/helm/cloudpirates-nginx/nginx",
        )
        incomplete = rows[1]
        self.assertIsNone(incomplete["chart_name"])
        self.assertIsNone(incomplete["repo_slug"])
        self.assertIsNone(incomplete["repo_host"])
        self.assertFalse(incomplete["is_oci"])
        self.assertFalse(incomplete["has_description"])
        self.assertIsNone(incomplete["artifacthub_url"])
        self.assertEqual(incomplete["records_returned"], 3)
        self.assertEqual(incomplete["unique_repos"], 2)
        self.assertEqual(incomplete["oci_returned"], 1)
        self.assertEqual(incomplete["missing_description_returned"], 1)
        self.assertEqual(rows[2]["repo_slug"], "mya")

    def test_normalize_row_and_summarize(self) -> None:
        rows = helm_charts_cli.normalize_rows(RAW_ROWS)
        self.assertEqual(
            helm_charts_cli.summarize(rows),
            "3 chart record(s), 3 unique repo(s), 0 OCI, 0 without description",
        )
        self.assertEqual(helm_charts_cli.summarize([]), "0 chart records returned")
        mixed = helm_charts_cli.normalize_rows([OCI_ROW, INCOMPLETE_ROW])
        self.assertEqual(
            helm_charts_cli.summarize(mixed),
            "2 chart record(s), 1 unique repo(s), 1 OCI, 1 without description",
        )
        single = helm_charts_cli.normalize_row(RAW_ROWS[0])
        self.assertEqual(single["records_returned"], 1)
        self.assertEqual(single["unique_repos"], 1)
        self.assertIsNone(helm_charts_cli.normalize_row("not-a-row"))

    def test_csv_output_keeps_all_columns(self) -> None:
        rows = helm_charts_cli.normalize_rows([RAW_ROWS[0], OCI_ROW, INCOMPLETE_ROW])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "charts.csv"
            helm_charts_cli.write_csv(rows, str(path))
            with path.open(encoding="utf-8") as handle:
                out = list(csv.DictReader(handle))
        self.assertEqual(len(out), 3)
        self.assertEqual(list(out[0].keys()), helm_charts_cli.CSV_COLUMNS)
        self.assertEqual(len(helm_charts_cli.CSV_COLUMNS), 17)
        self.assertEqual(out[0]["id"], "mya/12factor")
        self.assertEqual(out[0]["chart_name"], "12factor")
        self.assertEqual(out[0]["is_oci"], "false")
        self.assertEqual(out[0]["has_description"], "true")
        self.assertEqual(out[0]["records_returned"], "3")
        self.assertEqual(out[0]["unique_repos"], "2")
        self.assertEqual(out[0]["oci_returned"], "1")
        self.assertEqual(out[0]["missing_description_returned"], "1")
        self.assertEqual(out[1]["is_oci"], "true")
        self.assertEqual(out[2]["id"], "")
        self.assertEqual(out[2]["repo_host"], "")
        self.assertEqual(out[2]["artifacthub_url"], "")
        self.assertEqual(out[2]["has_description"], "false")

    def test_python_cli_dry_run(self) -> None:
        result = subprocess.run(
            [sys.executable, "python/helm_charts_cli.py", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        payload = json.loads(result.stdout)
        self.assertEqual(payload["input"], {"maxResults": 3})
        self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00755, places=6)
        self.assertAlmostEqual(payload["estimated_max_charge_usd"], 0.00755, places=6)
        self.assertIn("memory=512", payload["url"])
        self.assertIn("maxTotalChargeUsd=0.00755", payload["url"])

        custom = subprocess.run(
            [
                sys.executable,
                "python/helm_charts_cli.py",
                "--max-results",
                "20",
                "--max-charge",
                "0.06",
                "--dry-run",
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        out = json.loads(custom.stdout)
        self.assertEqual(out["input"], {"maxResults": 20})
        self.assertAlmostEqual(out["max_total_charge_usd"], 0.06, places=6)
        self.assertAlmostEqual(out["estimated_max_charge_usd"], 0.05005, places=6)

        clamped = subprocess.run(
            [
                sys.executable,
                "python/helm_charts_cli.py",
                "--max-results",
                "5000",
                "--dry-run",
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        payload = json.loads(clamped.stdout)
        self.assertEqual(payload["input"], {"maxResults": 1000})
        self.assertAlmostEqual(payload["max_total_charge_usd"], 2.50005, places=6)

    def test_cli_invalid_input_exits_nonzero(self) -> None:
        py = subprocess.run(
            [sys.executable, "python/helm_charts_cli.py", "--memory", "64", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(py.returncode, 2)
        self.assertIn("Input error", py.stderr)
        node = subprocess.run(
            ["node", "node/helm_charts_cli.mjs", "--max-charge", "0", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(node.returncode, 2)
        self.assertIn("Input error", node.stderr)
        node_unknown = subprocess.run(
            ["node", "node/helm_charts_cli.mjs", "--unknown", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(node_unknown.returncode, 2)
        self.assertIn("Input error", node_unknown.stderr)

    def test_node_cli_dry_run(self) -> None:
        result = subprocess.run(
            ["node", "node/helm_charts_cli.mjs", "--dry-run"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        payload = json.loads(result.stdout)
        self.assertEqual(payload["input"], {"maxResults": 3})
        self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00755, places=6)
        self.assertIn("memory=512", payload["url"])

    def test_python_and_node_dry_run_agree(self) -> None:
        args = [
            "--max-results",
            "20",
            "--max-charge",
            "0.06",
            "--timeout",
            "120",
            "--dry-run",
        ]
        py = subprocess.run(
            [sys.executable, "python/helm_charts_cli.py", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        node = subprocess.run(
            ["node", "node/helm_charts_cli.mjs", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertEqual(json.loads(py.stdout), json.loads(node.stdout))

    def test_sample_output_and_snapshot_contract(self) -> None:
        sample = json.loads((ROOT / "examples/sample-output.json").read_text(encoding="utf-8"))
        self.assertEqual(sample, helm_charts_cli.normalize_rows(RAW_ROWS))
        sample_input = json.loads((ROOT / "examples/sample-input.json").read_text(encoding="utf-8"))
        self.assertEqual(sample_input, {"maxResults": 3})
        snapshot = json.loads((ROOT / "schema/actor-snapshot.json").read_text(encoding="utf-8"))
        self.assertEqual(snapshot["actor"]["id"], "96sPOKItmB2CPQHho")
        self.assertEqual(snapshot["actor"]["fullName"], "benthepythondev/helm-charts-search-scraper")
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["FREE"],
            0.0025,
            places=6,
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["GOLD"],
            0.002,
            places=6,
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-actor-start"]["FREE"],
            0.00005,
            places=6,
        )
        self.assertEqual(snapshot["sampleRun"]["runId"], "NOtxeNZFvfYOhgr3r")
        self.assertEqual(snapshot["sampleRun"]["datasetId"], "XeuP392d1yJ4VewiX")
        self.assertEqual(snapshot["sampleRun"]["rows"], 3)
        self.assertEqual(snapshot["defaultRunOptions"]["memoryMbytes"], 512)
        self.assertEqual(snapshot["upstream"]["recordsObserved"], 19340)
        self.assertFalse(snapshot["upstream"]["queryParametersSent"])
        self.assertEqual(snapshot["verifiedAt"], "2026-12-17")

    def test_schema_copies_are_valid(self) -> None:
        input_schema = json.loads((ROOT / "schema/input-schema.json").read_text(encoding="utf-8"))
        self.assertEqual(list(input_schema["properties"].keys()), ["maxResults"])
        self.assertEqual(input_schema["properties"]["maxResults"]["default"], 3)
        self.assertEqual(input_schema["properties"]["maxResults"]["prefill"], 3)
        self.assertEqual(input_schema["properties"]["maxResults"]["minimum"], 1)
        self.assertEqual(input_schema["properties"]["maxResults"]["maximum"], 1000)
        dataset_schema = json.loads((ROOT / "schema/dataset-schema.json").read_text(encoding="utf-8"))
        fields = dataset_schema["views"]["overview"]["transformation"]["fields"]
        self.assertEqual(
            fields,
            [
                "id",
                "name",
                "url",
                "description",
                "packageurl",
                "source",
                "scraped_at",
            ],
        )
        output_schema = json.loads((ROOT / "schema/output-schema.json").read_text(encoding="utf-8"))
        self.assertIn("results", output_schema["properties"])

    def test_readme_and_skill_contract(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "https://apify.com/benthepythondev/helm-charts-search-scraper",
            "python/helm_charts_cli.py",
            "node/helm_charts_cli.mjs",
            "maxTotalChargeUsd",
            "maxResults",
            "artifacthub.io",
            "chart_name",
            "repo_host",
            "is_oci",
            "artifacthub_url",
            "0.00755",
        ):
            self.assertIn(needle, readme)
        skill = (ROOT / "skills/helm-charts-search-scraper-starter/SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertTrue(skill.startswith("---\nname: helm-charts-search-scraper-starter\n"))
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("Helm Charts Search Scraper", llms)
        self.assertIn("maxResults", llms)
        self.assertIn("artifacthub.io", llms)
        self.assertIn("chart_name", llms)
        self.assertIn("is_oci", llms)


if __name__ == "__main__":
    unittest.main()
