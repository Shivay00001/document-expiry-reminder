#!/usr/bin/env python3
"""Document Expiry Reminder — 270 item #152.

Track documents (name, type, expiry date, owner) and bucket them
against a reference date (defaults to today):
expired (< 0 days left), expiring within 7 days, within 30 days,
within 90 days, or OK (> 90 days). Pure date arithmetic on the
user's own entries — no rule is invented. Days-left is
(expiry_date - reference_date).days; 0 means it expires today.
"""
import datetime

MAX_DOCS = 500
MAX_TEXT = 200
BUCKETS = ("expired", "within_7_days", "within_30_days",
           "within_90_days", "ok")


def _parse_date(value, field):
    if not isinstance(value, str):
        raise ValueError("%s must be a YYYY-MM-DD date string" % field)
    try:
        return datetime.date.fromisoformat(value.strip())
    except ValueError:
        raise ValueError("%s must be a valid YYYY-MM-DD date" % field)


def parse_inputs(payload):
    if not isinstance(payload, dict):
        raise ValueError("payload must be an object")
    docs = payload.get("documents")
    if not isinstance(docs, list):
        raise ValueError("documents must be a list")
    if len(docs) > MAX_DOCS:
        raise ValueError("at most %d documents" % MAX_DOCS)
    ref_raw = payload.get("reference_date")
    ref = _parse_date(ref_raw, "reference_date") if ref_raw else \
        datetime.date.today()
    parsed = []
    for i, d in enumerate(docs):
        if not isinstance(d, dict):
            raise ValueError("documents[%d] must be an object" % i)
        name = str(d.get("name", "")).strip()
        if not name:
            raise ValueError("documents[%d].name is required" % i)
        if len(name) > MAX_TEXT:
            raise ValueError("documents[%d].name is too long" % i)
        dtype = str(d.get("type", "")).strip() or "Other"
        owner = str(d.get("owner", "")).strip() or "—"
        if len(dtype) > MAX_TEXT or len(owner) > MAX_TEXT:
            raise ValueError("documents[%d].type/owner is too long" % i)
        expiry = _parse_date(d.get("expiry_date"),
                             "documents[%d].expiry_date" % i)
        parsed.append({"name": name, "type": dtype, "owner": owner,
                       "expiry_date": expiry})
    return {"documents": parsed, "reference_date": ref}


def _bucket(days_left):
    if days_left < 0:
        return "expired"
    if days_left <= 7:
        return "within_7_days"
    if days_left <= 30:
        return "within_30_days"
    if days_left <= 90:
        return "within_90_days"
    return "ok"


def build(inp):
    ref = inp["reference_date"]
    docs = []
    counts = {b: 0 for b in BUCKETS}
    for d in inp["documents"]:
        days_left = (d["expiry_date"] - ref).days
        bucket = _bucket(days_left)
        counts[bucket] += 1
        docs.append({
            "name": d["name"], "type": d["type"], "owner": d["owner"],
            "expiry_date": d["expiry_date"].isoformat(),
            "days_left": days_left, "bucket": bucket,
        })
    docs.sort(key=lambda x: x["days_left"])
    attention = [d for d in docs if d["bucket"] != "ok"]
    return {
        "title": "Document expiry — %d doc(s): %d expired, %d expiring "
                 "within 90 days" % (len(docs), counts["expired"],
                                     counts["within_7_days"]
                                     + counts["within_30_days"]
                                     + counts["within_90_days"]),
        "inputs": {"document_count": len(docs),
                   "reference_date": ref.isoformat()},
        "reference_date": ref.isoformat(),
        "counts": counts,
        "documents": docs,
        "needs_attention": attention,
        "breakdown": [
            "%s (%s, %s): expires %s — %s"
            % (d["name"], d["type"], d["owner"], d["expiry_date"],
               ("EXPIRED %d day(s) ago" % -d["days_left"])
               if d["days_left"] < 0 else
               ("expires today" if d["days_left"] == 0 else
                "%d day(s) left" % d["days_left"]))
            for d in docs
        ] or ["No documents tracked yet."],
        "footnotes": [
            "Reference date: %s (defaults to today)." % ref.isoformat(),
            "Buckets: expired, within 7 / 30 / 90 days, OK (> 90 days).",
            "Days-left = expiry date minus reference date; 0 = expires "
            "today. Renewal deadlines are your own — this tool only "
            "counts days.",
            "Documents are stored only on this machine (data/items.json).",
        ],
    }


def export_text(result, fmt):
    lines = []
    if fmt == "md":
        lines.append("# " + result["title"])
        lines.append("")
        lines.append("**Reference date:** %s" % result["reference_date"])
        lines.append("**Counts:** expired %d, within 7 days %d, within "
                     "30 days %d, within 90 days %d, OK %d"
                     % (result["counts"]["expired"],
                        result["counts"]["within_7_days"],
                        result["counts"]["within_30_days"],
                        result["counts"]["within_90_days"],
                        result["counts"]["ok"]))
        lines.append("")
        lines.append("## Documents")
        for b in result["breakdown"]:
            lines.append("- " + b)
        lines.append("")
        lines.append("## Notes")
        for f in result["footnotes"]:
            lines.append("- " + f)
    else:
        lines.append(result["title"])
        lines.append("Reference date: %s" % result["reference_date"])
        lines.append("")
        for b in result["breakdown"]:
            lines.append("- " + b)
        lines.append("")
        for f in result["footnotes"]:
            lines.append("- " + f)
    return "\n".join(lines) + "\n"
