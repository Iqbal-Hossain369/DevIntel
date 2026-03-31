"""
DevIntel — Analytics Engine
World-class developer intelligence: scoring, classification, comparison.
Pure functions — no side effects, fully testable, future-ML-ready.
"""

from collections import defaultdict, Counter
from datetime import datetime, timezone
from typing import Optional


# ─── Event Type Weights for Productivity Scoring ────────────────────────────
EVENT_WEIGHTS = {
    "PushEvent": 3,
    "PullRequestEvent": 5,
    "IssuesEvent": 4,
    "IssueCommentEvent": 2,
    "CreateEvent": 2,
    "ForkEvent": 1,
    "WatchEvent": 1,
    "ReleaseEvent": 4,
    "CommitCommentEvent": 2,
    "PullRequestReviewEvent": 3,
    "PullRequestReviewCommentEvent": 2,
    "DeleteEvent": 1,
    "MemberEvent": 1,
    "PublicEvent": 1,
    "GollumEvent": 1,
}

DEVELOPER_TIERS = [
    (200, "🏆 Elite", "#FFD700"),
    (100, "⚡ Highly Active", "#00E5FF"),
    (50,  "✅ Active", "#69FF47"),
    (0,   "💤 Casual", "#AAAAAA"),
]


# ─── Event Analytics ─────────────────────────────────────────────────────────

def analyze_event_types(events: list) -> dict:
    """
    Count occurrences of each event type.
    Returns {event_type: count} sorted by count descending.
    Extensible: add time-window filtering.
    """
    counts = Counter(e.get("type", "Unknown") for e in events)
    return dict(sorted(counts.items(), key=lambda x: x[1], reverse=True))


def analyze_daily_activity(events: list) -> dict:
    """
    Map activity count per calendar date (YYYY-MM-DD).
    Returns {date_str: count} sorted chronologically.
    Extensible: aggregate by week/month.
    """
    daily = defaultdict(int)
    for e in events:
        created = e.get("created_at", "")
        if created:
            date_str = created[:10]  # YYYY-MM-DD
            daily[date_str] += 1
    return dict(sorted(daily.items()))


def analyze_hourly_activity(events: list) -> dict:
    """
    Map activity count per hour of day (0–23).
    Useful for developer work pattern analysis.
    """
    hourly = defaultdict(int)
    for e in events:
        created = e.get("created_at", "")
        if len(created) >= 13:
            try:
                hour = int(created[11:13])
                hourly[hour] += 1
            except ValueError:
                pass
    return {h: hourly.get(h, 0) for h in range(24)}


def extract_push_details(events: list) -> dict:
    """
    Extract commit counts and repo targets from PushEvents.
    Returns {repo_name: commit_count}.
    """
    push_data = defaultdict(int)
    for e in events:
        if e.get("type") == "PushEvent":
            repo = e.get("repo", {}).get("name", "unknown")
            payload = e.get("payload", {})
            commits = len(payload.get("commits", []))
            push_data[repo] += max(commits, 1)
    return dict(sorted(push_data.items(), key=lambda x: x[1], reverse=True))


def format_event_for_display(event: dict) -> str:
    """
    Convert raw event dict to human-readable terminal/GUI string.
    Extensible: add more event types as GitHub adds them.
    """
    etype = event.get("type", "Unknown")
    repo = event.get("repo", {}).get("name", "unknown/repo")
    payload = event.get("payload", {})
    date = event.get("created_at", "")[:10]

    formatters = {
        "PushEvent": lambda: f"Pushed {len(payload.get('commits', []))} commit(s) to {repo}",
        "PullRequestEvent": lambda: f"PR {payload.get('action','?')}: {repo} — {payload.get('pull_request', {}).get('title', '')}",
        "IssuesEvent": lambda: f"Issue {payload.get('action','?')}: {repo} — {payload.get('issue', {}).get('title', '')}",
        "WatchEvent": lambda: f"Starred {repo}",
        "ForkEvent": lambda: f"Forked {repo}",
        "CreateEvent": lambda: f"Created {payload.get('ref_type','?')} '{payload.get('ref','')}' in {repo}",
        "DeleteEvent": lambda: f"Deleted {payload.get('ref_type','?')} '{payload.get('ref','')}' in {repo}",
        "ReleaseEvent": lambda: f"Released {payload.get('release', {}).get('tag_name', '?')} in {repo}",
        "IssueCommentEvent": lambda: f"Commented on issue in {repo}",
        "PullRequestReviewEvent": lambda: f"Reviewed PR in {repo}",
        "CommitCommentEvent": lambda: f"Commented on commit in {repo}",
        "MemberEvent": lambda: f"Member {payload.get('action','?')} in {repo}",
        "PublicEvent": lambda: f"Made {repo} public",
        "GollumEvent": lambda: f"Wiki edit in {repo}",
    }

    description = formatters.get(etype, lambda: f"{etype} in {repo}")()
    return f"[{date}] {description}"


# ─── Repository Intelligence ─────────────────────────────────────────────────

