"""Statistical trend calculations and pure-Python SVG chart rendering."""

from __future__ import annotations

import html
import statistics

from sports_stats_analyzer.models import (
    MatchStatRecord,
    PlayerComparison,
    PlayerTrendSummary,
)


def compute_efficiency(
    points_or_runs: float,
    assists_or_wickets: float,
    minutes_or_balls: float,
) -> float:
    """Normalized per-unit contribution rating scaled to 100 base units."""
    raw = (points_or_runs + assists_or_wickets * 12.0) / max(1.0, minutes_or_balls) * 100.0
    return round(raw, 2)


def compute_rolling_average(values: list[float], window: int = 5) -> list[float]:
    """Compute trailing rolling average series over `window` matches."""
    win = max(1, window)
    result: list[float] = []
    for idx in range(len(values)):
        start = max(0, idx - win + 1)
        chunk = values[start : idx + 1]
        result.append(round(sum(chunk) / len(chunk), 2))
    return result


def build_player_summary(records: list[MatchStatRecord], window: int = 5) -> PlayerTrendSummary:
    """Compute trend summary and rolling series from ordered match logs."""
    if not records:
        raise ValueError("Cannot build summary for empty match history")
    ordered = sorted(records, key=lambda r: (r.match_date, r.id))
    scores = [r.points_or_runs for r in ordered]
    rolling = compute_rolling_average(scores, window=window)
    avg_score = round(sum(scores) / len(scores), 2)
    stdev = statistics.pstdev(scores) if len(scores) > 1 else 0.0
    consistency = round(max(0.0, 100.0 - (stdev / max(1.0, avg_score)) * 50.0), 2)
    avg_eff = round(sum(r.efficiency_rating for r in ordered) / len(ordered), 2)
    latest = ordered[-1]
    return PlayerTrendSummary(
        player_name=latest.player_name,
        team=latest.team,
        sport=latest.sport,
        matches_played=len(ordered),
        avg_score=avg_score,
        rolling_avg_score=rolling[-1],
        peak_score=max(scores),
        consistency_index=consistency,
        avg_efficiency=avg_eff,
        recent_dates=[r.match_date for r in ordered],
        recent_scores=scores,
        rolling_series=rolling,
    )


def compare_players(a: PlayerTrendSummary, b: PlayerTrendSummary) -> PlayerComparison:
    """Produce a head-to-head comparison between two player summaries."""
    leader_avg = a.player_name if a.avg_score >= b.avg_score else b.player_name
    leader_eff = a.player_name if a.avg_efficiency >= b.avg_efficiency else b.player_name
    return PlayerComparison(
        player_a=a,
        player_b=b,
        leader_avg_score=leader_avg,
        leader_efficiency=leader_eff,
        avg_score_diff=round(abs(a.avg_score - b.avg_score), 2),
    )


def render_trend_svg(summary: PlayerTrendSummary, width: int = 640, height: int = 260) -> str:
    """Render a standalone SVG chart plotting raw match scores and rolling form."""
    pad_x, pad_y = 48, 36
    plot_w = width - pad_x * 2
    plot_h = height - pad_y * 2
    scores = summary.recent_scores
    rolling = summary.rolling_series
    max_val = max([*scores, *rolling, 1.0]) * 1.1
    n = len(scores)

    def _xy(index: int, val: float) -> tuple[float, float]:
        x = pad_x + (plot_w * index / max(1, n - 1)) if n > 1 else pad_x + plot_w / 2
        y = pad_y + plot_h - (val / max_val) * plot_h
        return round(x, 1), round(y, 1)

    raw_pts = " ".join(f"{x},{y}" for x, y in (_xy(i, v) for i, v in enumerate(scores)))
    roll_pts = " ".join(f"{x},{y}" for x, y in (_xy(i, v) for i, v in enumerate(rolling)))
    circles = "".join(
        f'<circle cx="{x}" cy="{y}" r="4" fill="#2563eb"/>'
        for x, y in (_xy(i, v) for i, v in enumerate(scores))
    )
    title = html.escape(f"{summary.player_name} ({summary.sport}) - Score & Rolling Form")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">'
        f'<rect width="100%" height="100%" fill="#0f172a" rx="8"/>'
        f'<text x="{pad_x}" y="22" fill="#f8fafc" font-size="14" '
        f'font-family="sans-serif">{title}</text>'
        f'<line x1="{pad_x}" y1="{pad_y + plot_h}" x2="{pad_x + plot_w}" '
        f'y2="{pad_y + plot_h}" stroke="#475569"/>'
        f'<polyline fill="none" stroke="#38bdf8" stroke-width="2" points="{raw_pts}"/>'
        f'<polyline fill="none" stroke="#f59e0b" stroke-width="2.5" '
        f'stroke-dasharray="5,3" points="{roll_pts}"/>'
        f"{circles}"
        f"</svg>"
    )
