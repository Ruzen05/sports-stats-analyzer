"""SQLite storage and CSV/JSON ingestion for sports match stats."""

from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path

from sports_stats_analyzer.models import (
    MatchStatCreate,
    MatchStatRecord,
    PlayerTrendSummary,
)
from sports_stats_analyzer.services.analytics import build_player_summary, compute_efficiency


class StatsStore:
    """SQLite persistence layer for player match statistics."""

    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS match_stats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    player_name TEXT NOT NULL,
                    team TEXT NOT NULL,
                    sport TEXT NOT NULL,
                    match_date TEXT NOT NULL,
                    opponent TEXT NOT NULL,
                    points_or_runs REAL NOT NULL,
                    assists_or_wickets REAL NOT NULL,
                    minutes_or_balls REAL NOT NULL,
                    efficiency_rating REAL NOT NULL
                )
                """
            )

    def add_match_stat(self, payload: MatchStatCreate) -> MatchStatRecord:
        eff = compute_efficiency(
            payload.points_or_runs,
            payload.assists_or_wickets,
            payload.minutes_or_balls,
        )
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO match_stats (
                    player_name, team, sport, match_date, opponent,
                    points_or_runs, assists_or_wickets, minutes_or_balls, efficiency_rating
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.player_name.strip(),
                    payload.team.strip(),
                    payload.sport.strip().lower(),
                    payload.match_date.strip(),
                    payload.opponent.strip(),
                    payload.points_or_runs,
                    payload.assists_or_wickets,
                    payload.minutes_or_balls,
                    eff,
                ),
            )
            rec_id = int(cur.lastrowid)
        return MatchStatRecord(
            id=rec_id,
            player_name=payload.player_name.strip(),
            team=payload.team.strip(),
            sport=payload.sport.strip().lower(),
            match_date=payload.match_date.strip(),
            opponent=payload.opponent.strip(),
            points_or_runs=payload.points_or_runs,
            assists_or_wickets=payload.assists_or_wickets,
            minutes_or_balls=payload.minutes_or_balls,
            efficiency_rating=eff,
        )

    def ingest_file(self, path: Path | str) -> int:
        """Ingest match logs from a CSV or JSON file."""
        src = Path(path)
        if src.suffix.lower() == ".json":
            raw_items = json.loads(src.read_text(encoding="utf-8"))
        elif src.suffix.lower() == ".csv":
            with src.open("r", encoding="utf-8", newline="") as handle:
                raw_items = list(csv.DictReader(handle))
        else:
            raise ValueError(f"Unsupported format '{src.suffix}'; expected .csv or .json")

        count = 0
        for row in raw_items:
            self.add_match_stat(MatchStatCreate.model_validate(row))
            count += 1
        return count

    def list_players(self, sport: str | None = None) -> list[str]:
        with self._connect() as conn:
            if sport:
                rows = conn.execute(
                    "SELECT DISTINCT player_name FROM match_stats WHERE sport = ? ORDER BY 1",
                    (sport.lower(),),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT DISTINCT player_name FROM match_stats ORDER BY 1"
                ).fetchall()
        return [str(r["player_name"]) for r in rows]

    def get_player_records(self, player_name: str) -> list[MatchStatRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM match_stats
                WHERE lower(player_name) = lower(?)
                ORDER BY match_date ASC, id ASC
                """,
                (player_name.strip(),),
            ).fetchall()
        if not rows:
            raise KeyError(f"No match records found for player '{player_name}'")
        return [
            MatchStatRecord(
                id=int(r["id"]),
                player_name=str(r["player_name"]),
                team=str(r["team"]),
                sport=str(r["sport"]),
                match_date=str(r["match_date"]),
                opponent=str(r["opponent"]),
                points_or_runs=float(r["points_or_runs"]),
                assists_or_wickets=float(r["assists_or_wickets"]),
                minutes_or_balls=float(r["minutes_or_balls"]),
                efficiency_rating=float(r["efficiency_rating"]),
            )
            for r in rows
        ]

    def get_player_summary(self, player_name: str, window: int = 5) -> PlayerTrendSummary:
        records = self.get_player_records(player_name)
        return build_player_summary(records, window=window)

    def leaderboard(self, sport: str | None = None, window: int = 5) -> list[PlayerTrendSummary]:
        players = self.list_players(sport=sport)
        summaries = [self.get_player_summary(p, window=window) for p in players]
        summaries.sort(key=lambda s: (-s.avg_score, -s.avg_efficiency))
        return summaries
