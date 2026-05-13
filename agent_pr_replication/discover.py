"""PR discovery — find candidate PRs that meet v0.2 sampling criteria.

Uses GitHub's REST API (no auth required for public search, rate-limited
to 30 req/min). For production runs we recommend authenticated requests
via `gh api`.
"""

from __future__ import annotations

import json
import re
import subprocess
import time
from dataclasses import dataclass

from agent_pr_replication.schema import Language

MIN_MERGE_DATE = "2026-04-15"
MIN_DIFF_LOC = 5
MAX_DIFF_LOC = 500
LANG_FILTER: dict[Language, list[str]] = {
    "python": [".py"],
    "typescript": [".ts", ".tsx"],
    "javascript": [".js", ".jsx", ".mjs", ".cjs"],
    "go": [".go"],
    "rust": [".rs"],
}
EXCLUDED_OWNERS = {
    "saucam", "aider-ai", "Aider-AI", "cline", "OpenHands",
    "OpenHands-Robot", "All-Hands-AI",
}


@dataclass
class Candidate:
    """One PR that meets the sampling criteria."""

    repo: str
    repo_url: str
    pr_number: int
    pr_url: str
    merged_at: str
    merge_sha: str
    base_sha: str
    title: str
    author: str
    files: list[str]
    loc_added: int
    loc_deleted: int
    primary_language: Language
    has_test_changes: bool
    license: str | None


def _gh_api(args: list[str]) -> str:
    """Run `gh api` and return stdout. Raises CalledProcessError on failure."""
    out = subprocess.check_output(
        ["gh", "api"] + args,
        text=True, stderr=subprocess.DEVNULL,
    )
    return out


def _gh_search_prs_for_language(
    language: Language,
    per_page: int = 30,
    pages: int = 3,
) -> list[dict]:
    """Search PRs in a language merged on/after MIN_MERGE_DATE."""
    gh_label = {
        "python": "Python", "typescript": "TypeScript", "javascript": "JavaScript",
        "go": "Go", "rust": "Rust",
    }[language]
    out: list[dict] = []
    for page in range(1, pages + 1):
        q = (
            f"language:{gh_label} is:merged is:public "
            f"merged:>={MIN_MERGE_DATE}"
        )
        try:
            raw = _gh_api([
                "-X", "GET", "search/issues",
                "-f", f"q={q} type:pr",
                "-f", f"per_page={per_page}",
                "-f", f"page={page}",
                "-f", "sort=updated",
                "-f", "order=desc",
            ])
        except subprocess.CalledProcessError:
            break
        items = json.loads(raw).get("items") or []
        if not items:
            break
        out.extend(items)
        time.sleep(2.5)  # rate limit politeness
    return out


def _fetch_pr_detail(owner: str, repo: str, number: int) -> dict | None:
    try:
        raw = _gh_api([f"repos/{owner}/{repo}/pulls/{number}"])
        return json.loads(raw)
    except (subprocess.CalledProcessError, json.JSONDecodeError):
        return None


def _fetch_pr_files(owner: str, repo: str, number: int) -> list[dict]:
    try:
        raw = _gh_api([f"repos/{owner}/{repo}/pulls/{number}/files",
                       "-f", "per_page=100"])
        return json.loads(raw)
    except (subprocess.CalledProcessError, json.JSONDecodeError):
        return []


def _fetch_repo_meta(owner: str, repo: str) -> dict | None:
    try:
        raw = _gh_api([f"repos/{owner}/{repo}"])
        return json.loads(raw)
    except (subprocess.CalledProcessError, json.JSONDecodeError):
        return None


def _classify_files(files: list[dict], lang: Language) -> tuple[list[str], int, int, bool]:
    """Return (file_paths, loc_added, loc_deleted, has_test_changes)."""
    exts = LANG_FILTER[lang]
    paths: list[str] = []
    loc_added = 0
    loc_deleted = 0
    has_test = False
    for f in files:
        name = f.get("filename") or ""
        paths.append(name)
        loc_added += int(f.get("additions") or 0)
        loc_deleted += int(f.get("deletions") or 0)
        n = name.lower()
        if any(seg in n for seg in ("/test/", "/tests/", "/__tests__/", "test_", "_test.")):
            has_test = True
        if any(seg in n for seg in (".test.", ".spec.")):
            has_test = True
    return paths, loc_added, loc_deleted, has_test


def find_candidate_prs(
    language: Language,
    target: int = 5,
    max_audit: int = 60,
) -> list[Candidate]:
    """Walk recent merged PRs for `language`. Stop once `target` candidates pass."""
    raw_prs = _gh_search_prs_for_language(language, per_page=30, pages=2)
    if not raw_prs:
        return []
    out: list[Candidate] = []
    audited = 0
    for item in raw_prs:
        if audited >= max_audit or len(out) >= target:
            break
        # search/issues result: pull URL is in pull_request.url
        pr_url = (item.get("pull_request") or {}).get("html_url") or item.get("html_url") or ""
        m = re.match(r"https://github\.com/([^/]+)/([^/]+)/pull/(\d+)", pr_url)
        if not m:
            continue
        owner, repo_name, number = m.group(1), m.group(2), int(m.group(3))
        if owner in EXCLUDED_OWNERS:
            continue
        full = f"{owner}/{repo_name}"

        # Repo metadata
        time.sleep(2.5)
        meta = _fetch_repo_meta(owner, repo_name)
        if not meta or meta.get("private") or meta.get("archived") or meta.get("fork"):
            continue
        primary_lang_label = (meta.get("language") or "").lower()
        if primary_lang_label != language:
            continue
        license_dict = meta.get("license") or {}
        license_id = license_dict.get("spdx_id") if isinstance(license_dict, dict) else None

        # PR detail
        time.sleep(2.5)
        pr = _fetch_pr_detail(owner, repo_name, number)
        if not pr:
            continue
        if not pr.get("merged_at"):
            continue
        if pr.get("merged_at", "")[:10] < MIN_MERGE_DATE:
            continue
        # File list + size + has-test check
        time.sleep(2.5)
        files = _fetch_pr_files(owner, repo_name, number)
        if not files:
            continue
        paths, loc_added, loc_deleted, has_test = _classify_files(files, language)
        total_loc = loc_added + loc_deleted
        if total_loc < MIN_DIFF_LOC or total_loc > MAX_DIFF_LOC:
            continue
        if not has_test:
            continue
        audited += 1
        out.append(Candidate(
            repo=full,
            repo_url=f"https://github.com/{full}",
            pr_number=number,
            pr_url=pr_url,
            merged_at=pr["merged_at"][:10],
            merge_sha=pr.get("merge_commit_sha") or "",
            base_sha=(pr.get("base") or {}).get("sha") or "",
            title=pr.get("title") or "",
            author=(pr.get("user") or {}).get("login") or "unknown",
            files=paths,
            loc_added=loc_added,
            loc_deleted=loc_deleted,
            primary_language=language,
            has_test_changes=has_test,
            license=license_id,
        ))
    return out
