"""
BM25 search index builder for the Banner & Argos Feynman Wiki.

Mirrors the WindmillExplainer search architecture: BM25 inverted index with
synonym expansion, light stemming, and trigram fuzzy matching. The index is
built here in Python at build time; the query-time lookup runs entirely
client-side in JavaScript (see the search block in build.py's embedded JS,
which mirrors the stemming and tokenizing below).
"""
from __future__ import annotations

import math
import re
from collections import defaultdict

# General-English stop words. Banner/Argos domain words (pidm, spriden,
# effective, dimension, factless, ...) are deliberately NOT stopped —
# they are the content of the wiki. Words common to every article (the
# seven-beat headings) earn a low IDF and need no listing.
STOP_WORDS = frozenset({
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "could",
    "should", "may", "might", "shall", "can", "cannot",
    "of", "to", "in", "for", "on", "with", "at", "by", "from", "as",
    "into", "through", "during", "before", "after", "above", "below",
    "between", "out", "off", "over", "under", "again", "further",
    "then", "once", "here", "there", "when", "where",
    "all", "any", "both", "each", "few", "more", "most", "other", "some",
    "such", "no", "nor", "not", "only", "own", "same", "so",
    "than", "too", "very", "just", "because", "but", "and", "or", "if",
    "while", "about", "against", "up", "down", "your", "you", "their",
    "they", "them", "we", "our", "us", "it", "its", "this", "that",
    "these", "those", "what", "which", "who", "whom", "i", "he", "she",
    "his", "her", "him", "one", "also",
})

