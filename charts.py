"""
DevIntel — Visualization Engine
Production-grade charts via Matplotlib with dark-theme GUI integration.
All functions return Matplotlib Figure objects — decoupled from display layer.
"""

import matplotlib
matplotlib.use("Agg")  # non-interactive backend for embedding in Qt
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.gridspec import GridSpec
import matplotlib.ticker as mticker
from collections import defaultdict
from datetime import datetime
from typing import Optional
import io

# ─── Theme Constants ──────────────────────────────────────────────────────────
BG_DARK   = "#0D1117"
BG_PANEL  = "#161B22"
BG_CARD   = "#21262D"
ACCENT    = "#00E5FF"
ACCENT2   = "#FF6B6B"
ACCENT3   = "#69FF47"
GOLD      = "#FFD700"
TEXT_PRI  = "#E6EDF3"
TEXT_SEC  = "#8B949E"
GRID_COL  = "#21262D"

LANG_PALETTE = [
    "#00E5FF", "#FF6B6B", "#69FF47", "#FFD700", "#FF8C00",
    "#C77DFF", "#FF69B4", "#00FA9A", "#FF4500", "#1E90FF",
    "#ADFF2F", "#FF1493", "#00CED1", "#FFA07A", "#7CFC00",
]

def _apply_dark_theme(fig, ax_list=None):
    """Apply unified dark theme to figure and axes."""
    fig.patch.set_facecolor(BG_DARK)
    if ax_list:
        for ax in ax_list:
            ax.set_facecolor(BG_PANEL)
            ax.tick_params(colors=TEXT_SEC, labelsize=9)
            ax.xaxis.label.set_color(TEXT_SEC)
            ax.yaxis.label.set_color(TEXT_SEC)
            ax.title.set_color(TEXT_PRI)
            for spine in ax.spines.values():
                spine.set_edgecolor(BG_CARD)
            ax.grid(color=GRID_COL, linewidth=0.5, alpha=0.6)


def figure_to_bytes(fig) -> bytes:
    """Convert matplotlib figure to PNG bytes for Qt embedding."""
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=120, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    plt.close(fig)
    return buf.getvalue()


# ─── Activity Distribution Chart ─────────────────────────────────────────────

def chart_event_distribution(event_breakdown: dict, username: str = "") -> bytes:
    """
    Horizontal bar chart of event type counts.
    Returns PNG bytes.
    """
    if not event_breakdown:
        return b""

    items = list(event_breakdown.items())[:10]
    labels = [k.replace("Event", "") for k, _ in items]
    values = [v for _, v in items]
    colors = [LANG_PALETTE[i % len(LANG_PALETTE)] for i in range(len(labels))]

    fig, ax = plt.subplots(figsize=(8, max(4, len(labels) * 0.55)))
    _apply_dark_theme(fig, [ax])

    bars = ax.barh(labels, values, color=colors, height=0.6,
                   edgecolor="none", zorder=3)
    for bar, val in zip(bars, values):
        ax.text(bar.get_width() + max(values) * 0.01, bar.get_y() + bar.get_height() / 2,
                str(val), va="center", color=TEXT_PRI, fontsize=9, fontweight="bold")

    ax.set_xlabel("Count", color=TEXT_SEC)
    ax.set_title(f"Activity Distribution — {username}", color=TEXT_PRI,
                 fontsize=13, fontweight="bold", pad=12)
    ax.invert_yaxis()
    ax.set_xlim(0, max(values) * 1.18)
    ax.grid(axis="x", color=GRID_COL, linewidth=0.5)
    ax.grid(axis="y", visible=False)

    fig.tight_layout(pad=1.5)
    return figure_to_bytes(fig)


# ─── Language Distribution Pie/Donut ─────────────────────────────────────────

