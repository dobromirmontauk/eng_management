"""
Download software engineering candidates at recruiter-screen+ stages.
Approach: query by stage_id (active + archived) with expand=applications,
filter to SW eng posting IDs and createdAt >= start_date in code,
sort by lastAdvancedAt descending, enrich with interviews + feedback.

Usage:
    python3 lever_download_all.py                        # last 6 months (default)
    python3 lever_download_all.py --start-date 2025-01-01
    python3 lever_download_all.py --no-date-filter       # all time
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import httpx

# ── Auth ───────────────────────────────────────────────────────────────────────
API_KEY = os.environ.get("LEVER_API_KEY")
if not API_KEY:
    env_file = Path(__file__).parent / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            if line.startswith("LEVER_API_KEY="):
                API_KEY = line.split("=", 1)[1].strip()
if not API_KEY:
    print("ERROR: LEVER_API_KEY not found"); sys.exit(1)

BASE_URL   = "https://api.lever.co/v1"
OUTPUT_DIR = Path(__file__).parent

# Software engineering posting IDs — sourced directly from review_eng.sh
SW_ENG_POSTING_IDS = [
    "a28b2c47-17dd-4e34-88a3-a31e0bc40902",
    "d7a3d123-e0ff-4563-bf4c-b336124ca0ee",
    "19a14c15-5e89-4fb2-be7a-5c1be01ba952",
    "f3176417-e303-4bff-a17c-59715534bd26",
    "da733114-d2b5-4abf-92e3-c034ce970a86",
    "f7f9e38b-c319-4c85-aac3-50e08d888ebd",
    "e1c61f69-a670-46cc-ac1c-1840dac4bc53",
    "65f070bd-9864-4053-b46c-f512e9b513bb",
    "254cf2cb-4013-44e4-b13e-cf0707f49ee3",
    "3621bdb7-757a-4402-8657-7e8c9237235b",
    "61092a1a-3e1b-4b70-8384-7abf807774e8",
    "f82e7b37-9e91-416e-97b6-64449ab28f48",
    "8063b092-4081-46db-8eee-df07f647b467",
    "48b78db5-49c6-4e2b-9cf2-e2282da615ae",
    "a2cd54bf-7a30-4ecb-ba62-755094100b27",
]
SW_ENG_POSTING_SET = set(SW_ENG_POSTING_IDS)

client = httpx.Client(base_url=BASE_URL, auth=(API_KEY, ""), timeout=60.0)


def rate_limited_get(endpoint, params=None, retries=3):
    for attempt in range(retries):
        r = client.get(endpoint, params=params)
        if r.status_code == 429:
            wait = int(r.headers.get("Retry-After", 10))
            print(f"  Rate limited, waiting {wait}s...")
            time.sleep(wait)
            continue
        r.raise_for_status()
        return r.json()
    raise Exception(f"Failed after {retries} retries: {endpoint}")


def get_all_pages(endpoint, params=None):
    params = params or {}
    items  = []
    offset = None
    while True:
        p = dict(params)
        if offset:
            p["offset"] = offset
        data = rate_limited_get(endpoint, params=p)
        items.extend(data.get("data", []))
        if data.get("hasNext"):
            offset = data.get("next")
        else:
            break
    return items


def is_sw_eng(opp):
    for app in opp.get("applications", []):
        if isinstance(app, dict) and app.get("posting") in SW_ENG_POSTING_SET:
            return True
    return False


def fetch_interviews(opp_id):
    try:
        return get_all_pages(f"/opportunities/{opp_id}/interviews")
    except Exception as e:
        print(f"    Warning: interviews for {opp_id}: {e}")
        return []


def fetch_feedback(opp_id):
    try:
        return get_all_pages(f"/opportunities/{opp_id}/feedback")
    except Exception as e:
        print(f"    Warning: feedback for {opp_id}: {e}")
        return []


def main():
    default_start = (datetime.now() - timedelta(days=182)).strftime("%Y-%m-%d")
    parser = argparse.ArgumentParser(description="Download SW eng recruiter-screen+ candidates")
    parser.add_argument("--start-date", default=default_start, metavar="YYYY-MM-DD",
                        help=f"Only include candidates created on or after this date (default: {default_start})")
    parser.add_argument("--no-date-filter", action="store_true",
                        help="Fetch all candidates regardless of createdAt")
    args = parser.parse_args()

    start_dt = None if args.no_date_filter else datetime.strptime(args.start_date, "%Y-%m-%d")
    date_label = "all time" if args.no_date_filter else f"since {args.start_date}"

    print("=" * 60)
    print(f"Lever: SW Eng Candidates — Recruiter Screen+ ({date_label})")
    print("=" * 60)

    # Step 1: Posting + stage metadata
    print("\n[1/5] Loading metadata...")
    all_postings = []
    for state in ["published", "closed", "internal", "draft"]:
        all_postings.extend(get_all_pages("/postings", params={"state": state}))
    posting_names = {p["id"]: p.get("text", p["id"]) for p in all_postings}

    stages_data = rate_limited_get("/stages")
    stages = {s["id"]: s["text"] for s in stages_data.get("data", [])}
    stages.update({
        "lead-new": "New lead", "lead-reached-out": "Reached out",
        "lead-responded": "Responded", "applicant-new": "New applicant",
        "offer": "Offer",
    })

    archive_data = rate_limited_get("/archive_reasons")
    archive_reasons = {r["id"]: r["text"] for r in archive_data.get("data", [])}
    print(f"  {len(all_postings)} postings, {len(stages)} stages, {len(archive_reasons)} archive reasons loaded")

    # Step 2 & 3: Fetch all candidates who reached recruiter screen or beyond.
    # Query by stage_id (both active + archived) — this correctly surfaces archived
    # candidates that posting_id filter silently drops. expand=applications gives us
    # the posting ID inline so we can filter to SW eng in code.
    PIPELINE_STAGES = {
        "12a60d91-1ce3-46d9-9a5d-fa403ee12aa5": "Recruiter Screen",
        "ec9dea12-d029-420b-836b-0ad5c633c4a1": "Phone Screen",
        "5c476846-962c-4bcc-b299-89a7a8f909be": "HM Screen",
        "eed7c7e4-eda1-4ea4-8ae9-7d3d2f21e7f5": "Assignment",
        "ba3541af-b2ac-4dd2-8433-660582e2924e": "On-site Interview",
        "e35ea840-3488-402f-9f86-e062ec0a5632": "Abhinai Stage",
        "65e31017-f862-489f-9c74-7e6f5d95d757": "Reference Check",
        "offer":                                 "Offer",
    }
    print("\n[2/5] Fetching candidates at recruiter screen+ (active + archived, all stages)...")
    all_stage_opps = {}
    for stage_id, stage_name in PIPELINE_STAGES.items():
        for archived_val in ["false", "true"]:
            opps = get_all_pages("/opportunities", params={
                "limit": 100,
                "stage_id": stage_id,
                "archived": archived_val,
                "expand": "applications",
            })
            for opp in opps:
                all_stage_opps[opp["id"]] = opp
            label = "active" if archived_val == "false" else "archived"
            print(f"  {stage_name} ({label}): {len(opps)}")
    print(f"  Total unique candidates at recruiter screen+: {len(all_stage_opps)}")

    # Step 3: Filter to SW eng postings
    print("\n[3/5] Filtering to SW eng postings...")
    sw_eng_opps = [opp for opp in all_stage_opps.values() if is_sw_eng(opp)]
    print(f"  SW eng candidates at recruiter screen+: {len(sw_eng_opps)}")

    # Step 4: Filter by createdAt window, then sort
    print("\n[4/5] Selecting candidates...")
    if start_dt:
        start_ms = int(start_dt.timestamp() * 1000)
        sw_eng_opps = [opp for opp in sw_eng_opps if (opp.get("createdAt") or 0) >= start_ms]
        print(f"  {len(sw_eng_opps)} SW eng candidates created since {args.start_date}")
    sorted_opps = sorted(sw_eng_opps, key=lambda x: -(x.get("lastAdvancedAt") or 0))
    top_n = sorted_opps  # take all that match the window
    print(f"  Downloading all {len(top_n)} matching candidates")

    for i, opp in enumerate(top_n):
        last_adv = datetime.fromtimestamp(opp["lastAdvancedAt"] / 1000).strftime("%Y-%m-%d") \
                   if opp.get("lastAdvancedAt") else "N/A"
        arch     = opp.get("archived")
        reason   = archive_reasons.get(arch.get("reason", ""), "Archived") if arch else "Active"
        stage_nm = stages.get(opp.get("stage", ""), opp.get("stage", "?"))
        print(f"  [{i+1:3d}] {opp['name'][:30]:30} | {last_adv} | {stage_nm[:22]:22} | {reason[:20]}")

    # Step 5: Enrich with interviews + feedback
    print(f"\n[5/5] Fetching interviews & feedback for {len(top_n)} candidates...")
    enriched = []
    for i, opp in enumerate(top_n):
        name   = opp.get("name", "Unknown").strip()
        opp_id = opp["id"]
        print(f"  [{i+1}/{len(top_n)}] {name} ({opp_id[:8]}...)")
        enriched.append({
            "opportunity": opp,
            "interviews":  fetch_interviews(opp_id),
            "feedback":    fetch_feedback(opp_id),
        })

    # Save
    print("\n--- Saving ---")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output = {
        "downloaded_at":             datetime.now().isoformat(),
        "version":                   "v2",
        "mode":                      "all_stages",
        "start_date":                args.start_date if not args.no_date_filter else None,
        "sw_eng_posting_ids":        SW_ENG_POSTING_IDS,
        "stages":                    stages,
        "archive_reasons":           archive_reasons,
        "posting_names":             posting_names,
        "total_sw_eng_candidates":   len(sw_eng_opps),
        "candidates":                enriched,
    }
    ts_path     = OUTPUT_DIR / f"all_candidates_{timestamp}.json"
    latest_path = OUTPUT_DIR / "all_candidates_latest.json"
    ts_path.write_text(json.dumps(output, indent=2))
    latest_path.write_text(json.dumps(output, indent=2))
    print(f"\n✓ Saved {len(enriched)} candidates to:")
    print(f"  {ts_path}")
    print(f"  {latest_path}  (latest)")

    # Summary
    active_count   = sum(1 for c in enriched if not c["opportunity"].get("archived"))
    archived_count = len(enriched) - active_count
    stage_counts   = {}
    for c in enriched:
        s = stages.get(c["opportunity"].get("stage", "?"), c["opportunity"].get("stage", "?"))
        stage_counts[s] = stage_counts.get(s, 0) + 1
    outcome_counts = {}
    for c in enriched:
        arch   = c["opportunity"].get("archived")
        reason = archive_reasons.get(arch.get("reason", ""), "Archived") if arch else "Still Active"
        outcome_counts[reason] = outcome_counts.get(reason, 0) + 1

    print(f"\n=== Summary ===")
    print(f"  Total SW eng candidates at recruiter screen+ ({date_label}): {len(sw_eng_opps)}")
    print(f"  Downloaded: {len(enriched)}")
    print(f"  Active: {active_count} | Archived: {archived_count}")
    print(f"  Current stages: {dict(sorted(stage_counts.items(), key=lambda x: -x[1]))}")
    print(f"  Outcomes:")
    for reason, count in sorted(outcome_counts.items(), key=lambda x: -x[1]):
        print(f"    {reason}: {count}")


if __name__ == "__main__":
    main()
