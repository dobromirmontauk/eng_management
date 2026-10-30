#!/usr/bin/env python3
"""
Streamlit dashboard for the AI-adoption cohort study.

Two views:
  1. Per-engineer — weekly commits stacked by repo (see where each person's effort goes).
  2. Team total  — weekly commits stacked by engineer (see the whole-team trend).

Metric toggle:
  main  = default-branch commits ≈ merged PRs (shipped work)
  all   = commits on every branch = total effort created
  wip   = all − main = work created but not yet shipped

Data comes from results/cohort_weekly_by_repo.csv (built by cohort_analysis.py).
Run:  ./venv/bin/streamlit run cohort_dashboard.py
"""

import os
import datetime as dt

import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from cohort_analysis import PEOPLE, BASELINE, classify, trim_active

_RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
DATA = os.path.join(_RES, "cohort_weekly_by_repo.csv")
PEOPLE_META = os.path.join(_RES, "cohort_people.csv")
ORDER = [p["name"] for p in PEOPLE]
PALETTE = px.colors.qualitative.Dark24 + px.colors.qualitative.Light24 + px.colors.qualitative.Alphabet


@st.cache_data
def load():
    df = pd.read_csv(DATA, parse_dates=["week"])
    df["wip"] = df["all"] - df["main"]
    return df


@st.cache_data
def load_people():
    return pd.read_csv(PEOPLE_META)


@st.cache_data
def load_summary():
    """Tagged per-week summary (has rel_week / phase / ignore) for the event-study view."""
    s = pd.read_csv(os.path.join(_RES, "cohort_weekly.csv"))
    s["wip"] = s["all"] - s["main"]
    s["rel_week"] = pd.to_numeric(s.get("rel_week"), errors="coerce")
    if "ignore" in s:
        s["ignore"] = s["ignore"].astype(str).str.strip().str.lower().isin(["true", "1"])
    else:
        s["ignore"] = False
    return s


ALIGN = 8


@st.cache_data
def load_ignore():
    p = os.path.join(_RES, "cohort_ignore_weeks.csv")
    if not os.path.exists(p):
        return set()
    g = pd.read_csv(p, parse_dates=["week"])
    return set(zip(g.username, g.week))


def weekly_totals(df_person, metric, weeks):
    """Ordered list of weekly metric totals for one person (for step detection)."""
    s = df_person.groupby("week")[metric].sum()
    return [float(s.get(w, 0)) for w in weeks]


def step_marker(fig, weeks, vals, row, col, drop=()):
    # drop ignored (vacation/low) weeks so they don't distort the changepoint
    pairs = [(w, v) for w, v in zip(weeks, vals) if w not in drop]
    if not pairs:
        return None
    wk = [w for w, _ in pairs]; vv = [v for _, v in pairs]
    nz = [i for i, v in enumerate(vv) if v > 0]
    if not nz:
        return None
    cl = classify(vv[nz[0]:nz[-1] + 1])
    if cl.get("kind") == "jump":
        cp = wk[nz[0] + cl["cp_index"]]
        fig.add_vline(x=cp, line=dict(color="black", dash="dash"), row=row, col=col)
        return cp
    return None


