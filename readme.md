# ⬡ DevIntel — Developer Intelligence Platform

> World-class GitHub analytics tool built to Google/Apple/Microsoft standards.
> Full GUI dashboard, CLI, PDF export, comparison engine, leaderboard, and AI insights.

---

## 🚀 Quick Start

### Install Dependencies
```bash
pip install PyQt6 matplotlib fpdf2
```

### Launch GUI
```bash
cd devintel
python main.py
```

### CLI Usage
```bash
# Basic analysis
python cli.py torvalds

# With GitHub token (higher rate limits)
python cli.py torvalds --token ghp_yourtoken

# Save TXT + PDF report
python cli.py torvalds --report --pdf
```

---

## 📁 Project Structure

```
devintel/
├── main.py          # PyQt6 GUI — MainWindow + all Tabs
├── github_api.py    # GitHub REST API integration layer
├── analytics.py     # Analytics engine: scoring, classification, insights
├── charts.py        # Matplotlib visualization layer
├── reports.py       # TXT + PDF report generation
├── cli.py           # Terminal CLI entry point
└── README.md        # This file
```

---

## ✨ Features

### GUI Tabs
| Tab | Features |
|-----|----------|
| 👤 Profile | Avatar, bio, stats grid, skill radar, AI insights |
| 📊 Analytics | Event charts, timeline, hourly pattern, heatmap, activity feed |
| 📦 Repositories | Language donut chart, full repo table with sortable stats |
| ⚡ Compare | Head-to-head dev comparison with metrics table + chart |
| 🏆 Leaderboard | Multi-developer ranking by productivity score |
| 📑 Report | Generate + export TXT/PDF intelligence reports |

### Analytics Engine
- **Productivity Score** — weighted event scoring + repo impact bonus
- **Collaboration Score** — PR, issue, review interactions
- **Developer Tiers** — Elite / Highly Active / Active / Casual
- **Contribution Streak** — consecutive days of activity
- **Skill Radar** — 5-dimension spider chart

### Charts
- Event distribution (horizontal bar)
- Language distribution (donut chart)
- Activity timeline (area chart)
- Contribution heatmap (52-week GitHub style)
- Hourly work pattern (bar chart)
- Developer comparison (grouped bar)
- Skill radar (polar spider)

---

## 🔧 Extensibility Guide

All functions are pure and independently testable:

```python
# Add ML-based insights:
# analytics.py → generate_insights() → call OpenAI/Claude API

# Add more chart types:
# charts.py → add new function returning bytes

# Add more API endpoints:
# github_api.py → add new fetch_*() function

# Add new GUI tab:
# main.py → create new Tab class, add to QTabWidget

# Add more export formats:
# reports.py → add generate_*_report() function
```

---

## 🔑 GitHub Token

Without a token: 60 requests/hour (public, no auth)
With a token: 5,000 requests/hour

Create one at: https://github.com/settings/tokens
(No special scopes needed for public data)

---

## 🏗️ Architecture

```
User Input
    ↓
MainWindow._do_search()
    ↓
FetchWorker (QThread)
    ├── github_api.fetch_profile()
    ├── github_api.fetch_events()
    └── github_api.fetch_repositories()
    ↓
analytics.run_full_analytics()
    ↓
GUI tabs update (ProfileTab, AnalyticsTab, ReposTab)
charts.chart_*() → PNG bytes → QLabel
reports.generate_*_report() → file export
```

---

## 📊 Scoring Algorithm

```
Productivity Score = Σ(event_weight × count) + repo_bonus
  PushEvent:         3 pts/event
  PullRequestEvent:  5 pts/event
  IssuesEvent:       4 pts/event
  ReleaseEvent:      4 pts/event
  ...
  + repo_bonus: top-10 repos quality score / 10

Developer Tier:
  Score ≥ 200 → 🏆 Elite
  Score ≥ 100 → ⚡ Highly Active
  Score ≥  50 → ✅ Active
  Score <  50 → 💤 Casual
```

---

## 🛠️ Requirements

- Python 3.10+
- PyQt6
- matplotlib
- fpdf2

No other external dependencies. GitHub API is called via Python's built-in `urllib`.

---

Built with ❤️ — DevIntel Platform