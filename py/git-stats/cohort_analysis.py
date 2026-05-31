#!/usr/bin/env python3
"""
Per-engineer weekly output (commits + merged PRs) with jump-vs-gradual detection.

Goal: for a chosen set of engineers, plot weekly commits and merged PRs over a window
and detect, per person, whether output had a *step change* (jump) or a *gradual* rise —
and when. Designed to test the hypothesis that AI adoption produced a step-up in output,
with Oct–Dec 2025 expected to be a flat baseline (nobody using AI seriously yet).

Commits come from local bare clones of every mashgin repo (full, host-agnostic history).
Merged PRs come from the GitHub API via `gh` (GitHub-era only).
"""

import os
import csv
import glob
import json
import subprocess
import datetime as dt
from collections import defaultdict

import numpy as np

from identity import normalize_name

CACHE = os.path.expanduser("~/src-personal/eng_management/.repocache")          # treeless, full history (tenure)
BLOBS = os.path.expanduser("~/src-personal/eng_management/.repocache_blobs")     # blobful since 2025-06 (line stats)
METRICS = ["main", "all", "ai", "lines"]
_RESULTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
os.makedirs(_RESULTS, exist_ok=True)
OUT_CSV = os.path.join(_RESULTS, "cohort_weekly.csv")              # week, username, main, all
OUT_CSV_BY_REPO = os.path.join(_RESULTS, "cohort_weekly_by_repo.csv")  # + repo (for stacking)
OUT_PEOPLE = os.path.join(_RESULTS, "cohort_people.csv")          # per-person metadata + default filter

LEAVE_GAP_WEEKS = 6             # >= this many consecutive zero weeks (in active span) = likely leave
INACTIVE_DAYS = 28             # no commit in last N days = likely departed / inactive

# Roster + study dates live in cohort_config.py (gitignored — real names/emails).
# Copy cohort_config.example.py -> cohort_config.py and fill in your cohort.
from cohort_config import PEOPLE, WINDOW_START, BASELINE, CUTOFF  # noqa: E402


def monday(d: dt.date) -> dt.date:
    return d - dt.timedelta(days=d.weekday())


def week_index(start: dt.date, end: dt.date):
    """List of Monday dates from start..end inclusive."""
    w = monday(start)
    out = []
    while w <= end:
        out.append(w)
        w += dt.timedelta(days=7)
    return out


def build_matchers():
    """email -> person_name, normalized_name -> person_name."""
    by_email, by_name = {}, {}
    for p in PEOPLE:
        for e in p["emails"]:
            by_email[e.lower()] = p["name"]
        for n in p["names"]:
            by_name[normalize_name(n)] = p["name"]
    return by_email, by_name


def _new_metric_store():
    # store[person][week][repo] = {"main":,"all":,"ai":,"lines":}
    return defaultdict(lambda: defaultdict(lambda: defaultdict(
        lambda: {"main": 0, "all": 0, "ai": 0, "lines": 0})))