def chart_language_distribution(languages: dict, username: str = "") -> bytes:
    """
    Donut chart of programming language usage.
    Returns PNG bytes.
    """
    if not languages:
        return b""

    items = list(languages.items())[:10]
    labels = [k for k, _ in items]
    values = [v for _, v in items]
    colors = [LANG_PALETTE[i % len(LANG_PALETTE)] for i in range(len(labels))]

    fig, ax = plt.subplots(figsize=(7, 5.5))
    _apply_dark_theme(fig, [ax])

    wedges, texts, autotexts = ax.pie(
        values, labels=None, colors=colors,
        autopct="%1.1f%%", startangle=140,
        wedgeprops={"width": 0.55, "edgecolor": BG_DARK, "linewidth": 2},
        pctdistance=0.75,
    )
    for at in autotexts:
        at.set_color(BG_DARK)
        at.set_fontsize(8)
        at.set_fontweight("bold")

    ax.set_title(f"Languages — {username}", color=TEXT_PRI,
                 fontsize=13, fontweight="bold", pad=12)

    handles = [mpatches.Patch(color=c, label=f"{l} ({v})") for l, v, c in zip(labels, values, colors)]
    legend = ax.legend(
        handles=handles,
        loc="lower center", bbox_to_anchor=(0.5, -0.15),
        ncol=min(3, len(labels)), frameon=False,
        labelcolor=TEXT_SEC, fontsize=8,
    )

    fig.tight_layout(pad=1.5)
    return figure_to_bytes(fig)


# ─── Activity Timeline ────────────────────────────────────────────────────────

