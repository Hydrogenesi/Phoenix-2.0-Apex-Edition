"""
biggest_repo.py — Query GitHub API to find the biggest repository by size.

Usage:
    python biggest_repo.py [--token <GITHUB_TOKEN>]

Searches for public repositories larger than 500 MB and returns the top 10
ranked by actual disk size (in kilobytes as reported by the GitHub Search API).
Note: the GitHub Search API does not support sorting by size directly, so this
script fetches a broad result set and sorts locally.
"""

import argparse
import json
import sys
import urllib.request
import urllib.error


GITHUB_SEARCH_URL = (
    "https://api.github.com/search/repositories"
    "?q=size:>500000&per_page=30"
)


def fetch_biggest_repos(token: str | None = None) -> list[dict]:
    """Fetch repositories larger than 500 MB and sort them by disk size descending."""
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "biggest-repo-query/1.0",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(GITHUB_SEARCH_URL, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        print(f"HTTP error {exc.code}: {exc.reason}", file=sys.stderr)
        sys.exit(1)
    except urllib.error.URLError as exc:
        print(f"URL error: {exc.reason}", file=sys.stderr)
        sys.exit(1)

    items = data.get("items", [])
    # Sort by actual disk size (KB) descending
    items.sort(key=lambda r: r.get("size", 0), reverse=True)
    return items


def format_size(kb: int) -> str:
    """Convert kilobytes to a human-readable string."""
    if kb >= 1_048_576:
        return f"{kb / 1_048_576:.1f} GB"
    if kb >= 1_024:
        return f"{kb / 1_024:.1f} MB"
    return f"{kb} KB"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Query GitHub to find the biggest repositories by disk size."
    )
    parser.add_argument(
        "--token",
        metavar="TOKEN",
        default=None,
        help=(
            "GitHub personal access token. "
            "Unauthenticated requests are limited to 10 searches/min; "
            "authenticated requests allow 30 searches/min."
        ),
    )
    args = parser.parse_args()

    print("Querying GitHub for the biggest repositories…\n")
    repos = fetch_biggest_repos(token=args.token)

    if not repos:
        print("No results returned.")
        return

    print(f"{'Rank':<5} {'Size':>10}  {'Repository'}")
    print("-" * 60)
    for rank, repo in enumerate(repos, start=1):
        size_str = format_size(repo.get("size", 0))
        full_name = repo.get("full_name", "unknown")
        print(f"{rank:<5} {size_str:>10}  {full_name}")

    biggest = repos[0]
    print(
        f"\nBiggest repository: {biggest.get('full_name', 'unknown')} "
        f"({format_size(biggest.get('size', 0))})"
    )


if __name__ == "__main__":
    main()
