"""Read-only frontend date tests; never rebuild or modify shared weather data."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parent
NODE = shutil.which("node") or "/Users/yyking/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node"


class HeaderDateTest(unittest.TestCase):
    def test_published_and_source_html_identical(self):
        self.assertEqual((ROOT / "index.html").read_bytes(), (ROOT / "dist/index.html").read_bytes())

    def test_weather_date_never_falls_back_to_usda_snapshot(self):
        source = next(line.strip() for line in (ROOT / "index.html").read_text().splitlines()
                      if line.strip().startswith("function indicatorUpdateDate("))
        cases = [
            {"snapshot_as_of_date":"2026-09-16", "five_region_production_weighted_weather_stress_display":{"common_cutoff_date":"2026-10-21"}, "regions":[{"date":"2026-10-22"}]},
            {"snapshot_as_of_date":"2026-09-16", "regions":[{"date":"2026-10-22"},{"date":"2026-10-20"}]},
            {"snapshot_as_of_date":"2026-09-16", "regions":[]},
            json.loads((ROOT / "data.json").read_text()),
        ]
        code = source + ";let b='';process.stdin.on('data',x=>b+=x);process.stdin.on('end',()=>process.stdout.write(JSON.stringify(JSON.parse(b).map(indicatorUpdateDate))));"
        result = subprocess.run([NODE, "-e", code], input=json.dumps(cases), text=True, capture_output=True, check=True)
        expected = ["2026-10-21", "2026-10-20", "暂无", cases[-1]["five_region_production_weighted_weather_stress_display"]["common_cutoff_date"]]
        self.assertEqual(json.loads(result.stdout), expected)

    def test_weather_data_update_date_uses_latest_trusted_weather_source(self):
        html = (ROOT / "index.html").read_text()
        source = next(line.strip() for line in html.splitlines()
                      if line.strip().startswith("function weatherDataUpdateDate("))
        cases = [
            {"snapshot_as_of_date":"2026-12-31", "regions":[{"date":"2026-10-22"},{"date":"2026-10-20"}]},
            {"regions":[{"date":"2026-10-22"}], "central_asia_watch":{"as_of_weather_date":"2026-12-06"}},
            {"regions":[{"date":"not-a-date"},{"date":"2026-02-30"}], "central_asia_watch":{"as_of_weather_date":"2026-10-20"}},
            {"regions":[], "central_asia_watch":{}},
            json.loads((ROOT / "data.json").read_text()),
        ]
        code = source + ";let b='';process.stdin.on('data',x=>b+=x);process.stdin.on('end',()=>process.stdout.write(JSON.stringify(JSON.parse(b).map(weatherDataUpdateDate))));"
        result = subprocess.run([NODE, "-e", code], input=json.dumps(cases), text=True, capture_output=True, check=True)
        live = cases[-1]
        latest = max([r["date"] for r in live["regions"]] + [live["central_asia_watch"]["as_of_weather_date"]])
        self.assertEqual(json.loads(result.stdout), [
            "2026-10-22", "2026-12-06", "2026-10-20", "暂无", latest
        ])

    def test_date_labels_are_in_the_correct_sections(self):
        html = (ROOT / "index.html").read_text()
        topbar = re.search(r'<header class="topbar">(.*?)</header>', html).group(1)
        self.assertIn('天气数据更新日 ${escapeHtml(weatherDataUpdateDate(DATA))}', topbar)
        self.assertIn('五区共同评分截止日 ${escapeHtml(indicatorUpdateDate(DATA))}', topbar)
        self.assertNotIn('snapshot_as_of_date', topbar)
        self.assertNotIn('USDA', topbar)
        supply = html.split('<h2>官方供需明细</h2>', 1)[1].split('<div class="balance">', 1)[0]
        self.assertIn('<p class="supply-date-note">USDA供需截止日：${escapeHtml(DATA.snapshot_as_of_date)}</p>', supply)
        self.assertIn('.section-head .supply-date-note{margin-top:5px;color:var(--muted);font-size:.75rem;font-weight:400}', html)

    def test_twenty_year_history_link_is_separate_and_mobile_dates_remain_visible(self):
        html = (ROOT / "index.html").read_text()
        self.assertIn('<button type="button" class="cotton-seasonal-button">查看总分季节图</button><a class="cotton-history-button" href="./history-20y.html" target="_blank" rel="noopener">20年历史回算（2005—2024）</a>', html)
        self.assertIn('另含2025/26；该历史回算口径与当前口径有别，请勿混用。', html)
        self.assertIn('@media(max-width:760px){.topbar{flex-wrap:wrap;min-width:0}.topbar .brand{min-width:0}.topbar .brand h1{overflow-wrap:anywhere}.topbar .fresh{display:grid;', html)

    def test_all_inline_javascript_parses_without_touching_outputs(self):
        paths = [ROOT / "data.json", ROOT / "dist/data.json"]
        before = [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
        html = (ROOT / "index.html").read_text()
        for source in re.findall(r'<script>(.*?)</script>', html, flags=re.S):
            subprocess.run([NODE, "--check"], input=source, text=True, capture_output=True, check=True)
        self.assertEqual(before, [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths])


if __name__ == "__main__":
    unittest.main()