def analyze_repositories(repos: list) -> dict:
    """
    Comprehensive repository analysis.
    Returns aggregated stats dict.
    Extensible: add commit frequency, contributor count.
    """
    if not repos:
        return {}

    owned = [r for r in repos if not r.get("fork")]
    all_stars = [r["stargazers_count"] for r in owned]
    all_forks = [r["forks_count"] for r in owned]

    top_by_stars = sorted(owned, key=lambda r: r["stargazers_count"], reverse=True)
    top_by_forks = sorted(owned, key=lambda r: r["forks_count"], reverse=True)

    return {
        "total_repos": len(repos),
        "owned_repos": len(owned),
        "forked_repos": len(repos) - len(owned),
        "total_stars": sum(all_stars),
        "total_forks": sum(all_forks),
        "avg_stars": round(sum(all_stars) / len(owned), 2) if owned else 0,
        "avg_forks": round(sum(all_forks) / len(owned), 2) if owned else 0,
        "max_stars": max(all_stars) if all_stars else 0,
        "top_repos_by_stars": top_by_stars[:5],
        "top_repos_by_forks": top_by_forks[:5],
    }


def score_repository_quality(repo: dict) -> float:
    """
    Score a single repo 0–100 based on stars, forks, watchers, issues.
    Extensible: add recency bonus, topic diversity.
    """
    stars = repo.get("stargazers_count", 0)
    forks = repo.get("forks_count", 0)
    watchers = repo.get("watchers_count", 0)
    issues = repo.get("open_issues_count", 0)
    score = (stars * 3) + (forks * 2) + (watchers * 1) + (issues * 0.5)
    return min(round(score, 2), 10000)


# ─── Language Analytics ───────────────────────────────────────────────────────

def analyze_languages(repos: list) -> dict:
    """
    Count repos per language (owned, non-fork only).
    Returns {language: count} sorted by usage descending.
    Extensible: weight by repo stars or commits.
    """
    lang_counts = Counter()
    for r in repos:
        if not r.get("fork") and r.get("language") and r["language"] != "Unknown":
            lang_counts[r["language"]] += 1
    return dict(sorted(lang_counts.items(), key=lambda x: x[1], reverse=True))


def get_language_color(language: str) -> str:
    """
    Map language name to a canonical display color.
    Extensible: load from JSON config for full GitHub palette.
    """
    colors = {
        "Python": "#3776AB", "JavaScript": "#F7DF1E", "TypeScript": "#3178C6",
        "Java": "#ED8B00", "C++": "#00599C", "C": "#A8B9CC", "C#": "#239120",
        "Go": "#00ADD8", "Rust": "#DEA584", "Kotlin": "#7F52FF",
        "Swift": "#FA7343", "Ruby": "#CC342D", "PHP": "#777BB4",
        "HTML": "#E34F26", "CSS": "#1572B6", "Shell": "#89E051",
        "Dart": "#0175C2", "Scala": "#DC322F", "R": "#276DC3",
        "MATLAB": "#E16737", "Vue": "#4FC08D", "Jupyter Notebook": "#DA5B0B",
        "Makefile": "#427819", "Dockerfile": "#2496ED",
    }
    return colors.get(language, "#888888")


# ─── Productivity & Scoring ───────────────────────────────────────────────────

def calculate_productivity_score(events: list, repos: list) -> float:
    """
    Compute weighted productivity score from events + repos.
    Scale: 0 – 1000+.
    Extensible: normalize by time window, add streak bonuses.
    """
    event_score = sum(EVENT_WEIGHTS.get(e.get("type", ""), 1) for e in events)
    repo_bonus = sum(score_repository_quality(r) for r in repos[:10]) / 10
    return round(event_score + repo_bonus, 2)


def classify_developer(score: float) -> tuple:
    """
    Return (tier_label, color_hex) based on productivity score.
    """
    for threshold, label, color in DEVELOPER_TIERS:
        if score >= threshold:
            return label, color
    return "💤 Casual", "#AAAAAA"


def calculate_collaboration_score(events: list) -> float:
    """
    Collaboration score based on PR and issue interactions.
    Scale: 0–100+.
    Extensible: weight by PR size, issue resolution rate.
    """
    collab_types = {
        "PullRequestEvent": 5,
        "IssuesEvent": 4,
        "IssueCommentEvent": 3,
        "PullRequestReviewEvent": 5,
        "PullRequestReviewCommentEvent": 3,
        "CommitCommentEvent": 2,
        "MemberEvent": 2,
    }
    return sum(collab_types.get(e.get("type", ""), 0) for e in events)


def calculate_streak(daily_activity: dict) -> int:
    """
    Calculate current contribution streak in days.
    """
    if not daily_activity:
        return 0
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    dates = sorted(daily_activity.keys(), reverse=True)
    streak = 0
    from datetime import timedelta
    check = today
    for date in dates:
        if date == check:
            streak += 1
            dt = datetime.strptime(check, "%Y-%m-%d") - timedelta(days=1)
            check = dt.strftime("%Y-%m-%d")
        elif date < check:
            break
    return streak


# ─── Developer Comparison & Leaderboard ──────────────────────────────────────

