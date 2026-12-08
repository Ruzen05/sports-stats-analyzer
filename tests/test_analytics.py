"""Unit and integration tests for sports stats ingestion, analytics, SVG charts, and API/CLI."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from sports_stats_analyzer.cli import app as cli_app
from sports_stats_analyzer.services.analytics import compute_rolling_average
from sports_stats_analyzer.web import create_app


def test_rolling_average_calculation() -> None:
    assert compute_rolling_average([10.0, 20.0, 30.0, 40.0], window=2) == [
        10.0,
        15.0,
        25.0,
        35.0,
    ]


def test_ingest_cli_compare_chart_and_api(tmp_path: Path) -> None:
    sample_file = tmp_path / "matches.json"
    sample_file.write_text(
        json.dumps(
            [
                {
                    "player_name": "Alice",
                    "team": "Falcons",
                    "sport": "basketball",
                    "match_date": "2026-10-01",
                    "opponent": "Bears",
                    "points_or_runs": 28,
                    "assists_or_wickets": 6,
                    "minutes_or_balls": 34,
                },
                {
                    "player_name": "Alice",
                    "team": "Falcons",
                    "sport": "basketball",
                    "match_date": "2026-10-05",
                    "opponent": "Lions",
                    "points_or_runs": 32,
                    "assists_or_wickets": 8,
                    "minutes_or_balls": 36,
                },
                {
                    "player_name": "Bob",
                    "team": "Bears",
                    "sport": "basketball",
                    "match_date": "2026-10-02",
                    "opponent": "Falcons",
                    "points_or_runs": 18,
                    "assists_or_wickets": 4,
                    "minutes_or_balls": 30,
                },
            ]
        ),
        encoding="utf-8",
    )

    db_file = tmp_path / "sports.db"
    svg_file = tmp_path / "alice.svg"
    runner = CliRunner()

    r1 = runner.invoke(cli_app, ["ingest", str(sample_file), "--db", str(db_file)])
    assert r1.exit_code == 0, r1.output
    assert "Ingested 3 match records" in " ".join(r1.output.split())

    r2 = runner.invoke(
        cli_app, ["compare", "--player-a", "Alice", "--player-b", "Bob", "--db", str(db_file)]
    )
    assert r2.exit_code == 0, r2.output
    assert "Score leader: Alice" in " ".join(r2.output.split())

    r3 = runner.invoke(
        cli_app, ["chart", "--player", "Alice", "--out", str(svg_file), "--db", str(db_file)]
    )
    assert r3.exit_code == 0, r3.output
    assert "<svg" in svg_file.read_text(encoding="utf-8")

    client = TestClient(create_app(db_path=db_file))
    assert client.get("/health").json() == {"status": "ok"}
    comp = client.get("/api/compare?player_a=Alice&player_b=Bob")
    assert comp.status_code == 200
    assert comp.json()["leader_avg_score"] == "Alice"
    svg_resp = client.get("/api/players/Alice/chart.svg")
    assert svg_resp.status_code == 200
    assert "image/svg+xml" in svg_resp.headers["content-type"]