def chart_activity_timeline(daily_activity: dict, username: str = "") -> bytes:
    """
    Area line chart of daily activity over time.
    Returns PNG bytes.
    """
    if not daily_activity:
        return b""

    dates = list(daily_activity.keys())[-60:]  # last 60 days
    values = [daily_activity[d] for d in dates]

    fig, ax = plt.subplots(figsize=(10, 3.5))
    _apply_dark_theme(fig, [ax])

    x = range(len(dates))
    ax.fill_between(x, values, alpha=0.25, color=ACCENT, zorder=2)
    ax.plot(x, values, color=ACCENT, linewidth=2, zorder=3)
    ax.scatter(x, values, color=ACCENT, s=20, zorder=4, alpha=0.8)

    # x-axis tick labels — show ~8 evenly spaced
    step = max(1, len(dates) // 8)
    ax.set_xticks(list(range(0, len(dates), step)))
    ax.set_xticklabels([dates[i][5:] for i in range(0, len(dates), step)],
                       rotation=30, ha="right", fontsize=8)

    ax.set_title(f"Activity Timeline — {username}", color=TEXT_PRI,
                 fontsize=13, fontweight="bold", pad=10)
    ax.set_ylabel("Events", color=TEXT_SEC)
    ax.grid(axis="y", color=GRID_COL, linewidth=0.5)

    fig.tight_layout(pad=1.5)
    return figure_to_bytes(fig)


# ─── Contribution Heatmap ─────────────────────────────────────────────────────

def chart_contribution_heatmap(daily_activity: dict, username: str = "") -> bytes:
    """
    GitHub-style contribution heatmap (weeks × days of week).
    Returns PNG bytes.
    """
    if not daily_activity:
        return b""

    # Build 52-week × 7-day grid
    from datetime import date, timedelta
    today = date.today()
    start = today - timedelta(weeks=52)

    grid = defaultdict(int)
    for k, v in daily_activity.items():
        try:
            d = datetime.strptime(k, "%Y-%m-%d").date()
            if start <= d <= today:
                delta = (d - start).days
                week, dow = divmod(delta, 7)
                grid[(week, dow)] = v
        except Exception:
            continue

    weeks = 52
    data = [[grid.get((w, d), 0) for d in range(7)] for w in range(weeks)]
    import numpy as np
    arr = [[data[w][d] for w in range(weeks)] for d in range(7)]

    fig, ax = plt.subplots(figsize=(14, 2.8))
    _apply_dark_theme(fig, [ax])

    max_val = max(v for row in data for v in row) or 1
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list(
        "gh", [BG_CARD, "#1A6B3C", "#26A641", "#3DD068", ACCENT3]
    )

    for d in range(7):
        for w in range(weeks):
            val = data[w][d]
            intensity = val / max_val
            color = cmap(intensity)
            rect = mpatches.FancyBboxPatch(
                (w * 14, (6 - d) * 14), 12, 12,
                boxstyle="round,pad=1",
                facecolor=color, edgecolor="none"
            )
            ax.add_patch(rect)

    ax.set_xlim(0, weeks * 14)
    ax.set_ylim(-2, 7 * 14 + 2)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(f"Contribution Heatmap — {username} (past year)",
                 color=TEXT_PRI, fontsize=12, fontweight="bold", pad=10)

    fig.tight_layout(pad=1.5)
    return figure_to_bytes(fig)


# ─── Radar / Spider Chart ─────────────────────────────────────────────────────

def chart_developer_radar(analytics: dict, username: str = "") -> bytes:
    """
    Radar chart showing developer skill dimensions.
    Dimensions: Productivity, Collaboration, Diversity, Impact, Consistency.
    """
    import numpy as np

    categories = ["Productivity", "Collaboration", "Diversity", "Impact", "Consistency"]

    prod = min(analytics.get("productivity_score", 0) / 500, 1.0)
    collab = min(analytics.get("collaboration_score", 0) / 200, 1.0)
    diversity = min(len(analytics.get("languages", {})) / 10, 1.0)
    impact = min(analytics.get("repo_stats", {}).get("total_stars", 0) / 1000, 1.0)
    streak = analytics.get("streak", 0)
    consistency = min(streak / 30, 1.0)

    values = [prod, collab, diversity, impact, consistency]
    values += values[:1]

    angles = np.linspace(0, 2 * np.pi, len(categories), endpoint=False).tolist()
    angles += angles[:1]

    fig, ax = plt.subplots(figsize=(5, 5), subplot_kw={"polar": True})
    fig.patch.set_facecolor(BG_DARK)
    ax.set_facecolor(BG_PANEL)
    ax.plot(angles, values, color=ACCENT, linewidth=2, zorder=3)
    ax.fill(angles, values, color=ACCENT, alpha=0.2, zorder=2)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(categories, color=TEXT_SEC, fontsize=9)
    ax.set_yticklabels([])
    ax.set_ylim(0, 1)
    ax.grid(color=GRID_COL, linewidth=0.8)
    ax.spines["polar"].set_color(BG_CARD)
    ax.set_title(f"Skill Radar — {username}", color=TEXT_PRI,
                 fontsize=12, fontweight="bold", pad=15)

    fig.tight_layout(pad=1.5)
    return figure_to_bytes(fig)


# ─── Comparison Bar Chart ─────────────────────────────────────────────────────

def chart_comparison(comparison: dict, name_a: str, name_b: str) -> bytes:
    """
    Side-by-side grouped bar chart for developer comparison.
    """
    if not comparison:
        return b""

    metrics = list(comparison.keys())
    vals_a = [comparison[m]["a"] for m in metrics]
    vals_b = [comparison[m]["b"] for m in metrics]

    x = range(len(metrics))
    width = 0.35

    fig, ax = plt.subplots(figsize=(9, 4.5))
    _apply_dark_theme(fig, [ax])

    bars_a = ax.bar([i - width / 2 for i in x], vals_a, width, label=name_a,
                    color=ACCENT, edgecolor="none", alpha=0.9)
    bars_b = ax.bar([i + width / 2 for i in x], vals_b, width, label=name_b,
                    color=ACCENT2, edgecolor="none", alpha=0.9)

    ax.set_xticks(list(x))
    ax.set_xticklabels([m.replace("_", " ").title() for m in metrics],
                       rotation=15, ha="right", fontsize=9)
    ax.set_title("Developer Comparison", color=TEXT_PRI,
                 fontsize=13, fontweight="bold", pad=10)
    ax.legend(facecolor=BG_CARD, edgecolor=BG_PANEL, labelcolor=TEXT_PRI, fontsize=9)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(
        lambda v, _: f"{int(v):,}" if v >= 1000 else str(int(v))
    ))

    fig.tight_layout(pad=1.5)
    return figure_to_bytes(fig)


# ─── Hourly Activity Chart ────────────────────────────────────────────────────

def chart_hourly_activity(hourly: dict, username: str = "") -> bytes:
    """
    Bar chart of activity by hour-of-day (work pattern analysis).
    """
    if not hourly:
        return b""

    hours = list(range(24))
    vals = [hourly.get(h, 0) for h in hours]
    colors = [ACCENT if v == max(vals) else BG_CARD if v == 0 else "#3B8BEB" for v in vals]

    fig, ax = plt.subplots(figsize=(10, 3.2))
    _apply_dark_theme(fig, [ax])

    ax.bar(hours, vals, color=colors, edgecolor="none", width=0.8, zorder=3)
    ax.set_xticks(hours)
    ax.set_xticklabels([f"{h:02d}" for h in hours], fontsize=8, color=TEXT_SEC)
    ax.set_title(f"Hourly Work Pattern — {username}", color=TEXT_PRI,
                 fontsize=12, fontweight="bold", pad=10)
    ax.set_xlabel("Hour (UTC)", color=TEXT_SEC)
    ax.set_ylabel("Events", color=TEXT_SEC)

    fig.tight_layout(pad=1.5)
    return figure_to_bytes(fig)