# The synonym map — what makes the search feel like it understands Banner.
# A search for "name" should surface SPRIDEN articles; "schedule" should
# surface Windmill ETL articles; "history" should surface SCD + effective-
# dating articles. Keys and values are plain lowercase words.
BANNER_SYNONYMS = {
    # identity & person
    "pidm": ["spriden", "identity", "person", "key", "join"],
    "spriden": ["pidm", "name", "identity", "person", "id"],
    "person": ["pidm", "spriden", "identity", "people", "entity"],
    "identity": ["pidm", "spriden", "person", "id"],
    "name": ["spriden", "person", "lastname", "firstname", "fullname"],
    "id": ["spriden", "pidm", "identifier", "code"],
    "ssn": ["spriden", "person", "pii"],
    # change_ind / duplicates trap
    "duplicate": ["spriden", "change_ind", "trap", "gotcha", "phantom"],
    "duplicates": ["spriden", "change_ind", "trap", "gotcha"],
    "phantom": ["join", "left", "where", "duplicate", "trap"],
    "trap": ["gotcha", "phantom", "duplicate", "pitfall"],
    "gotcha": ["trap", "pitfall", "mistake", "bug"],
    # effective dating + SCD
    "effective": ["eff_term", "max", "current", "history", "scd", "version"],
    "history": ["effective", "scd", "type", "slowly", "changing", "version"],
    "current": ["effective", "max", "now", "today", "latest"],
    "scd": ["slowly", "changing", "dimension", "type", "history", "version"],
    "slowly": ["scd", "changing", "dimension", "history"],
    "version": ["scd", "history", "effective", "current"],
    "max": ["effective", "current", "subquery", "correlated", "latest"],
    "current": ["max", "effective", "today", "as_of"],
    "max_subquery": ["max", "effective", "current", "b3"],
    # position / HR
    "position": ["nbbposn", "slot", "job", "budget", "hr"],
    "nbbposn": ["position", "slot", "title", "hr", "budget"],
    "nbrjobs": ["job", "employee", "position", "assignment", "supervisor"],
    "nbrplbd": ["labor", "distribution", "position", "budget", "fund"],
    "employee": ["pebempl", "nbrjobs", "person", "staff", "faculty"],
    "pebempl": ["employee", "hr", "personnel", "active", "terminated"],
    "payroll": ["phrhist", "gross", "deduction", "wage", "pay"],
    "phrhist": ["payroll", "gross", "disposition", "posted", "history"],
    "ftvorgn": ["organization", "org", "department", "dept", "chart"],
    "organization": ["ftvorgn", "org", "department", "hierarchy"],
    # student
    "student": ["sgbstdn", "sfrstcr", "enrollment", "registration"],
    "sgbstdn": ["student", "curriculum", "major", "level"],
    "sfrstcr": ["registration", "enrollment", "course", "crn", "student"],
    "registration": ["sfrstcr", "course", "enroll", "crn", "term"],
    "course": ["scbcrse", "section", "ssbsect", "crn", "subject"],
    "scbcrse": ["course", "catalog", "title", "credit", "subject"],
    "ssbsect": ["section", "crn", "course", "term", "instructor"],
    "crn": ["course", "ssbsect", "section", "registration", "sfrstcr"],
    "section": ["ssbsect", "crn", "course", "sfrstcr"],
    "term": ["stvterm", "code", "academic", "fall", "spring", "yyyytt"],
    "stvterm": ["term", "code", "academic", "validation"],
    "major": ["stvmajr", "sgbstdn", "curriculum", "program"],
    "grade": ["shrgrde", "grades", "transcript", "academic"],
    # admissions
    "admissions": ["saradap", "applicant", "application", "inquiry"],
    "applicant": ["admissions", "saradap", "application", "prospective"],
    "application": ["admissions", "saradap", "applicant", "submit"],
    # Argos
    "argos": ["datablock", "parameter", "report", "evisions", "argos_tool"],
    "datablock": ["argos", "sql", "parameter", "report", "block"],
    "parameter": ["main", "lcl", "dbn", "argos", "datablock", "scope"],
    "param": ["parameter", "main", "lcl", "dbn", "argos"],
    "report": ["argos", "datablock", "crosstab", "output"],
    "crosstab": ["argos", "distinct", "pivot", "summary"],
    "distinct": ["count", "crosstab", "distinctcount", "unique"],
    "scope": ["main", "lcl", "dbn", "parameter", "argos"],
    "main": ["scope", "parameter", "datablock", "argos"],
    "lcl": ["scope", "parameter", "local", "child", "banded"],
    "dbn": ["scope", "parameter", "cross", "reference", "named"],
    # warehouse / dimensional modeling
    "warehouse": ["fact", "dimension", "star", "kimball", "olap"],
    "star": ["fact", "dimension", "schema", "kimball", "warehouse"],
    "fact": ["measure", "additive", "grain", "fct", "schema"],
    "dimension": ["dim", "attribute", "scd", "conformed", "lookup"],
    "dim": ["dimension", "lookup", "attribute"],
    "grain": ["fact", "row", "atom", "snapshot", "level"],
    "measure": ["fact", "additive", "metric", "aggregate"],
    "conformed": ["dimension", "shared", "bus", "matrix"],
    "bus": ["matrix", "conformed", "dimension", "star"],
    "matrix": ["bus", "conformed", "dimension"],
    "kimball": ["warehouse", "fact", "dimension", "star", "kimballross"],
    "olap": ["warehouse", "kimball", "fact", "analytical"],
    "oltp": ["banner", "transactional", "operational"],
    # fact patterns
    "transaction": ["fact", "event", "append", "phrhist"],
    "periodic": ["snapshot", "fact", "monthly", "position-budget"],
    "snapshot": ["periodic", "accumulating", "fact"],
    "accumulating": ["snapshot", "milestone", "admissions", "pipeline"],
    "factless": ["fact", "count", "event", "coverage"],
    "coverage": ["factless", "what_didnt_happen", "absent", "available"],
    "milestone": ["accumulating", "admissions", "date_key"],
    # ETL / Windmill
    "etl": ["windmill", "extract", "transform", "load", "schedule", "flow"],
    "windmill": ["etl", "flow", "schedule", "watermark", "script"],
    "flow": ["windmill", "etl", "script", "step", "schedule"],
    "schedule": ["windmill", "cron", "scheduler", "monthly", "watermark"],
    "watermark": ["incremental", "etl", "delta", "schedule", "load"],
    "incremental": ["watermark", "delta", "load", "etl"],
    "idempotent": ["upsert", "retry", "safe", "rerun"],
    "upsert": ["insert", "conflict", "merge", "idempotent"],
    "load": ["etl", "windmill", "insert", "upsert", "extract"],
    "extract": ["etl", "windmill", "source", "load"],
    "transform": ["etl", "windmill", "lookup", "load"],
    # semantic layer
    "semantic": ["model", "powerbi", "tableau", "measure", "layer"],
    "powerbi": ["semantic", "model", "dax", "tableau", "dashboard"],
    "tableau": ["semantic", "dashboard", "powerbi"],
    "dashboard": ["powerbi", "tableau", "semantic", "report"],
    "layer": ["semantic", "stack", "model"],
    # security / audit
    "security": ["guracls", "gobeacc", "audit", "role", "class"],
    "guracls": ["security", "role", "class", "user", "audit"],
    "gobeacc": ["security", "userid", "user", "account", "active"],
    "audit": ["gubalog", "security", "log", "history", "action"],
    "role": ["guracls", "security", "class", "permission"],
    # soft deletes & validation
    "soft": ["delete", "audit", "rsts", "withdrawn", "dropped"],
    "delete": ["soft", "audit", "withdrawn", "dropped", "rsts"],
    "withdrawn": ["soft", "delete", "stst", "sgbstdn"],
    "validation": ["stv", "gtv", "ptv", "lookup", "code"],
    "stv": ["validation", "lookup", "code", "stvterm", "stvmajr"],
    "gtv": ["validation", "lookup", "code", "general"],
    # SQL idioms / dialects
    "oracle": ["sysdate", "nvl", "decode", "dual", "rownum", "dialect"],
    "sysdate": ["oracle", "now", "current_timestamp"],
    "nvl": ["coalesce", "null", "oracle", "default"],
    "decode": ["case", "when", "oracle", "conditional"],
    "dual": ["oracle", "select", "expression"],
    "rownum": ["oracle", "top", "limit", "fetch"],
    "postgres": ["postgresql", "oracle", "saas", "migration", "ansi"],
    "postgresql": ["postgres", "oracle", "saas", "migration"],
    "sql_server": ["oracle", "isnull", "getdate", "top", "translate"],
    "ansi": ["join", "outer", "left", "right", "join", "legacy"],
    "legacy": ["plus_join", "ansi", "outer", "oracle", "deprecated"],
    "plus_join": ["legacy", "ansi", "outer", "join", "oracle"],
    # disposition / phrhist / listagg / etc
    "disposition": ["phrhist", "posted", "ptvpdis", "payroll"],
    "posted": ["disposition", "phrhist", "ledger", "final"],
    "listagg": ["overflow", "varchar", "truncate", "concatenation"],
    "overflow": ["listagg", "varchar", "truncate", "limit"],
    "reversal": ["phrhist", "negative", "void", "filter_trap"],
    # consolidation / Track H
    "consolidate": ["consolidation", "merge", "datablock", "duplicate"],
    "consolidation": ["consolidate", "merge", "datablock", "similarity"],
    "similarity": ["jaccard", "consolidation", "duplicate", "candidate"],
    "jaccard": ["similarity", "overlap", "score"],
    "merge": ["consolidate", "upsert", "insert"],
    "migration": ["migrate", "consolidation", "phase", "rollback"],
    # join family
    "join": ["pidm", "spriden", "outer", "inner", "left", "ansi"],
    "outer": ["join", "left", "right", "full", "plus"],
    "left": ["join", "outer", "spriden", "left_join"],
    # general
    "filter": ["where", "predicate", "filter_trap"],
    "where": ["filter", "predicate", "join"],
    "null": ["nvl", "coalesce", "is_null", "missing"],
    "concatenation": ["concat", "string", "listagg"],
}

