"""
Check a community example report before it joins data/reports/.

    python scripts/check_example.py path/to/NEW001_my_report.sql [more.sql ...]
    python scripts/check_example.py --all          # every file in data/reports/ (status only)

An example passes when:
  1. the header has every field, in the format the site reads (-- KEY: value);
  2. every table it names exists in the Banner schema the site ships, and none is a local object;
  3. every alias.column it uses exists in that table;
  4. the SQL avoids Oracle-only syntax, so it also runs on Banner SaaS (PostgreSQL);
  5. it carries no personal data and no institution's name.

Exit code 0 when every file passes, 1 otherwise. Warnings do not fail a file.
"""

import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.generator import parse_reports  # noqa: E402  (same parser the site uses)
from src import public_scrub  # noqa: E402

REQUIRED = ["REPORT_ID", "TITLE", "CATEGORY", "TABLES", "SEVERITY", "DESCRIPTION", "WHEN_TO_USE", "CAVEATS"]
SEVERITIES = {"INFO", "LOW", "MEDIUM", "HIGH"}
ID_RE = re.compile(r"^[A-Z]{2}\d{3}$")

#  Local objects: Ellucian leaves names starting with Z to institutions; schools also use
#  their own prefixes and longer names. These never run at another school.
LOCAL_ERROR = re.compile(r"^Z")
LOCAL_WARN = re.compile(r"^[A-Z]W")          # SWxxxx / PWxxxx are often local; check by hand
STANDARD_NAME = re.compile(r"^[A-Z]{3}[A-Z0-9]{4}$")

#  Same buckets as data/argos_pg_compat_scan.py: breaks on PostgreSQL as written.
PORTABILITY = {
    "(+) outer join": r"\(\s*\+\s*\)",
    "CONNECT BY": r"\bCONNECT\s+BY\b",
    "FROM DUAL": r"\bFROM\s+DUAL\b",
    "ROWNUM": r"\bROWNUM\b",
    "ROWID": r"\bROWID\b",
    "MINUS": r"\bMINUS\b",
    "DECODE()": r"\bDECODE\s*\(",
    "NVL()": r"\bNVL\s*\(",
    "NVL2()": r"\bNVL2\s*\(",
    "ADD_MONTHS()": r"\bADD_MONTHS\s*\(",
    "MONTHS_BETWEEN()": r"\bMONTHS_BETWEEN\s*\(",
    "LAST_DAY()": r"\bLAST_DAY\s*\(",
    "INSTR()": r"\bINSTR\s*\(",
    "SYSDATE": r"\bSYSDATE\b",
    "VARCHAR2": r"\bVARCHAR2\b",
    "REGEXP_LIKE()": r"\bREGEXP_LIKE\s*\(",
}
PORTABILITY_WARN = {
    "LISTAGG() (Oracle; PostgreSQL uses STRING_AGG)": r"\bLISTAGG\s*\(",
    "TRUNC() on a date (PostgreSQL uses DATE_TRUNC)": r"\bTRUNC\s*\(",
    "TO_DATE()/TO_CHAR() format masks differ": r"\bTO_(?:DATE|CHAR)\s*\(",
}

#  Personal data: ids, SSNs, emails, phone numbers written into the SQL or the header.
PERSONAL = {
    "an email address": r"[\w.+-]+@[\w-]+\.[\w.]+",
    "a 9-digit id or SSN": r"'\d{3}-?\d{2}-?\d{4}'",
    "a Banner id literal": r"'[A-Z]\d{8}'",
    "a phone number": r"\b\d{3}[-. ]\d{3}[-. ]\d{4}\b",
}

SQL_WORDS = {"ON", "WHERE", "JOIN", "LEFT", "RIGHT", "INNER", "OUTER", "FULL", "CROSS", "GROUP", "ORDER",
             "UNION", "SELECT", "AND", "OR", "HAVING", "FETCH", "WITH", "AS", "USING", "NATURAL"}


def load_schema():
    cols = {}
    for name in ("field_info.txt", "bansecr_columns.txt"):
        p = ROOT / "data" / name
        if not p.exists():
            continue
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            parts = line.strip().strip('"').split("|")
            if len(parts) >= 2:
                cols.setdefault(parts[0].upper(), set()).add(parts[1].upper())
    return cols


def strip_comments(sql):
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    return re.sub(r"--[^\n]*", " ", sql)


def strip_strings(sql):
    return re.sub(r"'(?:[^']|'')*'", "''", sql)


def tables_and_aliases(sql):
    """FROM/JOIN [schema.]table [AS] alias -> {alias: {TABLE, ...}}, plus the set of tables.
    One alias can name a table inside a CTE and the CTE outside it, so an alias maps to a set."""
    aliases, tables = {}, set()
    cte = {m.group(1).upper() for m in re.finditer(r"(?:\bWITH|,)\s*(\w+)\s+AS\s*\(", sql, re.I)}

    def note(table, alias):
        if table not in cte:
            tables.add(table)
        if alias and alias not in SQL_WORDS:
            aliases.setdefault(alias, set()).add(table)
        aliases.setdefault(table, set()).add(table)

    for m in re.finditer(r"\b(?:FROM|JOIN)\s+(?:(\w+)\.)?(\w+)(?:\s+(?:AS\s+)?(\w+))?", sql, re.I):
        table = m.group(2).upper()
        if table in ("DUAL", "SELECT"):
            continue
        note(table, (m.group(3) or "").upper())
    #  comma joins: FROM a x, b y (the list ends at the next clause or closing parenthesis)
    for seg in re.finditer(r"\bFROM\b(.*?)(?=\bWHERE\b|\bGROUP\b|\bORDER\b|\bHAVING\b|\bUNION\b|\bFETCH\b|\bJOIN\b|\bON\b|\bSELECT\b|\bLEFT\b|\bINNER\b|\)|$)",
                           sql, re.I | re.S):
        for item in seg.group(1).split(",")[1:]:
            m = re.match(r"\s*(?:(\w+)\.)?(\w+)(?:\s+(?:AS\s+)?(\w+))?\s*$", item, re.I)
            if m:
                note(m.group(2).upper(), (m.group(3) or "").upper())
    return tables, aliases, cte


