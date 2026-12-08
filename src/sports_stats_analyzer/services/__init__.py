"""Services for sports_stats_analyzer."""

from sports_stats_analyzer.services.analytics import (
    build_player_summary,
    compare_players,
    compute_efficiency,
    compute_rolling_average,
    render_trend_svg,
)
from sports_stats_analyzer.services.storage import StatsStore

__all__ = [
    "StatsStore",
    "build_player_summary",
    "compare_players",
    "compute_efficiency",
    "compute_rolling_average",
    "render_trend_svg",
]