TOKEN_RE = re.compile(r"[a-z0-9]+")


def simple_stem(word: str) -> str:
    """Lightweight suffix stripping — JS side mirrors this exactly."""
    if len(word) <= 3:
        return word
    if len(word) > 5 and word.endswith("tion"):
        return word[:-3]
    if len(word) > 5 and word.endswith("sion"):
        return word[:-3]
    if len(word) > 5 and word.endswith("ment"):
        return word[:-4]
    if len(word) > 5 and word.endswith("ness"):
        return word[:-4]
    if len(word) > 5 and word.endswith("ing"):
        return word[:-3]
    if len(word) > 4 and word.endswith("ed"):
        return word[:-2]
    if len(word) > 4 and word.endswith("ly"):
        return word[:-2]
    if len(word) > 4 and word.endswith("er"):
        return word[:-2]
    if len(word) > 4 and word.endswith("es"):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def raw_tokens(text: str) -> list[str]:
    """Lowercase alphanumeric tokens, stop words removed (NOT stemmed)."""
    return [t for t in TOKEN_RE.findall(text.lower())
            if len(t) >= 2 and t not in STOP_WORDS]


def stem_tokens(raws: list[str]) -> list[str]:
    """Stem a list of raw tokens."""
    return [simple_stem(t) for t in raws]


