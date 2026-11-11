#!/usr/bin/env python3
"""Sim tests for document-expiry-reminder (no server, no LLM).

Run: python3 test_sim.py
Reference date 2026-11-11: expiry 2026-11-20 -> 9 days (30-day
bucket); 2026-10-01 -> -41 days (expired); 2026-11-11 -> 0 days
(today, 7-day bucket); 2027-06-01 -> OK.
"""
import sys

import expiry_engine

PASSED = 0
FAILED = []


def check(name, cond, extra=""):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append("%s %s" % (name, extra))


def sample():
    return {"documents": [
        {"name": "Shop Licence", "type": "Licence",
         "expiry_date": "2026-11-20", "owner": "Shivay"},
        {"name": "FSSAI", "type": "Licence",
         "expiry_date": "2026-10-01", "owner": "Shivay"},
        {"name": "Fire NOC", "type": "Certificate",
         "expiry_date": "2026-11-11", "owner": "Shivay"},
        {"name": "Insurance", "type": "Policy",
         "expiry_date": "2027-06-01", "owner": "Shivay"},
    ], "reference_date": "2026-11-11"}


def main():
    r = expiry_engine.build(expiry_engine.parse_inputs(sample()))
    by_name = {d["name"]: d for d in r["documents"]}
    check("9 days left", by_name["Shop Licence"]["days_left"] == 9)
    check("9 days -> 30-day bucket",
          by_name["Shop Licence"]["bucket"] == "within_30_days")
    check("expired -41", by_name["FSSAI"]["days_left"] == -41)
    check("expired bucket", by_name["FSSAI"]["bucket"] == "expired")
    check("today 0 days", by_name["Fire NOC"]["days_left"] == 0)
    check("today -> 7-day bucket",
          by_name["Fire NOC"]["bucket"] == "within_7_days")
    check("OK bucket", by_name["Insurance"]["bucket"] == "ok")
    check("counts", r["counts"] == {"expired": 1, "within_7_days": 1,
                                    "within_30_days": 1,
                                    "within_90_days": 0, "ok": 1},
          str(r["counts"]))
    check("attention 3 docs", len(r["needs_attention"]) == 3)
    check("sorted by days_left",
          [d["name"] for d in r["documents"]] ==
          ["FSSAI", "Fire NOC", "Shop Licence", "Insurance"])
    # 7-day boundary: exactly 7 days -> within_7_days; 8 -> 30
    p = {"documents": [
        {"name": "A", "type": "T", "expiry_date": "2026-11-18",
         "owner": "X"},
        {"name": "B", "type": "T", "expiry_date": "2026-11-19",
         "owner": "X"},
    ], "reference_date": "2026-11-11"}
    r = expiry_engine.build(expiry_engine.parse_inputs(p))
    by_name = {d["name"]: d for d in r["documents"]}
    check("7 days -> 7-day bucket",
          by_name["A"]["bucket"] == "within_7_days")
    check("8 days -> 30-day bucket",
          by_name["B"]["bucket"] == "within_30_days")
    # 90-day boundary: 90 -> within_90_days; 91 -> ok
    p = {"documents": [
        {"name": "A", "type": "T", "expiry_date": "2027-02-09",
         "owner": "X"},
        {"name": "B", "type": "T", "expiry_date": "2027-02-10",
         "owner": "X"},
    ], "reference_date": "2026-11-11"}
    r = expiry_engine.build(expiry_engine.parse_inputs(p))
    by_name = {d["name"]: d for d in r["documents"]}
    check("90 days -> 90-day bucket",
          by_name["A"]["bucket"] == "within_90_days")
    check("91 days -> ok", by_name["B"]["bucket"] == "ok")
    # empty list
    r = expiry_engine.build(expiry_engine.parse_inputs(
        {"documents": [], "reference_date": "2026-11-11"}))
    check("empty ok", r["documents"] == [] and r["counts"]["expired"] == 0)
    # validation
    for bad, why in [
            ({"documents": [{"name": "", "type": "T",
                             "expiry_date": "2026-11-20"}]}, "empty name"),
            ({"documents": [{"name": "A", "type": "T",
                             "expiry_date": "20-11-2026"}]}, "bad date"),
            ({"documents": "nope"}, "docs not list"),
            ("not a dict", "non-dict payload"),
    ]:
        try:
            expiry_engine.parse_inputs(bad)
            check("reject: " + why, False, "no ValueError")
        except ValueError:
            check("reject: " + why, True)
    # export renders
    r = expiry_engine.build(expiry_engine.parse_inputs(sample()))
    md = expiry_engine.export_text(r, "md")
    check("export md has FSSAI", "FSSAI" in md and "EXPIRED" in md, md[:200])
    txt = expiry_engine.export_text(r, "txt")
    check("export txt has Insurance", "Insurance" in txt)
    print("%d passed, %d failed" % (PASSED, len(FAILED)))
    for f in FAILED:
        print("FAIL:", f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
