"""Project 1, part C: reference solution."""
import csv
import json


def parse_log(path):
    rows = []
    bad = 0
    with open(path, newline="") as f:
        for rec in csv.DictReader(f):
            try:
                rows.append({
                    "time": float(rec["time"]),
                    "distance": float(rec["distance"]),
                    "battery": float(rec["battery"]),
                })
            except (TypeError, ValueError, KeyError):
                bad += 1
    return rows, bad


def write_report(rows, bad_count, path):
    if len(rows) >= 2:
        duration = rows[-1]["time"] - rows[0]["time"]
        used = rows[0]["battery"] - rows[-1]["battery"]
    else:
        duration = 0.0
        used = 0.0
    closest = min(r["distance"] for r in rows) if rows else None
    report = {
        "rows": len(rows),
        "bad_rows": bad_count,
        "duration_s": round(duration, 3),
        "closest_m": round(closest, 3) if closest is not None else None,
        "battery_used": round(used, 3),
    }
    with open(path, "w") as f:
        json.dump(report, f, indent=2)
    return report
