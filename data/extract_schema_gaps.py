"""
Fill the gaps in the schema bundle: tables and views the original extract could not see.

The bundle (data/table_info.txt, data/field_info.txt) was extracted with a security-audit
account that has no grants on some Banner owners, so core Financial Aid (RPRAWRD, RORSTAT),
Accounts Receivable (TBRACCD, TBBDETC) and Advancement (AMRCONT, AGRGIFT) base tables are
missing. This script reads DEFINITIONS ONLY (ALL_TAB_COMMENTS, ALL_TAB_COLUMNS,
ALL_COL_COMMENTS) from the read-only database: names, column lists and Ellucian's comments.
It reads zero table rows.

    python data/extract_schema_gaps.py            # report what is missing, write nothing
    python data/extract_schema_gaps.py --write    # append the missing objects to the bundle

Needs a connection to the read-only database and the .env the other database scripts use.
"""

import sys
from collections import Counter
from pathlib import Path

import oracledb
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent.parent
OWNERS = ("FAISMGR", "TAISMGR", "ALUMNI", "FIMSMGR", "PAYROLL", "POSNCTL", "SATURN", "GENERAL", "BANINST1")


def existing(path):
    names = set()
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = line.strip().strip('"').split("|")
        if parts and parts[0]:
            names.add(parts[0].upper())
    return names


def clean(text):
    return " ".join((text or "").replace("|", "/").split()) or "(no comments)"


def main():
    write = "--write" in sys.argv
    env = dotenv_values(ROOT / ".env")
    oracledb.init_oracle_client(lib_dir=r"C:\oracle\instantclient")
    con = oracledb.connect(user=env["ADP_DB_USER"], password=env["ADP_DB_PASS"],
                           dsn=f'{env["ADP_DB_HOST"]}:{env["ADP_DB_PORT"]}/{env["ADP_DB_SERVICE"]}')
    cur = con.cursor()
    #  An object counts as present if either file already has it (some have columns but no table row).
    have = existing(ROOT / "data" / "table_info.txt") | existing(ROOT / "data" / "field_info.txt")
    #  Objects the institution keeps out of the shared bundle (its own local prefix), from the
    #  private, gitignored config if there is one; Oracle internals ($ in the name) never.
    sys.path.insert(0, str(ROOT))
    from src import public_scrub
    skip = public_scrub.drop_object_regex()

    binds = ",".join(f":o{i}" for i in range(len(OWNERS)))
    params = {f"o{i}": o for i, o in enumerate(OWNERS)}
    cur.execute(f"""
        SELECT c.owner, c.table_name, c.table_type, c.comments
          FROM all_tab_comments c
         WHERE c.owner IN ({binds})
           AND c.table_name NOT LIKE 'BIN$%'""", params)
    objs = [(o, t, k, cm) for o, t, k, cm in cur.fetchall()
            if t.upper() not in have and not skip.search(t.upper())]
    by_owner = Counter(o for o, *_ in objs)
    print("Missing objects visible to this account, by owner:")
    for o in OWNERS:
        print(f"   {o:9s} {by_owner.get(o, 0):6d}")
    for probe in ("RPRAWRD", "RORSTAT", "RCRAPP1", "TBRACCD", "TBBDETC", "AMRCONT", "AGRGIFT"):
        print(f"   {probe}: {'found' if any(t == probe for _, t, *_ in objs) or probe in have else 'NOT visible'}")
    if not write:
        print("\nDry run. Add --write to append them to data/table_info.txt and data/field_info.txt.")
        return

    names = {t for _, t, *_ in objs}
    owner_of = {t: o for o, t, *_ in objs}
    table_lines = [f"{t}|{'VIEW' if k == 'VIEW' else 'TABLE'}|{clean(cm)}" for _, t, k, cm in sorted(objs, key=lambda r: r[1])]

    cur.execute(f"""
        SELECT tc.owner, tc.table_name, tc.column_name, cc.comments
          FROM all_tab_columns tc
          LEFT JOIN all_col_comments cc
                 ON cc.owner = tc.owner AND cc.table_name = tc.table_name AND cc.column_name = tc.column_name
         WHERE tc.owner IN ({binds})
         ORDER BY tc.table_name, tc.column_id""", params)
    col_lines = [f"{t}|{c}|{clean(cm)}" for o, t, c, cm in cur.fetchall() if t in names and owner_of[t] == o]

    #  The bundle files use CRLF and field_info.txt has no final newline.
    for name, lines in (("table_info.txt", table_lines), ("field_info.txt", col_lines)):
        path = ROOT / "data" / name
        lead = "" if path.read_bytes().endswith(b"\n") else "\r\n"
        with open(path, "a", encoding="utf-8", newline="") as f:
            f.write(lead + "\r\n".join(lines) + "\r\n")
    print(f"\nAppended {len(table_lines)} objects and {len(col_lines)} columns. Rebuild: python build.py")


if __name__ == "__main__":
    main()
