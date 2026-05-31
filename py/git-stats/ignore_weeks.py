#!/usr/bin/env python3
"""
Tag each (engineer, week) and run the AI event-study.

Adds columns to results/cohort_weekly.csv:
  vacation  - >=3 OOO weekdays that week (from the company Out-Of-Office calendar)
  low       - commits < 25% of the person's active-median (likely partial leave)
  ignore    - vacation OR low  (skip these weeks in analysis)
  ai_cutoff - the engineer's first Claude-authored week (their personal AI adoption date)
  rel_week  - weeks relative to that cutoff (0 = adoption week; per-engineer resolution)
  phase     - "before" / "after" (blank if the engineer never adopted)

Also writes results/cohort_ignore_weeks.csv (for the dashboard markers) and prints the
±8-week aligned before/after comparison (vacation/low weeks excluded).
"""
import csv, os, re, unicodedata, datetime as dt
from collections import defaultdict
import numpy as np
import pandas as pd

from cohort_analysis import PEOPLE, OUT_CSV, _RESULTS
from cohort_config import NAME_KEY_OVERRIDES

OOO_CSV = "/tmp/ooo_events.csv"
OUT_IGNORE = os.path.join(_RESULTS, "cohort_ignore_weeks.csv")
OOO_DAYS_FOR_WEEK = 3
LOW_FRACTION = 0.25
ALIGN = 8   # +/- weeks around each engineer's AI cutoff


def norm(s):
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def monday(d):
    return d - dt.timedelta(days=d.weekday())


# default: match on the person's first name; overrides (shared names, nicknames) from config
KEYS = {p["name"]: ([norm(p["name"].split()[0])], []) for p in PEOPLE}
KEYS.update(NAME_KEY_OVERRIDES)


def match_person(summary):
    s = norm(summary)
    for name, (pos, neg) in KEYS.items():
        if any(re.search(rf"\b{re.escape(w)}\b", s) for w in pos) and \
           not any(re.search(rf"\b{re.escape(w)}\b", s) for w in neg):
            return name
    return None


def ooo_weeks():
    out = defaultdict(lambda: defaultdict(int))
    if not os.path.exists(OOO_CSV):
        return out
    with open(OOO_CSV) as f:
        for row in csv.reader(f):
            if len(row) < 3:
                continue
            start, end, summary = row[0], row[1], ",".join(row[2:])
            name = match_person(summary)
            if not name:
                continue
            try:
                s = dt.date.fromisoformat(start[:10]); e = dt.date.fromisoformat(end[:10])
            except ValueError:
                continue
            d = s
            while d < e:
                if d.weekday() < 5:
                    out[name][monday(d)] += 1
                d += dt.timedelta(days=1)
            if s == e and s.weekday() < 5:
                out[name][monday(s)] += 1
    return out