def main():
    st.set_page_config(page_title="AI Cohort — commit trends", layout="wide")
    df = load()
    meta = load_people()
    ignset = load_ignore()
    weeks = sorted(df["week"].unique())

    # Robust boolean parse (CSV may carry "True"/"False" strings) + tolerate name mismatches.
    inc_mask = meta["default_include"].astype(str).str.strip().str.lower().isin(["true", "1"])
    included = set(meta.loc[inc_mask, "username"])
    default_people = [n for n in ORDER if n in included]
    excluded = meta.loc[~inc_mask, ["username", "first_commit", "last_commit", "reason"]]

    st.sidebar.header("Controls")
    view = st.sidebar.radio("View", ["Per-engineer (by repo)", "Team total (by engineer)",
                                     "AI event study (±8wk, by engineer)"])
    METRIC_OPTS = {
        "all — total commits (effort)": "all",
        "main — default-branch (≈ merged PRs)": "main",
        "wip — non-default (created, unshipped)": "wip",
        "ai — Claude-authored commits": "ai",
        "lines — lines changed (commit size)": "lines",
    }
    metric = METRIC_OPTS[st.sidebar.radio("Metric", list(METRIC_OPTS))]
    is_lines = metric == "lines"
    incl_all = st.sidebar.checkbox("Include filtered-out engineers", False)
    base = ORDER if incl_all else default_people
    people = st.sidebar.multiselect("Engineers", ORDER, default=base)
    with st.sidebar.expander(f"⚠️ {len(excluded)} excluded by default (not around in Oct / on leave / inactive)"):
        st.dataframe(excluded, hide_index=True, use_container_width=True)
    show_baseline = st.sidebar.checkbox("Shade Oct–Dec baseline", True)
    show_steps = st.sidebar.checkbox("Mark detected step (jumps)", True)
    show_ignore = st.sidebar.checkbox("Mark vacation/low weeks (✕) & exclude from step", True)
    df = df[df["username"].isin(people)]

    unit = "lines/wk" if is_lines else "commits/wk"
    st.title("AI-adoption cohort — weekly output")
    st.caption(f"Metric: **{metric}** ({unit})  •  window {weeks[0].date()} → {weeks[-1].date()}  "
               f"•  gray band = Oct–Dec baseline  •  **ai** = Co-Authored-By: Claude commits")

    if view.startswith("Per-engineer"):
        topn = st.sidebar.slider("Top repos per engineer (rest → Other)", 3, 15, 8)
        cap_default = 8000 if is_lines else 150
        cap_step = 1000 if is_lines else 10
        ycap = st.sidebar.number_input(f"Y-axis cap ({metric}/wk)", cap_step, 2_000_000,
                                       cap_default, step=cap_step)

        # consistent repo colors across panels
        sel = [p for p in ORDER if p in people]
        person_top = {}
        for name in sel:
            tot = (df[df.username == name].groupby("repo")[metric].sum()
                   .sort_values(ascending=False))
            person_top[name] = list(tot[tot > 0].head(topn).index)
        all_repos = sorted({r for tops in person_top.values() for r in tops})
        color = {r: PALETTE[i % len(PALETTE)] for i, r in enumerate(all_repos)}
        color["Other"] = "#cfcfcf"

        rows = (len(sel) + 1) // 2 or 1
        fig = make_subplots(rows=rows, cols=2, subplot_titles=sel,
                            vertical_spacing=0.05, horizontal_spacing=0.06)
        legend_shown, over = set(), []
        for i, name in enumerate(sel):
            r, c = i // 2 + 1, i % 2 + 1
            dp = df[df.username == name]
            tops = person_top[name]
            pivot = dp.pivot_table(index="week", columns="repo", values=metric,
                                   aggfunc="sum", fill_value=0).reindex(weeks, fill_value=0)
            for repo in tops:
                fig.add_trace(go.Bar(x=weeks, y=pivot.get(repo, pd.Series(0, index=weeks)),
                                     name=repo, legendgroup=repo, marker_color=color[repo],
                                     showlegend=repo not in legend_shown,
                                     hovertemplate=f"{repo}<br>%{{x|%Y-%m-%d}}: %{{y}}<extra></extra>"),
                              row=r, col=c)
                legend_shown.add(repo)
            other = pivot.drop(columns=[t for t in tops if t in pivot.columns]).sum(axis=1)
            if other.any():
                fig.add_trace(go.Bar(x=weeks, y=other, name="Other", legendgroup="Other",
                                     marker_color=color["Other"], showlegend="Other" not in legend_shown,
                                     hovertemplate="Other<br>%{x|%Y-%m-%d}: %{y}<extra></extra>"),
                              row=r, col=c)
                legend_shown.add("Other")
            totals = pivot.sum(axis=1).tolist()
            if max(totals, default=0) > ycap:
                over.append(f"{name} (peak {int(max(totals))})")
            ig = {w for w in weeks if (name, w) in ignset} if show_ignore else set()
            if show_steps:
                step_marker(fig, weeks, totals, r, c, drop=ig)
            if ig:  # mark vacation/low weeks with a grey ✕ near the bottom
                fig.add_trace(go.Scatter(
                    x=sorted(ig), y=[ycap * 0.04] * len(ig), mode="markers",
                    marker=dict(symbol="x", size=6, color="#888"),
                    showlegend=False, hovertemplate="ignored (vacation/low)<extra></extra>"),
                    row=r, col=c)
            if show_baseline:
                fig.add_vrect(x0=BASELINE[0], x1=BASELINE[1], fillcolor="gray",
                              opacity=0.10, line_width=0, row=r, col=c)
        fig.update_yaxes(range=[0, ycap])
        fig.update_layout(height=300 * rows, barmode="stack",
                          legend=dict(title="repo", font=dict(size=9)), margin=dict(t=40))
        st.plotly_chart(fig, use_container_width=True)
        if over:
            st.caption(f"⚠️ Bars clipped at {ycap}/wk for: {', '.join(over)} (data retains true values).")

    elif view.startswith("Team total"):
        sel = [p for p in ORDER if p in people]
        color = {name: PALETTE[i % len(PALETTE)] for i, name in enumerate(ORDER)}
        fig = go.Figure()
        team = np.zeros(len(weeks))
        for name in sel:
            pivot = (df[df.username == name].groupby("week")[metric].sum()
                     .reindex(weeks, fill_value=0))
            team += pivot.values
            fig.add_trace(go.Bar(x=weeks, y=pivot.values, name=name, marker_color=color[name],
                                 hovertemplate=f"{name}<br>%{{x|%Y-%m-%d}}: %{{y}}<extra></extra>"))
        if show_steps:
            step_marker(fig, weeks, team.tolist(), None, None)
        if show_baseline:
            fig.add_vrect(x0=BASELINE[0], x1=BASELINE[1], fillcolor="gray", opacity=0.10, line_width=0)
        fig.update_layout(height=600, barmode="stack", legend=dict(title="engineer"),
                          yaxis_title=f"{metric} {unit}", margin=dict(t=30))
        st.plotly_chart(fig, use_container_width=True)
        st.caption(f"Team peak: {int(team.max())} {metric} commits in one week.")

    else:  # AI event study — aligned to each engineer's own adoption week (rel_week 0)
        s = load_summary()
        s = s[s.username.isin(people) & s.rel_week.notna()]
        if show_ignore:
            s = s[~s.ignore]
        s = s[(s.rel_week >= -ALIGN) & (s.rel_week <= ALIGN)]
        adopters = [n for n in ORDER if n in set(s.username)]
        if not adopters:
            st.warning("No adopters (Claude-authored commits) among the selected engineers.")
        else:
            # Pre-window fixed at 8 (everyone has full history); post-window adjustable —
            # slide it out as recent adopters accrue more post-adoption weeks.
            PRE = ALIGN
            post = st.sidebar.slider("Weeks after adoption (post-window)", 1, ALIGN, 4,
                                     help="Pre-window fixed at 8. Larger post = fewer engineers "
                                          "qualify (recent adopters lack data that far out).")
            rel = list(range(-PRE, post))            # -8 .. post-1
            s = s[s.rel_week.isin(rel)]
            cov = s.groupby("rel_week").username.nunique()
            color = {name: PALETTE[i % len(PALETTE)] for i, name in enumerate(ORDER)}

            fig = go.Figure()
            for name in adopters:
                ser = (s[s.username == name].groupby("rel_week")[metric].sum()
                       .reindex(rel, fill_value=0))
                fig.add_trace(go.Bar(x=rel, y=ser.values, name=name, marker_color=color[name],
                                     hovertemplate=f"{name}<br>rel wk %{{x}}: %{{y}}<extra></extra>"))
            fig.add_vline(x=-0.5, line=dict(color="black", dash="dash"))
            fig.update_layout(
                height=600, barmode="stack", legend=dict(title="engineer"),
                xaxis=dict(title="weeks relative to each engineer's 1st Claude commit (0 = adoption)",
                           tickmode="array", tickvals=rel,
                           ticktext=[f"{r}<br>n={int(cov.get(r, 0))}" for r in rel]),
                yaxis_title=f"{metric} {unit} (summed across aligned engineers)", margin=dict(t=30))
            st.plotly_chart(fig, use_container_width=True)

            # Balanced per-engineer before/after: each engineer's own mean over available
            # weeks, then aggregated across engineers (robust to panel imbalance).
            need_post = max(3, round(0.75 * post))
            pre_m, post_m, deltas = [], [], []
            for name in adopters:
                sn = s[s.username == name]
                p = sn[(sn.rel_week >= -PRE) & (sn.rel_week <= -1)][metric]
                q = sn[(sn.rel_week >= 0) & (sn.rel_week <= post - 1)][metric]
                if len(p) >= 3 and len(q) >= need_post and p.mean() >= 1:
                    pre_m.append(p.mean()); post_m.append(q.mean()); deltas.append(q.mean() / p.mean() - 1)
            if deltas:
                med = np.median(deltas) * 100
                mean_d = (np.mean(post_m) / np.mean(pre_m) - 1) * 100
                st.caption(
                    f"**−8 / +{post} weeks · n={len(deltas)} engineers · "
                    f"median per-engineer Δ {metric}/wk = {med:+.0f}%** "
                    f"({sum(d > 0 for d in deltas)}/{len(deltas)} up; mean {mean_d:+.0f}%).  "
                    f"`n=` under each bar is engineers with data that week. Vacation/low weeks "
                    f"{'excluded' if show_ignore else 'included'}.")
            else:
                st.caption("Not enough engineers have a full before & after at this window.")


if __name__ == "__main__":
    main()