def check(path, cols, existing_ids):
    errors, warnings = [], []
    text = public_text(path)

    reps = parse_reports_text(path, text)
    if not reps:
        return ["no REPORT_ID header: the site would skip this file"], []
    rep = reps[0]
    header = {m.group(1): m.group(2) for m in re.finditer(r"^--\s*([A-Z_]+):\s*(.+?)\s*$", text, re.M)}
    for key in REQUIRED:
        if not header.get(key):
            errors.append(f"header field missing or empty: {key}")
    if rep["id"] and not ID_RE.match(rep["id"]):
        errors.append(f"REPORT_ID {rep['id']!r} should be two letters and three digits, e.g. ST001")
    if rep["id"] in existing_ids and existing_ids[rep["id"]] != path.resolve():
        errors.append(f"REPORT_ID {rep['id']} is already used by {existing_ids[rep['id']].name}")
    if header.get("SEVERITY") and header["SEVERITY"].upper() not in SEVERITIES:
        errors.append(f"SEVERITY must be one of {sorted(SEVERITIES)}")
    if not rep["sql"].strip():
        errors.append("no SQL after the header")

    body = strip_strings(strip_comments(rep["sql"]))
    used, aliases, ctes = tables_and_aliases(body)
    declared = set(rep["tables"])
    for t in sorted(used | declared):
        if LOCAL_ERROR.match(t):
            errors.append(f"{t} looks like a local object (not delivered by Ellucian): it will not exist at other schools")
        elif LOCAL_WARN.match(t):
            warnings.append(f"{t}: names like SWxxxx/PWxxxx are often local objects; confirm it is delivered")
        elif not STANDARD_NAME.match(t):
            warnings.append(f"{t} is not a standard 7-character Banner name; confirm it is delivered, not local")
        if t not in cols and not LOCAL_ERROR.match(t):
            errors.append(f"{t} is not in the Banner schema this site ships")
    for t in sorted(used - declared - ctes):
        warnings.append(f"{t} is used in the SQL but not listed in TABLES")

    for m in re.finditer(r"\b(\w+)\.(\w+)\b", body):
        alias, col = m.group(1).upper(), m.group(2).upper()
        targets = aliases.get(alias, set())
        #  Only a real schema table can prove a column missing; a CTE or subquery alias could hold it.
        if targets and all(t in cols for t in targets) and not any(col in cols[t] for t in targets):
            errors.append(f"{alias}.{col}: column {col} does not exist in {', '.join(sorted(targets))}")

    for label, pat in PORTABILITY.items():
        if re.search(pat, body, re.I):
            errors.append(f"Oracle-only syntax: {label} (breaks on Banner SaaS / PostgreSQL)")
    for label, pat in PORTABILITY_WARN.items():
        if re.search(pat, body, re.I):
            warnings.append(label)

    #  Argos turns a :name inside a SQL comment into a prompt nobody can answer.
    sql_only = rep["sql"]
    comment_text = " ".join(re.findall(r"--[^\n]*|/\*.*?\*/", sql_only, flags=re.S))
    if re.search(r"(?<![:\w]):[A-Za-z_]\w*", comment_text):
        errors.append("a :parameter appears inside a SQL comment: Argos would prompt for it")
    if "—" in text:
        warnings.append("contains an em dash; the house style uses a colon, comma or period")

    for label, pat in PERSONAL.items():
        if re.search(pat, text):
            errors.append(f"contains {label}: examples must not carry personal data")
    guard = public_scrub.guard_regex()
    hit = guard.search(text) if guard else None
    if hit:
        errors.append(f"names a specific institution or its measured data: {hit.group(0)!r}")
    return sorted(set(errors)), sorted(set(warnings))


def public_text(path):
    """The tracked sources hold the public text, so a report is checked as it is."""
    return path.read_text(encoding="utf-8", errors="replace")


def parse_reports_text(path, text):
    """parse_reports() reads a folder; give it a folder that holds only this file."""
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / path.name).write_text(text, encoding="utf-8")
        return parse_reports(Path(d))


def main(argv):
    cols = load_schema()
    existing = {}
    for f in (ROOT / "data" / "reports").glob("*.sql"):
        m = re.search(r"^--\s*REPORT_ID:\s*(\S+)", f.read_text(encoding="utf-8", errors="replace"), re.M)
        if m:
            existing[m.group(1)] = f.resolve()
    if argv == ["--all"]:
        files = sorted((ROOT / "data" / "reports").glob("*.sql"))
    else:
        files = [Path(a) for a in argv]
    if not files:
        print(__doc__)
        return 2
    failed = 0
    for f in files:
        errors, warnings = check(f, cols, existing)
        print(f"\n{'PASS' if not errors else 'FAIL'}  {f.name}")
        for e in errors:
            print(f"   error:   {e}")
        for w in warnings:
            print(f"   warning: {w}")
        failed += bool(errors)
    print(f"\n{len(files) - failed} of {len(files)} pass.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
