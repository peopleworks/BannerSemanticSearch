#!/usr/bin/env python3
"""
Argos catalog ingest - turn argos_tool's per-report JSONs into one rollup.

The sibling project ../../argos_tool/ parses .argosexport bundles and emits
one JSON per DataBlock in ArgosDoc/ai_data/. Each carries the report name,
the SQL it runs, and a `matched_tables` list of Banner objects it touches.

This script walks that directory and emits ONE rollup at:

    data/argos_catalog.json

with three sections:

  * reports         - lightweight per-report metadata (name, sub-reports,
                      Banner tables touched). The SQL itself is not copied -
                      that would balloon the file. Look it up in argos_tool
                      when needed.
  * table_frequency - {table_name: [report_names...]} - the *evidence* that
                      drives Track F0 and the dimension priority of Track G.
  * domain_summary  - {domain: count_of_reports} for the F0 pie chart.

Re-run any time the Argos export changes. Build articles read this rollup;
none of them touches ArgosDoc/ directly. That keeps the wiki buildable on
machines that don't have the Argos export.

    python src/argos_ingest.py
    python src/argos_ingest.py --source <path-to-ai_data>
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SOURCE = (ROOT.parent.parent / "argos_tool"
                  / "ArgosDoc" / "ai_data")
OUT_PATH = ROOT / "data" / "argos_catalog.json"


# ---------------------------------------------------------------------------
# Functional-domain classifier. Crude on purpose: the goal is a 5-slice pie,
# not a perfect taxonomy. Each rule maps a table-name prefix or substring to
# one of six buckets aligned with how the college's offices think about their
# work. A report is assigned to the most common bucket among its tables;
# ties break in the order listed.
# ---------------------------------------------------------------------------
DOMAIN_ORDER = (
    "HR / Payroll",
    "Position & Budget",
    "Student Records",
    "Finance / GL",
    "Person / Other",
)


def classify_table(t: str) -> str:
    """Bucket a single Banner table by prefix conventions."""
    tl = t.lower()
    # Universal person/identity views + lookup codes (SPRIDEN, SPBPERS,
    # STV*, GTV*, GO*, GUR*) - these appear on reports of every flavor,
    # so they should not pull a report toward HR or Student.
    if tl.startswith(("spr", "spb", "stv", "gtv", "gob", "gor", "gur")):
        return "Person / Other"
    if tl.startswith("p"):                       # P-system: HR & Payroll
        return "HR / Payroll"
    if tl.startswith("n"):                       # N-system: Position & Budget
        return "Position & Budget"
    if tl.startswith(("f", "go", "gu")):         # F + GO/GU: Finance & GL
        return "Finance / GL"
    if tl.startswith("s"):                       # remaining S*: Student
        return "Student Records"
    return "Person / Other"


# ---------------------------------------------------------------------------
# Direct SQL -> table extractor. Argos' own table-matcher (the source of the
# `matched_tables` field in each JSON) only populates correctly when a full
# Banner schema dictionary is loaded; the production export consistently
# leaves most reports with an empty `matched_tables`. We parse the SQL here
# ourselves and union with whatever argos_tool found.
#
# Banner naming convention: tables are 6-9 lowercase letters, no digits, no
# underscores. The shape filter excludes CTE names (usually camelCase) and
# sub-select aliases (usually one letter) without an explicit allowlist.
# ---------------------------------------------------------------------------
_BANNER_SHAPE = re.compile(r"^[a-z]{6,9}$")

# FROM/JOIN <maybe-schema>.<name> <maybe-alias>
_FROM_OR_JOIN = re.compile(
    r"\b(?:from|join)\s+(?:[a-zA-Z_][\w$]*\.)?([a-zA-Z_][\w$]{2,30})",
    re.IGNORECASE,
)
# Comma-separated lists in FROM clauses (legacy Oracle (+) joins)
_COMMA_FROM = re.compile(
    r"\bfrom\s+([a-zA-Z_][\w$.]*(?:\s*,\s*[a-zA-Z_][\w$.]*)+)",
    re.IGNORECASE,
)


def extract_tables_from_sql(sql: str) -> set[str]:
    """Walk SQL for FROM/JOIN identifiers that look like Banner tables."""
    if not sql:
        return set()
    sql = html.unescape(sql)
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)
    sql = re.sub(r"--[^\n]*", " ", sql)

    found: set[str] = set()
    for m in _FROM_OR_JOIN.finditer(sql):
        name = m.group(1).lower()
        if _BANNER_SHAPE.match(name):
            found.add(name)

    for m in _COMMA_FROM.finditer(sql):
        for raw in re.split(r"\s*,\s*", m.group(1)):
            tok = raw.strip().split()[0] if raw.strip() else ""
            if "." in tok:
                tok = tok.split(".")[-1]
            tok = tok.lower()
            if _BANNER_SHAPE.match(tok):
                found.add(tok)

    return found


def classify(matched_tables: list[str]) -> str:
    """Bucket one report by majority vote of its tables' domain buckets."""
    if not matched_tables:
        return "Person / Other"
    votes = Counter(classify_table(t) for t in matched_tables)
    top = votes.most_common(1)[0][1]
    for label in DOMAIN_ORDER:                   # stable tie-break
        if votes.get(label) == top:
            return label
    return "Person / Other"


