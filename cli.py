"""
DevIntel — CLI Entry Point
Usage: python cli.py <username> [--token TOKEN] [--report] [--pdf]
"""

import sys
import argparse
import os

# allow running from parent dir
sys.path.insert(0, os.path.dirname(__file__))

from github_api import fetch_profile, fetch_events, fetch_repositories, GitHubAPIError
from analytics import run_full_analytics
from reports import generate_text_report, save_text_report, generate_pdf_report


def main():
    parser = argparse.ArgumentParser(
        prog="devintel",
        description="DevIntel — Developer Intelligence Platform CLI"
    )
    parser.add_argument("username", help="GitHub username to analyze")
    parser.add_argument("--token", default=None, help="GitHub API token (optional, increases rate limit)")
    parser.add_argument("--report", action="store_true", help="Save text report to file")
    parser.add_argument("--pdf", action="store_true", help="Export PDF report")
    parser.add_argument("--pages", type=int, default=3, help="Event pages to fetch (default: 3)")
    args = parser.parse_args()

    print(f"\n⬡ DevIntel — Analyzing @{args.username}\n{'─'*50}")

    try:
        print("  → Fetching profile…")
        profile = fetch_profile(args.username, args.token)

        print("  → Fetching activity events…")
        events = fetch_events(args.username, args.token, pages=args.pages)

        print("  → Fetching repositories…")
        repos = fetch_repositories(args.username, args.token)

        print("  → Running analytics engine…")
        analytics = run_full_analytics(profile, events, repos)

    except GitHubAPIError as e:
        print(f"\n  ✗ GitHub API Error: {e}")
        sys.exit(1)

    # Print report to terminal
    report = generate_text_report(profile, analytics)
    print(report)

    if args.report:
        path = save_text_report(report, args.username)
        print(f"  ✓ Report saved: {path}")

    if args.pdf:
        try:
            path = generate_pdf_report(profile, analytics, output_dir=".")
            print(f"  ✓ PDF exported: {path}")
        except Exception as e:
            print(f"  ✗ PDF export failed: {e}")


if __name__ == "__main__":
    main()