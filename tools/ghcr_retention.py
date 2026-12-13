#!/usr/bin/env python3
"""Prune old Rentron container images from GHCR.

Keeps the newest KEEP production (``sha-<40 hex>``) and dev (``dev-sha-<40 hex>``)
image versions, deletes untagged versions older than UNTAGGED_MIN_AGE_DAYS,
and never deletes a version that carries any other tag (fail safe). ``latest``
is not published any more and does not protect a version.

Each host always runs the newest image of its family (every main/dev push is
deployed), so the running image and at least nine rollback targets are kept.

Usage (dry run is the default; pass --delete to remove versions):
    GITHUB_TOKEN=... python tools/ghcr_retention.py [--keep 10] [--delete]

Standard library only, so it runs on a bare GitHub-hosted runner.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

API = "https://api.github.com"
ORG = "TheMilitaryHub"
PACKAGE = "rentron"
FAMILIES = {
    "production": re.compile(r"^sha-[0-9a-f]{40}$"),
    "dev": re.compile(r"^dev-sha-[0-9a-f]{40}$"),
}
NON_PROTECTING_TAGS = {"latest"}
UNTAGGED_MIN_AGE_DAYS = 7


def _parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _tags(version: dict) -> list[str]:
    return list(((version.get("metadata") or {}).get("container") or {}).get("tags") or [])


def classify(version: dict) -> str:
    """Return 'production', 'dev', 'untagged' or 'protected'."""
    tags = [t for t in _tags(version) if t not in NON_PROTECTING_TAGS]
    if not _tags(version):
        return "untagged"
    if not tags:
        # Only non-protecting tags such as "latest": treat as production so it ages out.
        return "production"
    families = {name for t in tags for name, rx in FAMILIES.items() if rx.match(t)}
    unknown = [t for t in tags if not any(rx.match(t) for rx in FAMILIES.values())]
    if unknown or len(families) != 1:
        return "protected"
    return families.pop()


def select_deletions(versions: list[dict], keep: int, now: datetime | None = None,
                     untagged_min_age_days: int = UNTAGGED_MIN_AGE_DAYS) -> tuple[list[dict], dict]:
    """Pick versions to delete. Returns (deletions, summary counts)."""
    if keep < 1:
        raise ValueError("keep must be at least 1")
    now = now or datetime.now(timezone.utc)
    groups: dict[str, list[dict]] = {"production": [], "dev": [], "untagged": [], "protected": []}
    for v in versions:
        groups[classify(v)].append(v)

    deletions: list[dict] = []
    summary: dict[str, dict[str, int]] = {}
    for family in ("production", "dev"):
        ordered = sorted(groups[family], key=lambda v: _parse_time(v["created_at"]), reverse=True)
        deletions.extend(ordered[keep:])
        summary[family] = {"total": len(ordered), "keep": min(keep, len(ordered)),
                           "delete": max(0, len(ordered) - keep)}

    cutoff = now - timedelta(days=untagged_min_age_days)
    old_untagged = [v for v in groups["untagged"] if _parse_time(v["created_at"]) < cutoff]
    deletions.extend(old_untagged)
    summary["untagged"] = {"total": len(groups["untagged"]), "keep": len(groups["untagged"]) - len(old_untagged),
                           "delete": len(old_untagged)}
    summary["protected"] = {"total": len(groups["protected"]), "keep": len(groups["protected"]), "delete": 0}
    return deletions, summary


def _request(method: str, url: str, token: str):
    req = urllib.request.Request(url, method=method, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "rentron-ghcr-retention",
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = resp.read()
        return (json.loads(body) if body else None), resp.headers.get("Link", "")


def list_versions(token: str) -> list[dict]:
    url = f"{API}/orgs/{ORG}/packages/container/{PACKAGE}/versions?per_page=100&state=active"
    versions: list[dict] = []
    while url:
        page, link = _request("GET", url, token)
        versions.extend(page)
        match = re.search(r'<([^>]+)>;\s*rel="next"', link)
        url = match.group(1) if match else None
    return versions


def _label(v: dict) -> str:
    tags = ",".join(_tags(v)) or "<untagged>"
    return f"{v['id']}  {v['created_at']}  {tags}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--keep", type=int, default=int(os.getenv("GHCR_KEEP", "10")))
    parser.add_argument("--delete", action="store_true", help="actually delete (default: dry run)")
    args = parser.parse_args(argv)

    token = os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
    if not token:
        print("GITHUB_TOKEN is required", file=sys.stderr)
        return 2

    versions = list_versions(token)
    deletions, summary = select_deletions(versions, args.keep)
    print(f"{len(versions)} versions of ghcr.io/{ORG.lower()}/{PACKAGE}; keeping newest {args.keep} per family")
    for family, counts in summary.items():
        print(f"  {family:<10} total {counts['total']:>4}  keep {counts['keep']:>4}  delete {counts['delete']:>4}")

    if not deletions:
        print("Nothing to delete.")
        return 0
    mode = "Deleting" if args.delete else "Dry run: would delete"
    print(f"{mode} {len(deletions)} version(s):")
    failures = 0
    for v in deletions:
        print(f"  {_label(v)}")
        if not args.delete:
            continue
        try:
            _request("DELETE", f"{API}/orgs/{ORG}/packages/container/{PACKAGE}/versions/{v['id']}", token)
        except urllib.error.HTTPError as exc:
            failures += 1
            print(f"    failed: HTTP {exc.code}", file=sys.stderr)
    if failures:
        print(f"{failures} deletion(s) failed. The workflow token needs Admin access to the package "
              "(package settings -> Manage Actions access -> this repository: Admin).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
