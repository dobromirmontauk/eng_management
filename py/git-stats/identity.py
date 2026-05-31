#!/usr/bin/env python3
"""
Identity resolution + repo de-duplication for git-stats.

Real people commit under multiple (name, email) handles — different emails, name
spellings, even typo'd domains (e.g. ``@mashgin.con``). And a single GitHub repo is
often cloned into several local dirs that share one ``origin`` remote. This module
collapses both so per-person metrics are trustworthy.

Merge rule (union-find): two raw handles belong to the same person if they share the
same email OR the same normalized name. Email is the strong signal; name bridges
typo'd-domain cases. Clusters joined *only* by name are flagged for human review.
"""

import os
import re
import glob
import subprocess
import unicodedata
from collections import defaultdict

# Handles we never want to treat as a person.
BOT_PATTERNS = re.compile(
    r"(noreply|no-reply|dependabot|renovate|github-actions|\[bot\]|semantic-release|"
    r"snyk-bot|greenkeeper|imgbot|allcontributors)",
    re.I,
)


def normalize_name(name: str) -> str:
    """Lowercase, strip accents, collapse whitespace — for fuzzy name matching."""
    name = unicodedata.normalize("NFKD", name)
    name = "".join(c for c in name if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", name).strip().lower()


def normalize_email(email: str) -> str:
    return email.strip().lower()


def canonical_remote(url: str) -> str:
    """Reduce any git remote URL to ``host/org/repo`` so clone variants collapse."""
    url = url.strip()
    url = re.sub(r"^\w+://", "", url)          # drop scheme (ssh://, https://)
    url = re.sub(r"^[^@]+@", "", url)          # drop user@
    url = url.replace(":", "/", 1)             # git@github.com:org/repo -> github.com/org/repo
    url = re.sub(r"\.git$", "", url)           # drop trailing .git
    return url.lower()


def discover_repos(root):
    """Yield (canonical_repo, dir) for each unique remote under *root* (dedup clones)."""
    seen = {}
    for d in sorted(glob.glob(os.path.join(os.path.expanduser(root), "*"))):
        if not os.path.isdir(os.path.join(d, ".git")):
            continue
        try:
            url = subprocess.run(
                ["git", "-C", d, "remote", "get-url", "origin"],
                capture_output=True, text=True,
            ).stdout.strip()
        except Exception:
            url = ""
        key = canonical_remote(url) if url else os.path.abspath(d)
        seen.setdefault(key, d)   # first clone wins
    return seen  # {canonical_repo: dir}


def collect_handles(repo_dir, since):
    """Return {(name, email): commit_count} for *repo_dir* since *since*."""
    out = subprocess.run(
        ["git", "-C", repo_dir, "log", f"--since={since}", "--format=%an\t%ae"],
        capture_output=True, text=True,
    ).stdout
    counts = defaultdict(int)
    for line in out.splitlines():
        if "\t" not in line:
            continue
        name, email = line.split("\t", 1)
        counts[(name.strip(), email.strip())] += 1
    return counts


class _UnionFind:
    def __init__(self):
        self.parent = {}

    def find(self, x):
        self.parent.setdefault(x, x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[ra] = rb


def build_roster(root="~/src", since="1 year ago", repos=None):
    """
    Returns a list of person dicts sorted by commits desc:
      {commits, repos, handles: [(name,email,count)], display, name_only_merge}

    *repos* may be a pre-built {repo_key: dir} mapping (e.g. bare clones); if None,
    repos are discovered under *root*.
    """
    if repos is None:
        repos = discover_repos(root)

    # (name,email) -> total commits, and which repos
    handle_commits = defaultdict(int)
    handle_repos = defaultdict(set)
    for canon, d in repos.items():
        for (name, email), c in collect_handles(d, since).items():
            if BOT_PATTERNS.search(name) or BOT_PATTERNS.search(email):
                continue
            handle_commits[(name, email)] += c
            handle_repos[(name, email)].add(canon)

    handles = list(handle_commits)

    # Union-find: link by shared email and by shared normalized name.
    uf = _UnionFind()
    by_email = defaultdict(list)
    by_name = defaultdict(list)
    for h in handles:
        uf.find(h)
        name, email = h
        by_email[normalize_email(email)].append(h)
        by_name[normalize_name(name)].append(h)

    email_linked = set()  # handles that got merged via a shared email
    for group in by_email.values():
        for h in group[1:]:
            uf.union(group[0], h)
            email_linked.add(h)
            email_linked.add(group[0])
    for group in by_name.values():
        for h in group[1:]:
            uf.union(group[0], h)

    # Gather clusters.
    clusters = defaultdict(list)
    for h in handles:
        clusters[uf.find(h)].append(h)

    people = []
    for members in clusters.values():
        members.sort(key=lambda h: handle_commits[h], reverse=True)
        total = sum(handle_commits[h] for h in members)
        repos_touched = set().union(*(handle_repos[h] for h in members))
        # Was this cluster held together only by name (no shared email within it)?
        emails = {normalize_email(e) for _, e in members}
        name_only = len(members) > 1 and not (set(members) & email_linked)
        people.append({
            "commits": total,
            "repos": len(repos_touched),
            "handles": [(n, e, handle_commits[(n, e)]) for n, e in members],
            "display": members[0][0],
            "emails": sorted(emails),
            "name_only_merge": name_only,
        })

    people.sort(key=lambda p: p["commits"], reverse=True)
    return people, repos


def _fmt(people, repos, min_commits=1):
    lines = []
    lines.append(f"Scanned {len(repos)} unique repos (clones de-duplicated).")
    shown = [p for p in people if p["commits"] >= min_commits]
    lines.append(f"{len(shown)} distinct people (>= {min_commits} commits in window).\n")
    for i, p in enumerate(shown, 1):
        flag = "  ⚠ merged-by-name-only" if p["name_only_merge"] else ""
        lines.append(f"{i:3d}. {p['display']}  —  {p['commits']} commits, {p['repos']} repos{flag}")
        for n, e, c in p["handles"]:
            lines.append(f"        {c:>6}  {n} <{e}>")
    return "\n".join(lines)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Print a de-duplicated engineer roster.")
    ap.add_argument("--root", default="~/src")
    ap.add_argument("--since", default="1 year ago")
    ap.add_argument("--min-commits", type=int, default=5)
    args = ap.parse_args()
    people, repos = build_roster(args.root, args.since)
    print(_fmt(people, repos, args.min_commits))