def load_reports(source: Path) -> list[dict]:
    """Read every ai_data/*.json into a list of dicts."""
    if not source.exists():
        sys.exit(f"  argos source missing: {source}")
    out = []
    for p in sorted(source.glob("*.json")):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            print(f"  skip {p.name}: {e}", file=sys.stderr)
            continue
        argos_matched = {
            t.lower().strip()
            for t in (data.get("matched_tables") or [])
            if isinstance(t, str) and t.strip()
        }
        sql_matched = extract_tables_from_sql(data.get("sql_query") or "")
        out.append({
            "name": data.get("name") or p.stem,
            "sub_reports": data.get("reports") or [],
            "matched_tables": sorted(argos_matched | sql_matched),
            "table_descriptions": {
                k.lower(): v.get("description", "")
                for k, v in (data.get("table_descriptions") or {}).items()
                if isinstance(v, dict)
            },
        })
    return out


def build_catalog(reports: list[dict]) -> dict:
    table_to_reports: dict[str, list[str]] = defaultdict(list)
    table_types: dict[str, str] = {}
    domain_counts: Counter = Counter()

    enriched = []
    for r in reports:
        domain = classify(r["matched_tables"])
        domain_counts[domain] += 1
        for t in r["matched_tables"]:
            table_to_reports[t].append(r["name"])
        # remember descriptive metadata when we see it
        for k, v in r.get("table_descriptions", {}).items():
            if k not in table_types and v:
                table_types[k] = v
        enriched.append({
            "name": r["name"],
            "domain": domain,
            "sub_report_count": len(r["sub_reports"]),
            "table_count": len(r["matched_tables"]),
            "tables": r["matched_tables"],
        })

    # frequency table sorted desc
    freq_rows: list[dict] = [
        {"table": t,
         "report_count": len(rs),
         "description": table_types.get(t, ""),
         "reports": sorted(set(rs))}
        for t, rs in table_to_reports.items()
    ]
    def _freq_key(row: dict):
        return (-int(row["report_count"]), str(row["table"]))
    freq = sorted(freq_rows, key=_freq_key)

    return {
        "source": "argos_tool/ArgosDoc/ai_data",
        "report_count": len(reports),
        "unique_table_count": len(table_to_reports),
        "domain_summary": [
            {"domain": d, "report_count": c}
            for d, c in sorted(domain_counts.items(),
                               key=lambda x: -x[1])
        ],
        "table_frequency": freq,
        "reports": sorted(enriched, key=lambda x: x["name"]),
    }


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Roll up argos_tool/ArgosDoc/ai_data into one catalog")
    ap.add_argument("--source", type=Path, default=DEFAULT_SOURCE,
                    help=f"ai_data directory (default: {DEFAULT_SOURCE})")
    args = ap.parse_args()

    print("Argos catalog ingest")
    print("-" * 52)
    print(f"  source: {args.source}")
    reports = load_reports(args.source)
    print(f"  read   {len(reports)} reports")

    catalog = build_catalog(reports)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(
        json.dumps(catalog, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")

    top = catalog["table_frequency"][:6]
    print(f"  wrote  {OUT_PATH.relative_to(ROOT).as_posix()}")
    print(f"         {catalog['unique_table_count']} unique tables")
    print("  top tables:")
    for row in top:
        print(f"    {row['table']:<14} {row['report_count']:>3} reports")
    print("  domains:")
    for d in catalog["domain_summary"]:
        print(f"    {d['domain']:<24} {d['report_count']:>3} reports")


if __name__ == "__main__":
    main()