def collect_commits(start: dt.date):
    """
    Returns (data, first_seen, last_seen).

    data[person][week][repo] = {main, all, ai, lines}:
      main  = commits on the default branch (≈ merged PRs / shipped, given squash-merges)
      all   = commits on every branch = total effort created
      ai    = subset of `all` whose message is Claude-authored (Co-Authored-By: Claude
              / "Generated with Claude Code" / a *-claude author identity)
      lines = lines changed (added+deleted) across all branches = commit size / output volume

    Window time-series come from the blobful shallow cache (BLOBS, has diffs); first/last-seen
    come from the treeless full-history cache (CACHE).
    """
    by_email, by_name = build_matchers()
    data = _new_metric_store()
    first_seen, last_seen = {}, {}

    def person_of(email, name):
        return by_email.get(email.lower()) or by_name.get(normalize_name(name))

    def is_ai(text):
        t = text.lower()
        return ("claude" in t) or ("🤖 generated with" in t)

    for d in glob.glob(os.path.join(BLOBS, "*.git")):
        repo = os.path.basename(d)[:-4]
        ref = subprocess.run(["git", "-C", d, "symbolic-ref", "--short", "HEAD"],
                             capture_output=True, text=True).stdout.strip() or "HEAD"
        since = f"--since={start.isoformat()}"

        # main (default branch) counts — NUL-separated records
        out = subprocess.run(["git", "-C", d, "log", ref, since, "-z",
                              "--date=short", "--format=%ad\x1f%ae\x1f%an"],
                             capture_output=True, text=True).stdout
        for rec in out.split("\x00"):
            f = rec.split("\x1f")
            if len(f) != 3:
                continue
            person = person_of(f[1], f[2])
            if person:
                try:
                    data[person][monday(dt.date.fromisoformat(f[0]))][repo]["main"] += 1
                except ValueError:
                    pass

        # all branches: counts + AI flag (need message body)
        out = subprocess.run(["git", "-C", d, "log", "--all", since, "-z",
                              "--date=short", "--format=%ad\x1f%ae\x1f%an\x1f%s\x1f%b"],
                             capture_output=True, text=True).stdout
        for rec in out.split("\x00"):
            f = rec.split("\x1f")
            if len(f) < 3:
                continue
            person = person_of(f[1], f[2])
            if not person:
                continue
            try:
                wk = monday(dt.date.fromisoformat(f[0]))
            except ValueError:
                continue
            cell = data[person][wk][repo]
            cell["all"] += 1
            if is_ai((f[3] if len(f) > 3 else "") + " " + (f[4] if len(f) > 4 else "")):
                cell["ai"] += 1

        # all branches: lines changed (numstat)
        out = subprocess.run(["git", "-C", d, "log", "--all", since, "--numstat",
                              "--date=short", "--format=\x1e%ad\x1f%ae\x1f%an"],
                             capture_output=True, text=True).stdout
        for chunk in out.split("\x1e"):
            lines = chunk.splitlines()
            if not lines:
                continue
            f = lines[0].split("\x1f")
            if len(f) != 3:
                continue
            person = person_of(f[1], f[2])
            if not person:
                continue
            try:
                wk = monday(dt.date.fromisoformat(f[0]))
            except ValueError:
                continue
            tot = 0
            for nl in lines[1:]:
                p = nl.split("\t")
                if len(p) == 3 and p[0] != "-" and p[1] != "-":
                    tot += int(p[0]) + int(p[1])
            data[person][wk][repo]["lines"] += tot

    # first/last-seen across full history (treeless cache)
    for d in glob.glob(os.path.join(CACHE, "*.git")):
        out = subprocess.run(["git", "-C", d, "log", "--all", "--date=short",
                              "--format=%ad\t%ae\t%an"], capture_output=True, text=True).stdout
        for line in out.splitlines():
            parts = line.split("\t")
            if len(parts) != 3:
                continue
            person = person_of(parts[1], parts[2])
            if not person:
                continue
            try:
                cd = dt.date.fromisoformat(parts[0])
            except ValueError:
                continue
            if person not in first_seen or cd < first_seen[person]:
                first_seen[person] = cd
            if person not in last_seen or cd > last_seen[person]:
                last_seen[person] = cd
    return data, first_seen, last_seen


def trim_active(values, weeks):
    """Drop leading/trailing zero weeks so a hire date isn't read as a step."""
    nz = [i for i, v in enumerate(values) if v > 0]
    if not nz:
        return values, weeks
    lo, hi = nz[0], nz[-1]
    return values[lo:hi + 1], weeks[lo:hi + 1]


def classify(values):
    """
    Fit constant / single-step / linear models to a weekly series.
    Returns dict: kind in {flat, jump, gradual}, changepoint index, before/after means, etc.
    """
    y = np.asarray(values, float)
    n = len(y)
    if n < 8:
        return dict(kind="insufficient", n=n)
    null_sse = float(((y - y.mean()) ** 2).sum()) or 1e-9

    # linear trend
    x = np.arange(n)
    A = np.vstack([x, np.ones(n)]).T
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    lin_sse = float(((y - A @ coef) ** 2).sum())
    slope = float(coef[0])

    # best single step (>=4 weeks each side); needs n>=9 for a candidate to exist
    best = None
    for k in range(4, n - 4):
        a, b = y[:k], y[k:]
        sse = float(((a - a.mean()) ** 2).sum() + ((b - b.mean()) ** 2).sum())
        if best is None or sse < best[0]:
            best = (sse, k, float(a.mean()), float(b.mean()), a, b)
    if best is None:
        # too short for a step; fall back to flat/gradual on the linear fit
        kind = "gradual" if (1 - lin_sse / null_sse) >= 0.15 and slope else "flat"
        return dict(kind=kind, n=n, cp_index=None, mean_before=float(y.mean()),
                    mean_after=float(y.mean()), pct=0.0, t=0.0, slope=slope,
                    r2_step=0.0, r2_lin=1 - lin_sse / null_sse)
    step_sse, k, mb, ma, a, b = best
    # Welch t for the step
    va, vb = a.var(ddof=1) if len(a) > 1 else 0, b.var(ddof=1) if len(b) > 1 else 0
    denom = (va / len(a) + vb / len(b)) ** 0.5 or 1e-9
    t = (ma - mb) / denom

    r2_step = 1 - step_sse / null_sse
    r2_lin = 1 - lin_sse / null_sse

    if max(r2_step, r2_lin) < 0.15:
        kind = "flat"
    elif r2_step >= r2_lin and ma > mb and abs(t) >= 2:
        kind = "jump"
    elif r2_lin > r2_step and abs(slope) > 0:
        kind = "gradual"
    else:
        kind = "flat"
    return dict(kind=kind, n=n, cp_index=k, mean_before=mb, mean_after=ma,
                pct=(ma - mb) / mb * 100 if mb else float("inf"),
                t=t, slope=slope, r2_step=r2_step, r2_lin=r2_lin)


