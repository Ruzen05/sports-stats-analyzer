# Sports Stats Analyzer

[![CI](https://github.com/Ruzen05/sports-stats-analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/Ruzen05/sports-stats-analyzer/actions/workflows/ci.yml)

A sports player & team statistics analyzer supporting CSV/JSON match ingestion, rolling averages, consistency indexing, head-to-head comparisons, pure-Python SVG trend charts, and a FastAPI + Rich CLI workflow.

## Architecture

```mermaid
flowchart LR
    Data[CSV / JSON / REST Matches] --> Store[StatsStore SQLite]
    Store --> Analytics[Rolling Form & Efficiency Engine]
    Analytics --> Compare[Head-to-Head Comparator]
    Analytics --> SVG[SVG Trend Chart Renderer]
    Analytics --> UI[FastAPI Dashboard & Rich CLI]
```

## Quickstart

```bash
uv sync --dev
uv run sports-stats ingest matches.csv
uv run sports-stats top --window 3
uv run sports-stats chart --player "Virat" --out virat.svg
```

## Development

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest -v
```

## License

MIT