def build_trigrams(word: str) -> set[str]:
    """Character trigrams of a padded word, for fuzzy matching."""
    if len(word) < 3:
        return {word}
    p = f"$${word}$$"
    return {p[i:i + 3] for i in range(len(p) - 2)}


def _clean_body(body: str) -> str:
    """Strip figure tokens and wiki-link brackets before indexing."""
    body = re.sub(r"\{\{figure:[^}]+\}\}", " ", body)
    return body.replace("[[", " ").replace("]]", " ")


def build_search_index(articles: list) -> dict:
    """Build a BM25 inverted index over the wiki articles.

    BM25(D,Q) = sum_q  IDF(q) * tf(q,D)*(k1+1)
                       / (tf(q,D) + k1*(1 - b + b*|D|/avgdl))
    """
    k1, b = 1.5, 0.6

    docs: list[dict] = []
    doc_tokens: list[list[str]] = []
    for art in articles:
        title = str(art.get("title", ""))
        hook = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"\1",
                      str(art.get("hook_en", "")).replace("**", "")).replace("`", "")
        tags = " ".join(art.get("tags") or [])
        track = str(art.get("track_name", ""))
        body = _clean_body(str(art.get("body", "")))
        # Field weighting by repetition: title, hook and tags matter most.
        blob = " ".join([title, title, title, hook, hook,
                         tags, tags, track, body])
        doc_tokens.append(stem_tokens(raw_tokens(blob)))
        strong = sorted(set(stem_tokens(raw_tokens(
            f"{title} {tags} {track} {art['slug'].replace('_', ' ')}"))))
        docs.append({
            "slug": art["slug"],
            "title": title,
            "track": str(art.get("track", "")),
            "track_name": track,
            "difficulty": int(art.get("difficulty", 1) or 1),
            "hook": hook,
            "strong": strong,
        })

    total = len(doc_tokens)
    avgdl = sum(len(t) for t in doc_tokens) / max(total, 1)

    df: dict[str, int] = defaultdict(int)
    for toks in doc_tokens:
        for t in set(toks):
            df[t] += 1
    idf = {t: math.log((total - f + 0.5) / (f + 0.5) + 1)
           for t, f in df.items()}

    inverted: dict[str, list] = defaultdict(list)
    for doc_id, toks in enumerate(doc_tokens):
        if not toks:
            continue
        dl = len(toks)
        tf: dict[str, int] = defaultdict(int)
        for t in toks:
            tf[t] += 1
        for t, c in tf.items():
            tf_norm = (c * (k1 + 1)) / (c + k1 * (1 - b + b * dl / avgdl))
            score = round(idf[t] * tf_norm, 3)
            if score > 0.01:
                inverted[t].append([doc_id, score])
    for t in inverted:
        inverted[t].sort(key=lambda x: x[1], reverse=True)

    # Trigram index for fuzzy matching — drop trigrams that match so many
    # tokens they are useless for narrowing a typo down.
    trig: dict[str, list] = defaultdict(list)
    for t in inverted:
        if len(t) >= 3:
            for g in build_trigrams(t):
                trig[g].append(t)
    trigrams = {g: toks for g, toks in trig.items() if len(toks) <= 120}

    return {
        "docs": docs,
        "index": dict(inverted),
        "trigrams": trigrams,
        "synonyms": BANNER_SYNONYMS,
        "stopwords": sorted(STOP_WORDS),
    }