def main():
    voo = ooo_weeks()
    df = pd.read_csv(OUT_CSV, parse_dates=["week"])
    df = df.sort_values(["username", "week"]).reset_index(drop=True)

    vacation, low, cutoff_map = {}, {}, {}
    for name in df.username.unique():
        s = df[df.username == name]
        allv = s["all"].tolist(); wks = [d.date() for d in s["week"]]
        # vacation
        for w in wks:
            vacation[(name, w)] = voo.get(name, {}).get(dt.date(w.year, w.month, w.day) if False else w, 0) >= OOO_DAYS_FOR_WEEK
        # low (within active span)
        nz = [i for i, v in enumerate(allv) if v > 0]
        med = 0
        if nz:
            span = allv[nz[0]:nz[-1] + 1]
            med = float(pd.Series(span).median() or 0)
        thr = max(1, LOW_FRACTION * med)
        for i, w in enumerate(wks):
            in_span = bool(nz) and nz[0] <= i <= nz[-1]
            low[(name, w)] = in_span and allv[i] < thr
        # AI cutoff = first week with ai>0
        ai_wks = [wks[i] for i, a in enumerate(s["ai"].tolist()) if a > 0]
        cutoff_map[name] = min(ai_wks) if ai_wks else None

    def vac(r): return bool(vacation.get((r.username, r.week.date()), False))
    def lo(r):  return bool(low.get((r.username, r.week.date()), False))
    df["vacation"] = df.apply(vac, axis=1)
    df["low"] = df.apply(lo, axis=1)
    df["ignore"] = df["vacation"] | df["low"]
    df["ai_cutoff"] = df["username"].map(lambda n: cutoff_map[n].isoformat() if cutoff_map[n] else "")
    def relw(r):
        c = cutoff_map[r.username]
        return (r.week.date() - c).days // 7 if c else ""
    df["rel_week"] = df.apply(relw, axis=1)
    df["phase"] = df.apply(lambda r: "" if r.ai_cutoff == "" else ("before" if r.rel_week < 0 else "after"), axis=1)

    df.to_csv(OUT_CSV, index=False)

    # dashboard ignore CSV
    with open(OUT_IGNORE, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["week", "username", "reason"])
        for _, r in df[df.ignore].iterrows():
            w.writerow([r.week.date().isoformat(), r.username,
                        "vacation+low" if (r.vacation and r.low) else ("vacation" if r.vacation else "low")])

    # ---- ±8-week aligned event study (exclude ignored weeks) ----
    meta = pd.read_csv(os.path.join(_RESULTS, "cohort_people.csv"))
    reason = dict(zip(meta.username, meta.reason.fillna("")))

    print(f"\nAI event study: mean per active, non-ignored week, aligned to each engineer's "
          f"first Claude week (rel_week 0). Window [-{ALIGN},-1] vs [0,+{ALIGN-1}].")
    print("(excluded: no real pre-period i.e. new hires, and on-leave/departed engineers)\n")
    print(f"{'engineer':<22}{'cutoff':>12}{'preN':>5}{'postN':>6}{'pre c/w':>9}{'post c/w':>9}{'Δ%':>7}")
    print("-" * 79)
    rows = []
    for name in [p["name"] for p in PEOPLE]:
        c = cutoff_map.get(name)
        if not c:
            continue
        if "inactive" in reason.get(name, "") or "leave" in reason.get(name, ""):
            continue  # departing/on-leave => contaminated post-period
        s = df[(df.username == name) & (~df.ignore)]
        pre = s[(s.rel_week >= -ALIGN) & (s.rel_week <= -1)]
        post = s[(s.rel_week >= 0) & (s.rel_week <= ALIGN - 1)]
        pc, poc = pre["all"].mean(), post["all"].mean()
        if len(pre) < 3 or len(post) < 3 or pc < 1:   # need a real before & after
            continue
        rows.append((name, c, len(pre), len(post), pc, poc,
                     pre["lines"].mean(), post["lines"].mean()))
        print(f"{name:<22}{c.isoformat():>12}{len(pre):>5}{len(post):>6}{pc:>9.1f}{poc:>9.1f}"
              f"{(poc/pc-1)*100:>+6.0f}%")

    if rows:
        deltas = [b / a - 1 for *_, a, b, _, _ in rows]
        pre_pool = np.mean([a for *_, a, b, _, _ in rows])
        post_pool = np.mean([b for *_, a, b, _, _ in rows])
        prl = np.mean([l for *_, l, _ in rows]); pol = np.mean([l for *_, l in rows])
        print("-" * 79)
        print(f"{'AGGREGATE n=%d' % len(rows):<22}{'':>12}{'':>5}{'':>6}{pre_pool:>9.1f}{post_pool:>9.1f}"
              f"{(post_pool/pre_pool-1)*100:>+6.0f}%")
        print(f"  median per-engineer Δ commits/wk: {np.median(deltas)*100:+.0f}%   "
              f"| {sum(d>0 for d in deltas)}/{len(deltas)} engineers up   "
              f"| lines/wk {prl:.0f}→{pol:.0f} ({(pol/prl-1)*100:+.0f}%)")
    print(f"\nWrote tags into {OUT_CSV}\n      {OUT_IGNORE}")


if __name__ == "__main__":
    main()
