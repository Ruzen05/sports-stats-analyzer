"""Typer CLI for sports-stats-analyzer."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
import uvicorn
from rich.console import Console
from rich.table import Table

from sports_stats_analyzer.config import load_settings
from sports_stats_analyzer.services.analytics import compare_players, render_trend_svg
from sports_stats_analyzer.services.storage import StatsStore
from sports_stats_analyzer.web import create_app

app = typer.Typer(help="Analyze player match logs, rolling trends, and head-to-head stats.")
console = Console()


def _store(db: str | None) -> StatsStore:
    settings = load_settings(db_path=db)
    return StatsStore(settings.db_path)


@app.command("ingest")
def ingest(
    file_path: Annotated[Path, typer.Argument(help="Path to CSV or JSON match log file.")],
    db: Annotated[str | None, typer.Option(help="SQLite database path.")] = None,
) -> None:
    """Ingest match logs from CSV or JSON into SQLite."""
    store = _store(db)
    count = store.ingest_file(file_path)
    console.print(f"[green]Ingested {count} match records[/green] from {file_path.name}.")


@app.command("top")
def top(
    sport: Annotated[str | None, typer.Option(help="Filter by sport.")] = None,
    window: Annotated[int, typer.Option(help="Rolling average window size.")] = 5,
    db: Annotated[str | None, typer.Option(help="SQLite database path.")] = None,
) -> None:
    """Print player leaderboard sorted by average score."""
    store = _store(db)
    rows = store.leaderboard(sport=sport, window=window)
    table = Table(title="Player Trend Leaderboard")
    table.add_column("Player")
    table.add_column("Team")
    table.add_column("Matches", justify="right")
    table.add_column("Avg Score", justify="right")
    table.add_column("Rolling", justify="right")
    table.add_column("Consistency", justify="right")
    for s in rows:
        table.add_row(
            s.player_name,
            s.team,
            str(s.matches_played),
            f"{s.avg_score:.2f}",
            f"{s.rolling_avg_score:.2f}",
            f"{s.consistency_index:.1f}%",
        )
    console.print(table)


@app.command("compare")
def compare(
    player_a: Annotated[str, typer.Option(help="First player name.")],
    player_b: Annotated[str, typer.Option(help="Second player name.")],
    window: Annotated[int, typer.Option(help="Rolling window size.")] = 5,
    db: Annotated[str | None, typer.Option(help="SQLite database path.")] = None,
) -> None:
    """Compare two players head-to-head."""
    store = _store(db)
    comp = compare_players(
        store.get_player_summary(player_a, window=window),
        store.get_player_summary(player_b, window=window),
    )
    console.print(
        f"[bold]{comp.player_a.player_name}[/bold] ({comp.player_a.avg_score:.2f}) vs "
        f"[bold]{comp.player_b.player_name}[/bold] ({comp.player_b.avg_score:.2f}) | "
        f"Score leader: {comp.leader_avg_score} (+{comp.avg_score_diff:.2f}), "
        f"Efficiency leader: {comp.leader_efficiency}"
    )


@app.command("chart")
def chart(
    player: Annotated[str, typer.Option(help="Player name.")],
    out: Annotated[Path, typer.Option(help="Output SVG file path.")] = Path("trend.svg"),
    window: Annotated[int, typer.Option(help="Rolling window size.")] = 5,
    db: Annotated[str | None, typer.Option(help="SQLite database path.")] = None,
) -> None:
    """Export a player's score and rolling-form trend chart to SVG."""
    store = _store(db)
    summary = store.get_player_summary(player, window=window)
    out.write_text(render_trend_svg(summary), encoding="utf-8")
    console.print(f"[green]Exported SVG trend chart[/green] to {out}")


@app.command("serve")
def serve(
    host: Annotated[str, typer.Option(help="Bind host.")] = "127.0.0.1",
    port: Annotated[int, typer.Option(help="Bind port.")] = 8000,
    db: Annotated[str | None, typer.Option(help="SQLite database path.")] = None,
) -> None:
    """Launch the FastAPI dashboard and REST API."""
    uvicorn.run(create_app(db_path=db), host=host, port=port)
