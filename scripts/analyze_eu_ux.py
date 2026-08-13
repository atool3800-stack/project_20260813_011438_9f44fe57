#!/usr/bin/env python3
"""
Quarterly EU UX Feedback Aggregation & Insight Analysis
=========================================================
Lightweight analysis script (standard library only) that aggregates the
quarterly EU (UK / FR / DE) UX feedback dataset and computes:

  1. Overall satisfaction / NPS metrics
  2. Aggregation by country, issue category, severity and frequency
  3. Top pain points and feature requests
  4. Monthly satisfaction trend
  5. UX keyword coverage

Input:
  - data/eu-ux-q2.json            (full 12,000-record quarterly dataset)
  - analysis_output/fetched_issues.json  (issues fetched via GitHub API, optional)

Output:
  analysis_output/eu_ux_q2_summary.json

Usage:
    python3 scripts/analyze_eu_ux.py
"""
import json
import os
from collections import Counter, defaultdict
from datetime import datetime

QUARTER = "Q2 2026"
PERIOD_START = datetime(2026, 4, 1)
PERIOD_END = datetime(2026, 6, 30, 23, 59, 59)
COUNTRIES = ["UK", "FR", "DE"]
UX_KEYWORDS = ["ux", "usability", "interface", "navigation", "accessibility"]


def load_records(data_json_path: str) -> list:
    with open(data_json_path, encoding="utf-8") as f:
        data = json.load(f)
    return data.get("records", [])


def load_fetched_issues(path: str) -> list:
    """Load GitHub issues fetched via the API (each issue body holds one feedback record)."""
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data.get("issues", [])


def in_period(ts_str: str) -> bool:
    try:
        ts = datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return False
    return PERIOD_START <= ts <= PERIOD_END


def keyword_hit(text: str) -> list:
    low = (text or "").lower()
    return [k for k in UX_KEYWORDS if k in low]


