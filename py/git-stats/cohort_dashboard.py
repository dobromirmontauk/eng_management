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
    view = st.sidebar.radio("View", ["Per-engineer (by repo)", "Team total (by engineer)"])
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

    else:  # Team total (by engineer)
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


if __name__ == "__main__":
    main()
