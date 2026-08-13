#!/usr/bin/env python3
"""
Fetch EU UX feedback GitHub Issues via the GitHub REST API with pagination.
================================================================================
Data acquisition step for the quarterly EU UX insights sync.

Implements the required GitHub API access pattern:
  * Pagination with `per_page` and `page` parameters to traverse ALL records
  * Rate-limit handling (checks X-RateLimit-Remaining, sleeps until reset)
  * Exponential-backoff retry logic on transient failures (5xx / timeout)

Output:
  analysis_output/fetched_issues.json   - raw issues (metadata + body)
  analysis_output/fetched_issues_meta.json - fetch summary (pages, counts)

Usage:
    GITHUB_TOKEN=<token> python3 scripts/fetch_issues.py \
        --owner atool3800-stack --repo project_20260813_011438_9f44fe57
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime

import requests

API = "https://api.github.com"
PER_PAGE = 100          # maximum page size for the Issues list API
MAX_RETRIES = 5
BASE_BACKOFF = 2.0      # seconds


def get_session(token: str) -> requests.Session:
    s = requests.Session()
    s.headers.update({
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    return s


def check_rate_limit(resp: requests.Response, session: requests.Session) -> None:
    """If we are close to the rate limit, sleep until reset."""
    remaining = resp.headers.get("X-RateLimit-Remaining")
    reset = resp.headers.get("X-RateLimit-Reset")
    if remaining is not None and remaining.isdigit() and int(remaining) < 20:
        if reset:
            sleep_s = max(0, int(reset) - int(time.time())) + 5
            print(f"[rate-limit] {remaining} remaining, sleeping {sleep_s}s until reset")
            time.sleep(sleep_s)


def fetch_page(session: requests.Session, owner: str, repo: str, page: int,
               per_page: int = PER_PAGE) -> list:
    url = f"{API}/repos/{owner}/{repo}/issues"
    params = {"state": "all", "per_page": per_page, "page": page}
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = session.get(url, params=params, timeout=30)
        except requests.RequestException as exc:
            print(f"[retry] page {page} attempt {attempt} request error: {exc}")
            time.sleep(BASE_BACKOFF * (2 ** (attempt - 1)))
            continue

        check_rate_limit(resp, session)

        if resp.status_code == 200:
            return resp.json()

        if resp.status_code == 403 and "rate limit" in resp.text.lower():
            # secondary/primary rate limit
            reset = resp.headers.get("X-RateLimit-Reset")
            sleep_s = max(0, int(reset) - int(time.time())) + 5 if reset else 60
            print(f"[rate-limit] 403, sleeping {sleep_s}s")
            time.sleep(sleep_s)
            continue

        if resp.status_code >= 500:
            print(f"[retry] page {page} attempt {attempt} HTTP {resp.status_code}")
            time.sleep(BASE_BACKOFF * (2 ** (attempt - 1)))
            continue

        print(f"[error] page {page} HTTP {resp.status_code}: {resp.text[:300]}")
        resp.raise_for_status()

    raise RuntimeError(f"Failed to fetch page {page} after {MAX_RETRIES} attempts")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--owner", default="atool3800-stack")
    parser.add_argument("--repo", default="project_20260813_011438_9f44fe57")
    parser.add_argument("--out", default="analysis_output/fetched_issues.json")
    parser.add_argument("--max-pages", type=int, default=0, help="0 = fetch all pages")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        print("GITHUB_TOKEN environment variable is required", file=sys.stderr)
        return 2

    session = get_session(token)

    issues = []
    page = 1
    pages_fetched = 0
    start = time.time()
    while True:
        page_items = fetch_page(session, args.owner, args.repo, page)
        # Exclude pull requests (they appear in the issues endpoint with a pull_request key)
        real_issues = [it for it in page_items if "pull_request" not in it]
        issues.extend(real_issues)
        pages_fetched += 1
        print(f"[page {page}] fetched {len(real_issues)} issues (cumulative {len(issues)})")

        if len(page_items) < PER_PAGE:
            break
        if args.max_pages and pages_fetched >= args.max_pages:
            break
        page += 1

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    out_path = os.path.join(os.path.dirname(__file__), "..", args.out)
    out_path = os.path.abspath(out_path)

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"fetched_at": datetime.utcnow().isoformat() + "Z",
                   "owner": args.owner, "repo": args.repo,
                   "total_fetched": len(issues),
                   "pages": pages_fetched,
                   "issues": issues}, f, ensure_ascii=False, indent=1)

    meta = {"fetched_at": datetime.utcnow().isoformat() + "Z",
            "owner": args.owner, "repo": args.repo,
            "pages_fetched": pages_fetched,
            "total_issues": len(issues),
            "elapsed_seconds": round(time.time() - start, 1)}
    with open(os.path.join(os.path.dirname(out_path), "fetched_issues_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    print(f"\nDone. Fetched {len(issues)} issues across {pages_fetched} pages "
          f"in {meta['elapsed_seconds']}s -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