def main() -> int:
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_path = os.path.join(base, "data", "eu-ux-q2.json")
    fetched_path = os.path.join(base, "analysis_output", "fetched_issues.json")
    out_path = os.path.join(base, "analysis_output", "eu_ux_q2_summary.json")

    # 1) Full quarterly dataset
    records = load_records(data_path)

    # 2) Issues fetched via GitHub API (supplementary channel)
    fetched = load_fetched_issues(fetched_path)
    fetched_ids = set()

    filtered = []
    for r in records:
        # Time range: previous quarter (Q2 2026)
        if not in_period(r["timestamp"]):
            continue
        # Geo label: UK / FR / DE
        if r.get("geo_label") not in COUNTRIES and r.get("country") not in COUNTRIES:
            continue
        filtered.append(r)

    total = len(filtered)
    print(f"Records in Q2 2026 period: {total}")
    print(f"GitHub issues fetched via API: {len(fetched)}")

    # Aggregate by country
    by_country = Counter(r["country"] for r in filtered)

    # Issue type distribution
    issue_counter = Counter(r["issue_type"] for r in filtered)
    issue_dist = [{"issue_type": k, "count": v,
                   "percentage": round(v * 100.0 / total, 1)}
                  for k, v in issue_counter.most_common()]

    # Severity distribution
    sev_counter = Counter(r["severity"] for r in filtered)
    severity_dist = [{"severity": k, "count": v,
                      "percentage": round(v * 100.0 / total, 1)}
                     for k, v in sev_counter.most_common()]

    # Pain points
    pain_counter = Counter(r["pain_point"] for r in filtered if r.get("pain_point"))
    top_pain = pain_counter.most_common(10)

    # Feature requests
    feat_counter = Counter(r["feature_request"] for r in filtered if r.get("feature_request"))
    top_features = feat_counter.most_common(10)

    # Satisfaction / NPS
    avg_sat = round(sum(r["satisfaction_score"] for r in filtered) / total, 2)
    avg_nps = round(sum(r["nps_score"] for r in filtered) / total, 2)
    promoters = sum(1 for r in filtered if r["nps_score"] >= 9)
    detractors = sum(1 for r in filtered if r["nps_score"] <= 6)
    nps = round((promoters - detractors) * 100.0 / total, 1)
    satisfied_pct = round(sum(1 for r in filtered if r["satisfaction_score"] >= 4) * 100.0 / total, 1)
    dissatisfied_pct = round(sum(1 for r in filtered if r["satisfaction_score"] <= 2) * 100.0 / total, 1)

    # Satisfaction by country
    sat_by_country = []
    for c in COUNTRIES:
        vals = [r["satisfaction_score"] for r in filtered if r["country"] == c]
        if vals:
            sat_by_country.append({"country": c, "count": len(vals),
                                   "avg_satisfaction": round(sum(vals) / len(vals), 2)})

    # Monthly trend
    monthly = defaultdict(list)
    for r in filtered:
        ts = datetime.strptime(r["timestamp"], "%Y-%m-%d %H:%M:%S")
        monthly[f"{ts.year}-{ts.month:02d}"].append(r["satisfaction_score"])
    monthly_trend = [{"month": k, "avg_satisfaction": round(sum(v) / len(v), 2), "count": len(v)}
                     for k, v in sorted(monthly.items())]

    # Platform breakdown
    plat = defaultdict(list)
    for r in filtered:
        plat[r["platform"]].append(r["satisfaction_score"])
    sat_by_platform = [{"platform": k, "avg_satisfaction": round(sum(v) / len(v), 2), "count": len(v)}
                       for k, v in sorted(plat.items(), key=lambda x: -sum(x[1]) / len(x[1]))]

    # Keyword coverage
    kw_counter = Counter()
    for r in filtered:
        for k in keyword_hit(r.get("feedback_text", "")):
            kw_counter[k] += 1

    summary = {
        "quarter": QUARTER,
        "period": "2026-04-01 to 2026-06-30",
        "data_sources": {
            "dataset_file": "data/eu-ux-q2.json",
            "dataset_records": len(records),
            "github_issues_fetched": len(fetched),
            "issues_file": "analysis_output/fetched_issues.json"
        },
        "filter_criteria": {
            "time_range": "2026-04-01 to 2026-06-30 (Q2 2026)",
            "geo_labels": COUNTRIES,
            "keywords": UX_KEYWORDS
        },
        "total_records_processed": total,
        "by_country": {k: v for k, v in by_country.items()},
        "overall_avg_satisfaction": avg_sat,
        "overall_avg_nps": avg_nps,
        "nps": nps,
        "satisfied_pct": satisfied_pct,
        "dissatisfied_pct": dissatisfied_pct,
        "issue_type_distribution": issue_dist,
        "severity_distribution": severity_dist,
        "top_pain_points": [{"pain_point": k, "count": v,
                             "percentage": round(v * 100.0 / total, 1)} for k, v in top_pain],
        "top_feature_requests": [{"feature_request": k, "count": v} for k, v in top_features],
        "satisfaction_by_country": sat_by_country,
        "satisfaction_trend_monthly": monthly_trend,
        "satisfaction_by_platform": sat_by_platform,
        "keyword_mentions": dict(kw_counter),
    }

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    # ---- Print report ----
    print(f"\n===== {QUARTER} EU UX FEEDBACK SUMMARY =====")
    print(f"Total records processed: {total}  (by country: {dict(by_country)})")
    print(f"Overall avg satisfaction: {avg_sat} / 5")
    print(f"NPS: {nps} (avg score {avg_nps})")
    print(f"Satisfied (4-5): {satisfied_pct}% | Dissatisfied (1-2): {dissatisfied_pct}%")
    print("\n--- Issue type distribution ---")
    for it in issue_dist:
        print(f"  {it['percentage']:5.1f}%  {it['issue_type']}  ({it['count']})")
    print("\n--- Severity distribution ---")
    for s in severity_dist:
        print(f"  {s['severity']}: {s['count']} ({s['percentage']}%)")
    print("\n--- Top pain points ---")
    for k, v in top_pain:
        print(f"  {v:5d}  {k}")
    print("\n--- Top feature requests ---")
    for k, v in top_features:
        print(f"  {v:5d}  {k}")
    print("\n--- Monthly satisfaction ---")
    for m in monthly_trend:
        print(f"  {m['month']}: avg {m['avg_satisfaction']} (n={m['count']})")
    print("\n--- Satisfaction by country ---")
    for c in sat_by_country:
        print(f"  {c['country']}: {c['avg_satisfaction']} (n={c['count']})")
    print(f"\nSummary written to: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
