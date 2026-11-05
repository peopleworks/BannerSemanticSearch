"""
Public and internal builds from one set of sources.

The tracked sources hold the PUBLIC text: the technique, written so any Banner school can verify it at
its own site. What one institution measured about itself, and its name, live in a private, gitignored
file, data/private/institution.json:

    overlay        [public text, internal text] pairs per source file; the INTERNAL build puts the
                   internal text back (measured numbers, local names, provenance)
    columns        internal column comments, "TABLE.COLUMN": "comment"
    drop_objects   regex of local object names the PUBLIC schema leaves out
    drop_columns   regex of local column names the PUBLIC schema leaves out
    guard          regex the PUBLIC page must not match; the build refuses to write docs/ if it does
    index_tokens   exact lowercase index tokens the guard lets through, each a known false positive

A fresh clone has no private file: both builds then use the public text and only the built-in rules
(Oracle internals and backups are never published).
"""

import json
import re
from functools import lru_cache
from pathlib import Path

PRIVATE = Path(__file__).resolve().parent.parent / "data" / "private" / "institution.json"

#  Never published, at any school: Oracle internals (AQ$ queues, DR$ text indexes, Java LOB tables)
#  and backup copies.
BUILT_IN_DROP = r"\$|^BACKUP_"


@lru_cache(maxsize=1)
def _private() -> dict:
    if PRIVATE.exists():
        return json.loads(PRIVATE.read_text(encoding="utf-8"))
    return {}


def drop_object_regex():
    extra = _private().get("drop_objects")
    return re.compile(BUILT_IN_DROP + (f"|{extra}" if extra else ""))


def _overlay(rel, text):
    """Internal build: put the institution's text back. Each public string must match exactly once,
    or the build stops: the source changed and the private file needs the same change."""
    for public, internal in _private().get("overlay", {}).get(rel, []):
        n = text.count(public)
        if n != 1:
            raise SystemExit(f"\n  INTERNAL OVERLAY STOPPED: {rel}: expected 1 match, found {n}:\n"
                             f"    {public[:110]!r}\n  Update data/private/institution.json.\n")
        text = text.replace(public, internal)
    return text


def template(text, internal=False):
    return _overlay("templates/index.html", text) if internal else text


def cases(filename, text, internal=False):
    return _overlay(f"data/{filename}", text) if internal else text


def report(filename, text, internal=False):
    return _overlay(f"data/reports/{filename}", text) if internal else text


def schema(tables, internal=False):
    """Public: leave out local and internal objects and local columns. Internal: restore the
    institution's column comments. Runs before indexing, so the search index follows."""
    if internal:
        for key, desc in _private().get("columns", {}).items():
            tname, cname = key.split(".", 1)
            for col in getattr(tables.get(tname), "columns", []):
                if col.name == cname:
                    col.description = desc
        return
    drop = drop_object_regex()
    dropped = [name for name in tables if drop.search(name)]
    for name in dropped:
        del tables[name]
    cols_dropped = 0
    col_rule = _private().get("drop_columns")
    if col_rule:
        col_re = re.compile(col_rule)
        for t in tables.values():
            keep = [c for c in t.columns if not col_re.search(c.name)]
            cols_dropped += len(t.columns) - len(keep)
            t.columns[:] = keep
    print(f"       PUBLIC build: left out {len(dropped)} local/internal objects and {cols_dropped} local columns")


def guard_regex():
    rule = _private().get("guard")
    return re.compile(rule, re.IGNORECASE) if rule else None


def guard(html):
    """Refuse to write the public page if anything institution-specific is left in it."""
    rule = guard_regex()
    if rule is None:
        print("       PUBLIC build: no private guard configured (data/private/institution.json)")
        return
    allowed = set(_private().get("index_tokens", []))
    hits = []
    for m in rule.finditer(html):
        word = m.group(0)
        if (word in allowed and html[m.start() - 1:m.start()] == '"'
                and html[m.end():m.end() + 1] == '"'):
            continue
        a, b = max(0, m.start() - 60), min(len(html), m.end() + 60)
        hits.append(f"    {word!r}: ...{html[a:b]!r}...")
    if hits:
        raise SystemExit("\n  PUBLIC BUILD REFUSED: the page still carries institution-specific data:\n"
                         + "\n".join(hits[:40]) + f"\n  ({len(hits)} hits)\n")
    print("       PUBLIC build: institution guard passed")
