"""FastAPI dashboard and REST endpoints for sports-stats-analyzer."""

from __future__ import annotations

import html
from pathlib import Path

from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import HTMLResponse

from sports_stats_analyzer.config import load_settings
from sports_stats_analyzer.models import (
    MatchStatCreate,
    MatchStatRecord,
    PlayerComparison,
    PlayerTrendSummary,
)
from sports_stats_analyzer.services.analytics import compare_players, render_trend_svg
from sports_stats_analyzer.services.storage import StatsStore


def create_app(db_path: Path | str | None = None) -> FastAPI:
    """Create the FastAPI web app backed by `StatsStore`."""
    settings = load_settings(db_path=db_path)
    store = StatsStore(settings.db_path)
    app = FastAPI(title="Sports Stats Analyzer", version="0.1.0")
    app.state.store = store

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/api/matches", response_model=MatchStatRecord, status_code=201)
    def api_add_match(payload: MatchStatCreate) -> MatchStatRecord:
        return store.add_match_stat(payload)

    @app.get("/api/players", response_model=list[PlayerTrendSummary])
    def api_leaderboard(sport: str | None = None, window: int = 5) -> list[PlayerTrendSummary]:
        return store.leaderboard(sport=sport, window=window)

    @app.get("/api/players/{player_name}/stats", response_model=PlayerTrendSummary)
    def api_player_stats(player_name: str, window: int = 5) -> PlayerTrendSummary:
        try:
            return store.get_player_summary(player_name, window=window)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/players/{player_name}/chart.svg")
    def api_player_chart(player_name: str, window: int = 5) -> Response:
        try:
            summary = store.get_player_summary(player_name, window=window)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return Response(content=render_trend_svg(summary), media_type="image/svg+xml")

    @app.get("/api/compare", response_model=PlayerComparison)
    def api_compare(player_a: str, player_b: str, window: int = 5) -> PlayerComparison:
        try:
            sum_a = store.get_player_summary(player_a, window=window)
            sum_b = store.get_player_summary(player_b, window=window)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return compare_players(sum_a, sum_b)

    @app.get("/", response_class=HTMLResponse)
    def dashboard() -> str:
        summaries = store.leaderboard(window=settings.default_window)
        rows = "".join(
            f"<tr><td>{html.escape(s.player_name)}</td><td>{html.escape(s.team)}</td>"
            f"<td>{html.escape(s.sport)}</td><td>{s.matches_played}</td>"
            f"<td>{s.avg_score:.2f}</td><td>{s.rolling_avg_score:.2f}</td>"
            f"<td>{s.avg_efficiency:.2f}</td></tr>"
            for s in summaries
        )
        charts = "".join(render_trend_svg(s) for s in summaries[:3])
        return (
            "<!doctype html><html><head><meta charset='utf-8'>"
            "<title>Sports Stats Analyzer</title></head><body>"
            "<h1>Sports Stats Leaderboard & Trends</h1>"
            "<table border='1' cellpadding='6'><tr><th>Player</th><th>Team</th><th>Sport</th>"
            "<th>Matches</th><th>Avg</th><th>Rolling</th><th>Efficiency</th></tr>"
            f"{rows}</table><div>{charts}</div></body></html>"
        )

    return app
