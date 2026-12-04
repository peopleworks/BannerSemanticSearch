"""Check every Banner table and column named in the wiki against the BSS schema.

Two checks:
  * columns: any word shaped <7-letter table>_<rest> whose table is in the
    schema must name a real column of that table (catches gobeacc_status_ind);
  * tables: any 7-letter word shaped like a Banner object name (system letter,
    module letter, type letter) must be a table or view in the schema
    (catches GUBALOG, PTVPDIS).

Usage:  python src/name_check.py [--all] [slug-prefix ...]
Without --all only the article bodies and frontmatter of every article are
checked; drafts are included. Exit code 1 when anything is flagged.
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

WIKI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WIKI.parent))
from src.parser import parse_all  # noqa: E402

# Banner object names: system letter, module letter, type letter, 4 more.
BANNER_SHAPE = re.compile(r"^[AFGNPRST][A-Z][BRVTOUXZ][A-Z]{4}$")
WORD = re.compile(r"\b[A-Za-z][A-Za-z0-9_$#]*\b")

# 7-letter words that fit the shape but are English, SQL or schema names.
NOT_OBJECTS = {
    "ACTUALS", "ADVANCE", "ADVISOR", "ALREADY", "ANOTHER", "ARTICLE", "ATTNAME", "ATTRACT",
    "FOREIGN", "FURTHER", "GETDATE", "NATURAL", "NEXTVAL", "NOTHING", "PARTIAL",
    "PARTWAY", "PATTERN", "PERCENT", "PERFECT", "PERSONS", "PRODUCT", "PROGRAM",
    "PROJECT", "PROMOTE", "PROVIDE", "PROVOST", "PURPOSE", "REBRAND", "RETURNS",
    "SCRIPTS", "SERVERS", "SERVICE", "SOURCES", "STORAGE", "STORIES", "STRATUM",
    "STRINGS", "STRUCTS", "STUDENT", "SUBJECT", "SURVEYS", "THROUGH", "TOUCHED",
    "REVOKED", "GETROOT", "GETPASS",
}


# Names an article mentions on purpose, or real objects the schema bundle lacks.
KNOWN = {
    "GOBEACC_STATUS_IND": "B5 says this column does not exist",
    "GORGUID_PIDM": "I3 says this column does not exist",
    "GORGUID_COLUMNS": "a figure id in I3, not a column",
    "SPRACAD": "I2 uses it as the wrong endpoint name",
    "AMRCONT": "Advancement table, outside the bundle's grants (J1)",
}

def load_schema():
    tables = parse_all(str(WIKI.parent / "data"))
    cols = {name.upper(): {c.name.upper() for c in t.columns} for name, t in tables.items()}
    return cols


def strip_noise(text):
    # base64 images and URLs carry random 7-letter runs
    text = re.sub(r"data:[a-z/+]+;base64,[A-Za-z0-9+/=]+", " ", text)
    return re.sub(r"https?://\S+", " ", text)


def code_lines(text):
    """Line numbers inside fenced code blocks."""
    inside, lines = False, set()
    for n, ln in enumerate(text.splitlines(), 1):
        if ln.strip().startswith("```"):
            inside = not inside
        elif inside:
            lines.add(n)
    return lines


def check_article(path, schema):
    text = strip_noise(path.read_text(encoding="utf-8"))
    in_code = code_lines(text)
    bad_cols, bad_tables = defaultdict(list), defaultdict(list)
    for lineno, line in enumerate(text.splitlines(), 1):
        spans = [m.span() for m in re.finditer(r"`[^`]+`", line)]
        for m in WORD.finditer(line):
            w, up = m.group(0), m.group(0).upper()
            code = lineno in in_code or any(a <= m.start() < b for a, b in spans)
            if len(up) > 8 and up[7] == "_":
                table = up[:7]
                if table in schema:
                    if up not in schema[table]:
                        bad_cols[up].append(lineno)
                elif BANNER_SHAPE.match(table) and table not in NOT_OBJECTS and (code or w.isupper()):
                    bad_tables[table].append(lineno)
                continue
            if len(up) == 7 and BANNER_SHAPE.match(up) and up not in NOT_OBJECTS and up not in schema:
                # capitals anywhere, lower case only inside code
                if w.isupper() or (code and w.islower()):
                    bad_tables[up].append(lineno)
    return bad_cols, bad_tables


def main(argv):
    schema = load_schema()
    prefixes = [a for a in argv if not a.startswith("--")]
    files = sorted((WIKI / "data" / "concepts").glob("*.md"))
    files = [f for f in files if not f.name.startswith("_")]
    if prefixes:
        files = [f for f in files if f.name.startswith(tuple(prefixes))]
    flagged = 0
    for f in files:
        bad_cols, bad_tables = check_article(f, schema)
        bad_tables = {k: v for k, v in bad_tables.items() if k not in KNOWN}
        bad_cols = {k: v for k, v in bad_cols.items() if k not in KNOWN}
        if not bad_cols and not bad_tables:
            continue
        print(f"\n{f.stem}")
        for name, lines in sorted(bad_tables.items()):
            print(f"  table  {name:<28} lines {sorted(set(lines))}")
            flagged += 1
        for name, lines in sorted(bad_cols.items()):
            print(f"  column {name:<28} lines {sorted(set(lines))}")
            flagged += 1
    print(f"\n{len(files)} articles checked against {len(schema)} schema objects; {flagged} names flagged")
    return 1 if flagged else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
