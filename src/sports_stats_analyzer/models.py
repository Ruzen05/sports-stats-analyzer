"""Domain schemas for sports match ingestion and player analytics."""

from __future__ import annotations

from pydantic import BaseModel, Field


class MatchStatCreate(BaseModel):
    """Single match performance log entry."""

    player_name: str = Field(min_length=1, max_length=80)
    team: str = Field(min_length=1, max_length=60)
    sport: str = Field(default="cricket", min_length=2, max_length=40)
    match_date: str = Field(min_length=8, max_length=32)
    opponent: str = Field(min_length=1, max_length=60)
    points_or_runs: float = Field(ge=0)
    assists_or_wickets: float = Field(default=0.0, ge=0)
    minutes_or_balls: float = Field(gt=0)


class MatchStatRecord(MatchStatCreate):
    """Stored match performance record with efficiency score."""

    id: int
    efficiency_rating: float


class PlayerTrendSummary(BaseModel):
    """Aggregated career, rolling-form, and consistency metrics for a player."""

    player_name: str
    team: str
    sport: str
    matches_played: int
    avg_score: float
    rolling_avg_score: float
    peak_score: float
    consistency_index: float
    avg_efficiency: float
    recent_dates: list[str]
    recent_scores: list[float]
    rolling_series: list[float]


class PlayerComparison(BaseModel):
    """Side-by-side comparison between two players."""

    player_a: PlayerTrendSummary
    player_b: PlayerTrendSummary
    leader_avg_score: str
    leader_efficiency: str
    avg_score_diff: float