def compare_developers(profile_a: dict, analytics_a: dict,
                       profile_b: dict, analytics_b: dict) -> dict:
    """
    Head-to-head developer comparison.
    Returns structured comparison dict for GUI rendering.
    Extensible: add ML-based similarity scoring.
    """
    def safe(val):
        return val if val is not None else 0

    return {
        "productivity": {
            "a": safe(analytics_a.get("productivity_score")),
            "b": safe(analytics_b.get("productivity_score")),
        },
        "collaboration": {
            "a": safe(analytics_a.get("collaboration_score")),
            "b": safe(analytics_b.get("collaboration_score")),
        },
        "followers": {
            "a": safe(profile_a.get("followers")),
            "b": safe(profile_b.get("followers")),
        },
        "stars": {
            "a": safe(analytics_a.get("repo_stats", {}).get("total_stars")),
            "b": safe(analytics_b.get("repo_stats", {}).get("total_stars")),
        },
        "repos": {
            "a": safe(profile_a.get("public_repos")),
            "b": safe(profile_b.get("public_repos")),
        },
        "events": {
            "a": safe(analytics_a.get("total_events")),
            "b": safe(analytics_b.get("total_events")),
        },
    }


def build_leaderboard(developer_data: list) -> list:
    """
    Sort list of {username, score} dicts into ranked leaderboard.
    developer_data: [{"username": str, "score": float, ...}, ...]
    Extensible: add weighted composite scoring.
    """
    return sorted(developer_data, key=lambda x: x.get("score", 0), reverse=True)


# ─── AI Insight Generation ────────────────────────────────────────────────────

def generate_insights(profile: dict, analytics: dict) -> list[str]:
    """
    Generate human-readable AI-style insight strings.
    Returns list of insight strings for report/GUI display.
    Extensible: replace with real LLM calls (OpenAI, Claude API).
    """
    insights = []
    score = analytics.get("productivity_score", 0)
    tier, _ = classify_developer(score)
    events = analytics.get("event_breakdown", {})
    languages = analytics.get("languages", {})
    repo_stats = analytics.get("repo_stats", {})
    collab = analytics.get("collaboration_score", 0)
    streak = analytics.get("streak", 0)
    followers = profile.get("followers", 0)
    repos = profile.get("public_repos", 0)

    insights.append(f"Developer classified as {tier} with a productivity score of {score:.0f}.")

    top_lang = next(iter(languages), None)
    if top_lang:
        insights.append(f"Primary language is {top_lang} — showing strong specialization.")

    if events.get("PushEvent", 0) > 50:
        insights.append("High commit frequency indicates consistent, daily coding habits.")
    elif events.get("PushEvent", 0) > 20:
        insights.append("Regular push activity reflects steady project contributions.")

    if collab > 100:
        insights.append("Exceptional collaboration score — highly community-driven developer.")
    elif collab > 40:
        insights.append("Good collaboration through PRs and issues engagement.")

    if streak >= 30:
        insights.append(f"Impressive {streak}-day contribution streak — elite discipline.")
    elif streak >= 7:
        insights.append(f"{streak}-day active streak — consistent contributor.")

    total_stars = repo_stats.get("total_stars", 0)
    if total_stars > 1000:
        insights.append(f"Portfolio has {total_stars:,} stars — significant open source impact.")
    elif total_stars > 100:
        insights.append(f"{total_stars} stars across repos — building community recognition.")

    if followers > 1000:
        insights.append(f"{followers:,} followers positions this developer as a community leader.")
    elif followers > 100:
        insights.append(f"{followers} followers — established community presence.")

    if repos > 50:
        insights.append("Prolific creator with 50+ repositories — breadth-focused developer.")

    if len(languages) >= 5:
        insights.append(f"Polyglot developer working in {len(languages)} languages — versatile technologist.")

    return insights


# ─── Full Analytics Pipeline ──────────────────────────────────────────────────

def run_full_analytics(profile: dict, events: list, repos: list) -> dict:
    """
    Master analytics function — runs all analysis and returns unified dict.
    Single entry point for GUI layer.
    """
    event_breakdown = analyze_event_types(events)
    daily_activity = analyze_daily_activity(events)
    hourly_activity = analyze_hourly_activity(events)
    push_breakdown = extract_push_details(events)
    repo_stats = analyze_repositories(repos)
    languages = analyze_languages(repos)
    productivity_score = calculate_productivity_score(events, repos)
    collaboration_score = calculate_collaboration_score(events)
    tier, tier_color = classify_developer(productivity_score)
    streak = calculate_streak(daily_activity)

    analytics = {
        "total_events": len(events),
        "event_breakdown": event_breakdown,
        "daily_activity": daily_activity,
        "hourly_activity": hourly_activity,
        "push_breakdown": push_breakdown,
        "repo_stats": repo_stats,
        "languages": languages,
        "productivity_score": productivity_score,
        "collaboration_score": collaboration_score,
        "tier": tier,
        "tier_color": tier_color,
        "streak": streak,
    }

    analytics["insights"] = generate_insights(profile, analytics)
    analytics["formatted_events"] = [format_event_for_display(e) for e in events[:50]]

    return analytics