TOP_REPOS_PER_PERSON = 8


def max_zero_gap(values):
    """Longest run of consecutive zero weeks within the active span (leading/trailing zeros trimmed)."""
    nz = [i for i, v in enumerate(values) if v > 0]
    if len(nz) < 2:
        return 0
    span = values[nz[0]:nz[-1] + 1]
    gap = run = 0
    for v in span:
        run = run + 1 if v == 0 else 0
        gap = max(gap, run)
    return gap


def main():
    """Build the weekly CSVs + per-person metadata that the Streamlit dashboard reads."""
    weeks = week_index(WINDOW_START, dt.date.today())
    data, first_seen, last_seen = collect_commits(WINDOW_START)
    names = [p["name"] for p in PEOPLE]
    today = dt.date.today()

    def wk_total(name, wk, metric):
        return sum(cell[metric] for cell in data[name].get(wk, {}).values())

    # Per-week summary: week, username, main, all, ai, lines
    with open(OUT_CSV, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["week", "username"] + METRICS)
        for name in names:
            for wk in weeks:
                w.writerow([wk.isoformat(), name] + [wk_total(name, wk, m) for m in METRICS])

    # Per-week-per-repo detail (for stacking): week, username, repo, main, all, ai, lines
    with open(OUT_CSV_BY_REPO, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["week", "username", "repo"] + METRICS)
        for name in names:
            for wk in weeks:
                for repo in sorted(data[name].get(wk, {})):
                    cell = data[name][wk][repo]
                    if any(cell[m] for m in METRICS):
                        w.writerow([wk.isoformat(), name, repo] + [cell[m] for m in METRICS])

    # Per-person metadata + default include/exclude decision.
    with open(OUT_PEOPLE, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["username", "first_commit", "last_commit", "active_weeks",
                    "baseline_per_wk", "recent_per_wk", "max_gap_weeks",
                    "default_include", "reason"])
        print(f"{'Person':<24}{'first commit':>14}{'last':>12}{'gap':>5}  include  reason")
        print("-" * 86)
        for name in names:
            cvals = [wk_total(name, wk, "all") for wk in weeks]
            act_vals, _ = trim_active(cvals, weeks)
            active_weeks = len([v for v in act_vals if v > 0])
            bl = [v for wk, v in zip(weeks, cvals) if BASELINE[0] <= wk <= BASELINE[1]]
            fc, lc = first_seen.get(name), last_seen.get(name)
            gap = max_zero_gap(cvals)

            reasons = []
            if fc is None:
                reasons.append("no commits found")
            else:
                if fc > CUTOFF:
                    reasons.append(f"started {fc} (after Oct 1)")
                if lc and (today - lc).days > INACTIVE_DAYS:
                    reasons.append(f"inactive since {lc}")
                if gap >= LEAVE_GAP_WEEKS:
                    reasons.append(f"{gap}-wk gap (leave?)")
            include = not reasons
            w.writerow([name, fc or "", lc or "", active_weeks,
                        round(np.mean(bl) if bl else 0, 1), round(np.mean(cvals[-8:]), 1),
                        gap, include, "; ".join(reasons)])
            print(f"{name:<24}{str(fc):>14}{str(lc):>12}{gap:>5}  "
                  f"{'yes' if include else 'NO ':>7}  {'; '.join(reasons)}")

    print(f"\nWrote {OUT_CSV}\n      {OUT_CSV_BY_REPO}\n      {OUT_PEOPLE}")


if __name__ == "__main__":
    main()
