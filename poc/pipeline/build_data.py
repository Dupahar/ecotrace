"""EcoTrace data pipeline: survey export (.xlsx or .csv) -> cleaned JSON + dashboard data file.

Standard library only (no openpyxl/pandas needed).

Usage:
    python pipeline/build_data.py "path/to/Untitled form (Responses).xlsx"

Outputs (relative to the poc/ folder):
    data/survey_clean.json   cleaned respondent records + summary statistics + data-quality flags
    dashboard/data.js        same payload, wrapped for the browser (window.ECOTRACE_DATA)
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path

POC_DIR = Path(__file__).resolve().parent.parent
TARGET_N = 250  # from synopsis.txt, section 5 ("N >= 250")
Z95 = 1.96

# Column key -> (substring that identifies the question header, is multi-select, pick limit or None)
COLUMNS = {
    "timestamp":   ("timestamp", False, None),
    "age":         ("age group", False, None),
    "owned":       ("own or use", True, None),
    "stored":      ("how many unused", False, None),
    "habits":      ("usually do with", True, None),
    "barrier":     ("biggest reason", False, None),
    "familiarity": ("how familiar", False, None),
    "motivators":  ("motivate you most", True, 2),
    "channel":     ("collection method", False, None),
    "distance":    ("how far", False, None),
    "willingness": ("free, authorised", False, None),
    "features":    ("features", True, 3),
    "pin":         ("pin code", False, None),
}

# Display order for ordinal questions. Only answers actually observed are shown;
# unseen answers are appended by frequency, so this never invents categories.
ORDINAL_ORDER = {
    "age": ["Under 18", "Below 18", "18–24", "25–34", "35–44", "45 and above", "45–54", "55 and above"],
    "stored": ["None", "1–2", "3–5", "6–10", "More than 10", "Not sure"],
    "familiarity": ["Very familiar", "Somewhat familiar", "Heard about it but know little", "Not familiar"],
    "distance": ["Within 1 km", "1–3 km", "3–5 km", "More than 5 km", "Prefer doorstep pickup"],
    "willingness": ["Definitely yes", "Probably yes", "Not sure", "Probably not", "Definitely not"],
}

QUESTION_LABELS = {
    "age": "Age group",
    "owned": "Electronics owned or used",
    "stored": "Unused / damaged devices stored at home",
    "habits": "What respondents usually do with old devices",
    "barrier": "Biggest reason for not disposing / recycling",
    "familiarity": "Familiarity with e-waste and its impact",
    "motivators": "What would motivate recycling (choose up to two)",
    "channel": "Preferred collection method",
    "distance": "Distance willing to travel",
    "willingness": "Would use a free, authorised local service",
    "features": "Most useful platform features (choose up to three)",
}


# ---------------------------------------------------------------- reading
def read_xlsx(path: Path) -> list[list[str]]:
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        shared: list[str] = []
        if "xl/sharedStrings.xml" in names:
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall(ns + "si"):
                shared.append("".join(t.text or "" for t in si.iter(ns + "t")))
        sheet = sorted(n for n in names if n.startswith("xl/worksheets/sheet"))[0]
        rows: list[list[str]] = []
        for r in ET.fromstring(z.read(sheet)).iter(ns + "row"):
            row: dict[int, str] = {}
            for c in r.findall(ns + "c"):
                ref = c.get("r", "")
                col = 0
                for ch in re.match(r"[A-Z]+", ref).group(0):
                    col = col * 26 + (ord(ch) - 64)
                v = c.find(ns + "v")
                val = v.text if v is not None and v.text is not None else ""
                t = c.get("t")
                if t == "s":
                    val = shared[int(val)]
                elif t == "inlineStr":
                    val = "".join(x.text or "" for x in c.iter(ns + "t"))
                row[col - 1] = val
            if row:
                width = max(row) + 1
                rows.append([row.get(i, "") for i in range(width)])
    return rows


def read_csv(path: Path) -> list[list[str]]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [row for row in csv.reader(f)]


# ---------------------------------------------------------------- cleaning
def map_headers(header: list[str]) -> dict[str, int]:
    mapping: dict[str, int] = {}
    for key, (needle, _, _) in COLUMNS.items():
        hits = [i for i, h in enumerate(header) if needle in h.strip().lower()]
        if not hits:
            raise SystemExit(f"Could not find the column for '{key}' (looked for '{needle}').")
        mapping[key] = hits[0]
    return mapping


def parse_timestamp(raw: str) -> str | None:
    raw = raw.strip()
    if not raw:
        return None
    try:  # Excel serial date (xlsx export)
        serial = float(raw)
        return (dt.datetime(1899, 12, 30) + dt.timedelta(days=serial)).isoformat(timespec="seconds")
    except ValueError:
        pass
    for fmt in ("%m/%d/%Y %H:%M:%S", "%d/%m/%Y %H:%M:%S", "%Y-%m-%d %H:%M:%S"):  # Google Forms CSV variants
        try:
            return dt.datetime.strptime(raw, fmt).isoformat(timespec="seconds")
        except ValueError:
            continue
    return raw  # keep original text; flagged below


def fix_swapped_serial_dates(body: list[list[str]], col: int, records: list[dict]) -> list[dict]:
    """Repair day/month swaps caused by opening a month/day/year export in a day/month/year locale.

    Symptom (seen in ewaste.xlsx, Dec 2026): dates with day <= 12 were converted to Excel serials with
    day and month swapped, while dates with day > 12 stayed as unparsed "MM/DD/YYYY" text.
    Repair only when that exact pattern is present: some text stamps are unambiguously month-first
    (second field > 12) AND every serial date has day <= 12 (so swapping always gives a valid date).
    Returns one entry per repaired row (stored in meta.timestamp_repairs for traceability).
    """
    raws = [(row[col] if col < len(row) else "").strip() for row in body]
    serial_idx = [i for i, r in enumerate(raws) if re.fullmatch(r"\d+(\.\d+)?", r)]
    month_first_text = any(
        (m := re.match(r"(\d{1,2})/(\d{1,2})/\d{4}", r)) and int(m.group(2)) > 12 for r in raws)
    repairs: list[dict] = []
    if not serial_idx or not month_first_text:
        return repairs
    parsed = {i: dt.datetime.fromisoformat(records[i]["timestamp"]) for i in serial_idx}
    if any(d.day > 12 for d in parsed.values()):
        return repairs  # pattern not consistent; leave untouched
    for i, d in parsed.items():
        if d.day == d.month:
            continue  # swap is a no-op
        fixed = d.replace(month=d.day, day=d.month)
        records[i]["timestamp"] = fixed.isoformat(timespec="seconds")
        repairs.append({"id": records[i]["id"], "raw": raws[i], "as_read": d.isoformat(timespec="seconds"),
                        "repaired": records[i]["timestamp"]})
    return repairs


def split_multi(raw: str) -> list[str]:
    return [p.strip() for p in raw.split(", ") if p.strip()]


def wilson(k: int, n: int) -> tuple[float, float]:
    """Wilson score 95% interval for a proportion k/n."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + Z95**2 / n
    centre = (p + Z95**2 / (2 * n)) / denom
    half = Z95 * math.sqrt(p * (1 - p) / n + Z95**2 / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def summarise(records: list[dict], key: str, multi: bool) -> dict:
    n = len(records)
    counts: Counter = Counter()
    answered = 0
    for r in records:
        vals = r[key] if multi else ([r[key]] if r[key] else [])
        if vals:
            answered += 1
        counts.update(vals)
    order = ORDINAL_ORDER.get(key)
    if order:
        cats = [c for c in order if c in counts] + [c for c, _ in counts.most_common() if c not in order]
    else:
        cats = [c for c, _ in counts.most_common()]
    rows = []
    for c in cats:
        lo, hi = wilson(counts[c], answered)
        rows.append({"label": c, "count": counts[c], "share": counts[c] / answered if answered else 0,
                     "ci_low": lo, "ci_high": hi})
    return {"key": key, "question": QUESTION_LABELS.get(key, key), "multi": multi,
            "ordinal": bool(order), "answered": answered, "n": n, "rows": rows}


def build(path: Path) -> dict:
    rows = read_csv(path) if path.suffix.lower() == ".csv" else read_xlsx(path)
    if len(rows) < 2:
        raise SystemExit("No responses found.")
    header, body = rows[0], [r for r in rows[1:] if any(c.strip() for c in r)]
    cols = map_headers(header)

    records, issues = [], []
    for idx, row in enumerate(body, start=1):
        get = lambda k: (row[cols[k]] if cols[k] < len(row) else "").strip()
        rec: dict = {"id": idx}
        for key, (_, multi, limit) in COLUMNS.items():
            raw = get(key)
            if key == "timestamp":
                rec[key] = parse_timestamp(raw)
            elif key == "pin":
                digits = re.sub(r"\.0+$", "", raw)  # xlsx stores PINs as floats, e.g. 180015.0
                rec[key] = digits
                if not re.fullmatch(r"\d{6}", digits):
                    issues.append({"id": idx, "field": key, "issue": f"PIN '{raw}' is not 6 digits"})
            elif multi:
                rec[key] = split_multi(raw)
                if limit and len(rec[key]) > limit:
                    issues.append({"id": idx, "field": key,
                                   "issue": f"{len(rec[key])} options chosen; question allows up to {limit}"})
            else:
                rec[key] = raw
            if key != "pin" and not raw:
                issues.append({"id": idx, "field": key, "issue": "missing answer"})
        records.append(rec)

    repairs = fix_swapped_serial_dates(body, cols["timestamp"], records)
    stamps = sorted(r["timestamp"] for r in records if r["timestamp"])
    summary = {k: summarise(records, k, multi) for k, (_, multi, _) in COLUMNS.items()
               if k not in ("timestamp", "pin")}
    pins = Counter(r["pin"] for r in records)

    return {
        "meta": {
            "source_file": path.name,
            "generated": dt.datetime.now().isoformat(timespec="seconds"),
            "n": len(records),
            "target_n": TARGET_N,
            "first_response": stamps[0] if stamps else None,
            "last_response": stamps[-1] if stamps else None,
            "ci_method": "Wilson score interval, 95% (z = 1.96)",
            "timestamp_repairs": repairs,
        },
        "records": records,
        "summary": summary,
        "pins": [{"pin": p, "count": c} for p, c in pins.most_common()],
        "quality": issues,
    }


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    src = Path(sys.argv[1]).resolve()
    payload = build(src)
    (POC_DIR / "data").mkdir(exist_ok=True)
    (POC_DIR / "data" / "survey_clean.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    (POC_DIR / "dashboard" / "data.js").write_text(
        "// Generated by pipeline/build_data.py — do not edit by hand.\n"
        "window.ECOTRACE_DATA = " + json.dumps(payload, ensure_ascii=False) + ";\n", encoding="utf-8")
    m = payload["meta"]
    print(f"Read {m['n']} responses ({m['first_response']} to {m['last_response']}) from {m['source_file']}")
    if m["timestamp_repairs"]:
        print(f"Timestamps repaired (day/month swap from export locale): {len(m['timestamp_repairs'])}")
    print(f"Data-quality flags: {len(payload['quality'])}")
    for q in payload["quality"]:
        print(f"  respondent {q['id']:>3} | {q['field']:<11} | {q['issue']}")
    print("Wrote data/survey_clean.json and dashboard/data.js")


if __name__ == "__main__":
    main()
