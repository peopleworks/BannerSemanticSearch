"""Argos DataBlock similarity analysis — smarter v2.3.

Reads the production Argos export (one JSON per DataBlock at
`argos_tool/ArgosDoc/ai_data/*.json`) and produces ranked consolidation
candidates: PAIRS (the building blocks), CLUSTERS (the transitive
groupings that are the real refactor targets), and now COST signals
(blast radius and alias contract delta) so the decision to merge isn't
made on similarity alone.

What changed from v1 (delivered in v2):

  (A) TRANSITIVE CLUSTERS. After ranking, union-find folds pairs into
      groups. A cluster of N DataBlocks is one refactor decision, not
      N(N-1)/2 separate ones. Every pair carries its cluster_id.
  (B) CONTAINMENT alongside Jaccard for tables and fields. Containment
      near 1.0 = one DataBlock is mostly a SUBSET of the other (the
      easiest consolidation). The score uses max(jaccard, containment)
      so subsumption pairs rise. The `subsumption` column names the
      direction when it holds.
  (C) TF-IDF cosine on SQL tokens instead of plain Jaccard. Rare
      tokens (the discriminating ones) outweigh ubiquitous noise like
      `spriden_pidm` or `to_char`. CSV column is `sql_sim`.

What changed in v2.1 (this revision):

  (D) BLAST RADIUS. Each DataBlock now reports its Argos Report
      consumers (from the export's `reports` list). Per pair:
      `a_consumers`, `b_consumers`, `total_consumers` (distinct
      Reports a merge would touch). Per cluster: `total_consumers`
      across all members. ORPHAN DataBlocks (zero consumers) are
      surfaced in their own section — free wins, deletable without
      breaking any Report.

  (E) ALIAS CONTRACT DELTA. Argos late-binds Reports to DataBlocks
      by COLUMN NAME (visible_fields). Renaming a column ripples
      into every Report that references it — in groupings, conditional
      print sections, calc fields, sorts. Per pair, the script now
      reports `alias_shared`, `alias_a_only`, `alias_b_only`. Per
      cluster: `alias_universe` (total distinct across all members)
      and `alias_core` (aliases EVERY member has — the safe shared
      contract). High universe with a low core = lots of harmonization
      work to consolidate; use as a COST signal alongside score.

What changed in v2.2 (this revision):

  (F) CALC-FIELD REVERSE-INDEX. Each DataBlock's `calculated_fields`
      contain Argos-side derived columns whose `expression` references
      base columns. Renaming a referenced base column breaks the calc
      field — and the calc field's name is itself a visible_field
      that Reports bind to. The script parses every calc expression
      and builds `frozen_columns` = the base columns this DataBlock's
      calc logic depends on (the columns you CAN'T rename safely).
      Per pair: `a_calc_fields` / `b_calc_fields` (counts), and the
      key signal `a_calc_at_risk` / `b_calc_at_risk` = frozen columns
      that exist only on that side. If either is > 0, dropping that
      side ORPHANS its calc fields (their base-column dependencies
      aren't available on the other side). Per cluster:
      `total_calc_fields` and `frozen_universe`.

What changed in v2.3 (this revision):

  (G) CLAUSE-SPLIT SQL SIMILARITY. The global `sql_sim` (one TF-IDF
      cosine over the whole SQL) is preserved, but the script now
      ALSO splits each DataBlock's SQL into three sub-bags at TOP-
      LEVEL clause boundaries (subqueries inside parens stay with
      their enclosing clause): `select_tokens` (SELECT+FROM+JOIN
      shape), `where_tokens` (WHERE+GROUP BY+HAVING — predicate /
      aggregation logic), `order_tokens` (ORDER BY). Per pair:
      `select_sim`, `where_sim`, `order_sim` as separate TF-IDF
      cosines. Same SELECT but different WHERE = "same shape,
      different population" — consolidation requires pushing the
      filter logic to the Report side.

  (H) CONSOLIDATION-COST SCORE. Combines blast radius, alias delta,
      calc_at_risk, AND clause-split filter divergence into a single
      `merge_cost` (float) and a `cost_band` (low / medium / high)
      per pair. Per cluster: `avg_pair_cost`, `max_pair_cost`, and
      a cluster `cost_band`. Sort the pairs CSV by `cost_band = low`
      to surface the cheapest, safest consolidations first; clusters
      where `max_pair_cost` is HIGH but `avg` is LOW have ONE
      problematic pair dragging the whole group.

      cost = 1.0 * total_consumers
           + 0.5 * (alias_a_only + alias_b_only)
           + 2.5 * (a_calc_at_risk + b_calc_at_risk)
           + 5.0 * filter_divergence    # see below

      filter_divergence = max(0, select_sim - where_sim) when
                          select_sim >= 0.7, else 0 (don't penalize
                          pairs that aren't structurally similar).

      Bands: low < 5, medium < 20, high >= 20.

Scoring (unchanged):
    score = 0.40 * sql_sim
          + 0.30 * max(table_jaccard, table_containment)
          + 0.20 * max(field_jaccard, field_containment)
          + 0.10 * param_jaccard

Cost signals (NEW, not part of the score):
    total_consumers     # how many Reports a merge would touch
    alias_a_only + b_only   # how many aliases need rename/harmonize
    alias_universe - core   # cluster-level harmonization surface
    a_calc_at_risk      # calc-field deps that would be orphaned
                        # if A is dropped (likewise b_calc_at_risk)

Output:
  - briefs/argos_similarity_candidates.csv
  - briefs/argos_similarity_clusters.csv
  - briefs/argos_similarity_summary.md

Usage:
    python src/argos_similarity.py
    python src/argos_similarity.py --threshold 0.70 --top 200
    python src/argos_similarity.py --self-check

The script is read-only; it never modifies the source JSON files.
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import math
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AI_DATA = ROOT.parent.parent / "argos_tool" / "ArgosDoc" / "ai_data"
OUT_DIR = ROOT / "briefs"
CSV_OUT = OUT_DIR / "argos_similarity_candidates.csv"
CLUSTERS_OUT = OUT_DIR / "argos_similarity_clusters.csv"
MD_OUT = OUT_DIR / "argos_similarity_summary.md"


# ---------------------------------------------------------------------------
# Loading + normalization
# ---------------------------------------------------------------------------
_BANNER_SHAPE = re.compile(r"^[a-z]{6,9}$")
_FROM_OR_JOIN = re.compile(
    r"\b(?:from|join)\s+(?:[a-zA-Z_][\w$]*\.)?([a-zA-Z_][\w$]{2,30})",
    re.IGNORECASE,
)
_COMMA_FROM = re.compile(
    r"\bfrom\s+([a-zA-Z_][\w$.]*(?:\s*,\s*[a-zA-Z_][\w$.]*)+)",
    re.IGNORECASE,
)
_PARAM = re.compile(r":([a-zA-Z_][\w]*)")
_COMMENT = re.compile(r"--[^\n]*|/\*.*?\*/", re.S)
_TOKEN = re.compile(r"[a-zA-Z_][\w]*|\d+|[<>=!+\-*/(),;]")


def extract_tables(sql: str) -> set[str]:
    """Pull Banner-shape table identifiers out of FROM/JOIN clauses."""
    if not sql:
        return set()
    sql = html.unescape(sql)
    sql = _COMMENT.sub(" ", sql)
    tables: set[str] = set()
    for name in _FROM_OR_JOIN.findall(sql):
        name = name.lower().lstrip()
        if _BANNER_SHAPE.match(name):
            tables.add(name)
    for legacy in _COMMA_FROM.findall(sql):
        for part in legacy.split(","):
            part = part.strip().split()[0].split(".")[-1].lower()
            if _BANNER_SHAPE.match(part):
                tables.add(part)
    return tables


def extract_params(sql: str) -> set[str]:
    """Pull :main_/:lcl_/:dbn_ parameter names out of SQL."""
    if not sql:
        return set()
    return {m.lower() for m in _PARAM.findall(html.unescape(sql))}


_SQL_STOP = {
    "select", "from", "where", "and", "or", "as", "on", "group", "by",
    "order", "having", "is", "not", "null", "in", "between", "join",
    "left", "right", "inner", "outer", "full", "case", "when", "then",
    "else", "end", "asc", "desc", "with", "to_char", "to_date",
    "nvl", "decode", "sysdate", "trunc",
}


def _clean_sql(sql: str) -> str:
    """HTML-decode, lowercase, strip comments and string literals.

    Centralized so sql_token_bag and split_sql_clauses agree on
    'cleaned' text. Numeric literals are intentionally NOT stripped
    (a number like 9999 can be load-bearing in a WHERE clause).
    """
    if not sql:
        return ""
    s = html.unescape(sql).lower()
    s = _COMMENT.sub(" ", s)
    s = re.sub(r"'[^']*'", "''", s)
    return s


def _tokenize_clean(s: str) -> set[str]:
    """Tokenize an already-cleaned SQL fragment into a set of
    meaningful tokens (drops stopwords and 1-char tokens)."""
    return {t for t in _TOKEN.findall(s)
            if t not in _SQL_STOP and len(t) > 1}


def sql_token_bag(sql: str) -> set[str]:
    """Normalize SQL into a bag of meaningful tokens for shape comparison."""
    return _tokenize_clean(_clean_sql(sql))


_WHERE_RE = re.compile(r"\bwhere\b")
_GROUP_RE = re.compile(r"\bgroup\s+by\b")
_ORDER_RE = re.compile(r"\border\s+by\b")


def split_sql_clauses(sql: str) -> tuple[str, str, str]:
    """Split SQL into (select_text, where_text, order_text) at TOP-LEVEL
    keyword positions only. Subqueries inside parentheses are NOT split
    — they stay inside their enclosing clause.

    Heuristic for Argos DataBlocks (typically a single SELECT):
      - select_text: from start up to the first top-level WHERE / GROUP /
        ORDER. Includes FROM / JOIN so table shape is part of "shape".
      - where_text: from first top-level WHERE up to the next top-level
        GROUP BY / ORDER BY / end. GROUP BY and HAVING get bucketed
        here because they're predicate / aggregation logic.
      - order_text: from the LAST top-level ORDER BY to end.

    Returns three CLEANED text strings (lowercased, no comments, no
    string literals) ready for `_tokenize_clean`. Empty strings for
    clauses not present.
    """
    s = _clean_sql(sql)
    if not s:
        return "", "", ""
    depth = 0
    where_pos: int | None = None
    group_pos: int | None = None
    order_pos: int | None = None
    i = 0
    L = len(s)
    while i < L:
        c = s[i]
        if c == '(':
            depth += 1
            i += 1
            continue
        if c == ')':
            depth -= 1
            i += 1
            continue
        if depth == 0:
            if where_pos is None and _WHERE_RE.match(s, i):
                where_pos = i
            if group_pos is None and _GROUP_RE.match(s, i):
                group_pos = i
            if _ORDER_RE.match(s, i):
                # The LAST top-level ORDER BY wins — outer-statement
                # ordering is the contract that Reports observe.
                order_pos = i
        i += 1

    first_kw = min((p for p in (where_pos, group_pos, order_pos)
                    if p is not None), default=L)
    select_text = s[:first_kw]

    where_text = ""
    if where_pos is not None:
        next_after = min(
            (p for p in (group_pos, order_pos)
             if p is not None and p > where_pos),
            default=L,
        )
        where_text = s[where_pos:next_after]
    if group_pos is not None:
        # GROUP BY / HAVING bucket with WHERE — they're predicate /
        # aggregation logic, not "shape".
        gb_end = (order_pos if order_pos is not None
                  and order_pos > group_pos else L)
        where_text += " " + s[group_pos:gb_end]

    order_text = s[order_pos:] if order_pos is not None else ""
    return select_text, where_text, order_text


def extract_calc_refs(expression: str, available_columns: set[str]) -> set[str]:
    """Identifier tokens in a calc_field expression that match a column
    of this DataBlock.

    We HTML-decode, strip SQL comments, strip string literals, strip
    Argos parameter refs (`:main_FOO`, `:lcl_BAR.Code`), tokenize the
    rest, and intersect with the DataBlock's own column set. The
    intersection keeps us conservative — we only flag references we
    can tie to a real column, so Oracle keywords and bind variables
    don't pollute the frozen set.
    """
    if not expression:
        return set()
    s = html.unescape(expression).lower()
    s = _COMMENT.sub(" ", s)
    s = re.sub(r"'[^']*'", " ", s)
    # Strip Argos parameter refs (`:main_foo`, `:lcl_bar.code`, etc.)
    # before tokenizing — they're inputs, not column references.
    s = re.sub(r":[a-z_]\w*(?:\.[a-z_]+)?", " ", s)
    tokens = _TOKEN.findall(s)
    return {t for t in tokens if t in available_columns}


@dataclass
class Block:
    name: str
    tables: set[str]
    fields: set[str]
    visible_fields: set[str]    # the Report alias contract
    params: set[str]
    sql_tokens: set[str]
    sql_len: int
    consumers: set[str]         # Argos Reports that consume this DataBlock
    # v2.2 — calc-field reverse-index.
    calc_field_names: set[str] = field(default_factory=set)
    frozen_columns: set[str] = field(default_factory=set)
    # v2.3 — clause-split sub-bags. Subsets of sql_tokens partitioned by
    # which top-level clause they came from.
    select_tokens: set[str] = field(default_factory=set)
    where_tokens: set[str] = field(default_factory=set)
    order_tokens: set[str] = field(default_factory=set)


def _block_from_data(data: dict, fallback_name: str) -> Block:
    """Construct a Block from a parsed DataBlock JSON.

    Pulled out of load_blocks so the self-check can exercise the parse
    logic without touching disk.
    """
    name = data.get("name") or fallback_name
    sql = (data.get("sql_query") or "").strip()
    # Use both the tool's declared tables and our own SQL parse —
    # the tool's matched_tables is unreliable on large exports.
    tables_declared = {t.lower() for t in (data.get("tables") or [])
                       if _BANNER_SHAPE.match(t.lower() if t else "")}
    tables = tables_declared | extract_tables(sql)
    fields = {f.lower() for f in (data.get("fields") or []) if f}
    # visible_fields = the alias contract that Reports bind to.
    vf_raw = data.get("visible_fields") or []
    visible_fields = {v["field"].lower() for v in vf_raw
                      if isinstance(v, dict) and v.get("field")}
    params = extract_params(sql)
    # consumers = Argos Reports that reference this DataBlock by name.
    consumers = {r.strip() for r in (data.get("reports") or [])
                 if isinstance(r, str) and r.strip()}
    # v2.2 — calc-field reverse-index. Walk every calc_field's
    # `expression`, intersect identifier tokens with this block's
    # own columns. The result is `frozen_columns`: rename any of these
    # and a calc field on THIS DataBlock will break (and Reports that
    # bind the calc field's name will receive bad data).
    calc_fields_raw = data.get("calculated_fields") or []
    calc_field_names: set[str] = set()
    frozen_columns: set[str] = set()
    available_columns = fields | visible_fields
    for cf in calc_fields_raw:
        if not isinstance(cf, dict):
            continue
        cf_name = (cf.get("field") or "").strip().lower()
        if cf_name:
            calc_field_names.add(cf_name)
        expr = cf.get("expression") or ""
        frozen_columns |= extract_calc_refs(expr, available_columns)
    # v2.3 — split SQL into clause sub-bags so we can spot "same shape,
    # different population" (high select_sim + low where_sim).
    select_text, where_text, order_text = split_sql_clauses(sql)
    select_tokens = _tokenize_clean(select_text)
    where_tokens = _tokenize_clean(where_text)
    order_tokens = _tokenize_clean(order_text)
    return Block(
        name=name,
        tables=tables,
        fields=fields,
        visible_fields=visible_fields,
        params=params,
        sql_tokens=sql_token_bag(sql),
        sql_len=len(sql),
        consumers=consumers,
        calc_field_names=calc_field_names,
        frozen_columns=frozen_columns,
        select_tokens=select_tokens,
        where_tokens=where_tokens,
        order_tokens=order_tokens,
    )


def load_blocks() -> list[Block]:
    if not AI_DATA.is_dir():
        sys.exit(
            f"argos_tool ai_data not found at {AI_DATA}.\n"
            "Run argos_tool with --ai-ready first."
        )
    blocks: list[Block] = []
    for path in sorted(AI_DATA.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        blocks.append(_block_from_data(data, path.stem))
    return blocks


# ---------------------------------------------------------------------------
# TF-IDF over the SQL token corpus
# ---------------------------------------------------------------------------
def compute_idf(blocks: list[Block]) -> dict[str, float]:
    """Inverse document frequency for every SQL token in the corpus."""
    n = len(blocks)
    df: dict[str, int] = {}
    for b in blocks:
        for t in b.sql_tokens:
            df[t] = df.get(t, 0) + 1
    return {t: math.log((n + 1) / (d + 1)) + 1.0 for t, d in df.items()}


def tfidf_cosine(a: set[str], b: set[str], idf: dict[str, float]) -> float:
    """IDF-weighted cosine over presence vectors."""
    if not a or not b:
        return 0.0
    common = a & b
    if not common:
        return 0.0
    dot = sum(idf.get(t, 1.0) ** 2 for t in common)
    na = math.sqrt(sum(idf.get(t, 1.0) ** 2 for t in a))
    nb = math.sqrt(sum(idf.get(t, 1.0) ** 2 for t in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


# ---------------------------------------------------------------------------
# Jaccard, containment, subsumption
# ---------------------------------------------------------------------------
def jaccard(a: set, b: set) -> float:
    if not a and not b:
        return 0.0
    return len(a & b) / max(len(a | b), 1)


def containment(a: set, b: set) -> float:
    """|A intersect B| / min(|A|, |B|). 0 when either is empty."""
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))


def subsumption_label(a: Block, b: Block) -> str:
    if not a.tables or not b.tables:
        return ""
    inter = len(a.tables & b.tables)
    if inter == 0:
        return ""
    of_a = inter / len(a.tables)
    of_b = inter / len(b.tables)
    if of_a >= 0.95 and of_b >= 0.95:
        return f"equivalent tables ({inter})"
    if of_b >= 0.90 and of_a < 0.80:
        return f"{a.name} superset of {b.name}"
    if of_a >= 0.90 and of_b < 0.80:
        return f"{b.name} superset of {a.name}"
    return ""


# ---------------------------------------------------------------------------
# Pair scoring
# ---------------------------------------------------------------------------
@dataclass
class Pair:
    a: str
    b: str
    sql_sim: float
    table_j: float
    table_c: float
    field_j: float
    field_c: float
    param_j: float
    score: float
    a_tables: int
    b_tables: int
    common_tables: int
    # v2.1 — blast radius (consumers) and alias contract delta.
    a_consumers: int = 0
    b_consumers: int = 0
    total_consumers: int = 0
    alias_shared: int = 0
    alias_a_only: int = 0
    alias_b_only: int = 0
    # v2.2 — calc-field reverse-index.
    a_calc_fields: int = 0
    b_calc_fields: int = 0
    a_calc_at_risk: int = 0
    b_calc_at_risk: int = 0
    # v2.3 — clause-split similarities + consolidation-cost band.
    select_sim: float = 0.0
    where_sim: float = 0.0
    order_sim: float = 0.0
    merge_cost: float = 0.0
    cost_band: str = ""
    subsumption: str = ""
    cluster_id: int = 0


def compute_pair_cost(
    total_consumers: int,
    alias_delta: int,
    calc_at_risk: int,
    select_sim: float,
    where_sim: float,
) -> tuple[float, str]:
    """Combine v2.1/v2.2/v2.3 cost signals into a single number + band.

    Cost formula:
        cost = 1.0 * total_consumers
             + 0.5 * alias_delta            (alias_a_only + alias_b_only)
             + 2.5 * calc_at_risk           (a_calc_at_risk + b_calc_at_risk)
             + 5.0 * filter_divergence      (when select_sim >= 0.7)

    Filter divergence: when SELECT shape is aligned (>= 0.7) but WHERE
    shape isn't, consolidating requires pushing the divergent filter
    logic to the Report side. Penalty proportional to the gap. When
    SELECT itself is misaligned, the pair is just dissimilar, not a
    "same-shape-different-population" case.

    Bands (heuristic, tunable):
        low      cost < 5
        medium   5 <= cost < 20
        high     cost >= 20
    """
    filter_div = 0.0
    if select_sim >= 0.7 and where_sim < select_sim:
        filter_div = select_sim - where_sim
    cost = (1.0 * total_consumers
            + 0.5 * alias_delta
            + 2.5 * calc_at_risk
            + 5.0 * filter_div)
    if cost < 5:
        band = "low"
    elif cost < 20:
        band = "medium"
    else:
        band = "high"
    return cost, band


def score_pair(a: Block, b: Block, idf: dict[str, float]) -> Pair:
    sj = tfidf_cosine(a.sql_tokens, b.sql_tokens, idf)
    tj = jaccard(a.tables, b.tables)
    tc = containment(a.tables, b.tables)
    fj = jaccard(a.fields, b.fields)
    fc = containment(a.fields, b.fields)
    pj = jaccard(a.params, b.params)
    score = (0.40 * sj
             + 0.30 * max(tj, tc)
             + 0.20 * max(fj, fc)
             + 0.10 * pj)
    # v2.3 — clause-split similarities (same global IDF).
    select_sim = tfidf_cosine(a.select_tokens, b.select_tokens, idf)
    where_sim = tfidf_cosine(a.where_tokens, b.where_tokens, idf)
    order_sim = tfidf_cosine(a.order_tokens, b.order_tokens, idf)
    # v2.3 — consolidation-cost score combining all the cost signals.
    alias_delta_total = (len(a.visible_fields - b.visible_fields)
                         + len(b.visible_fields - a.visible_fields))
    a_calc_at_risk = len(a.frozen_columns - (b.fields | b.visible_fields))
    b_calc_at_risk = len(b.frozen_columns - (a.fields | a.visible_fields))
    merge_cost, cost_band = compute_pair_cost(
        total_consumers=len(a.consumers | b.consumers),
        alias_delta=alias_delta_total,
        calc_at_risk=a_calc_at_risk + b_calc_at_risk,
        select_sim=select_sim,
        where_sim=where_sim,
    )
    return Pair(
        a=a.name, b=b.name,
        sql_sim=sj,
        table_j=tj, table_c=tc,
        field_j=fj, field_c=fc,
        param_j=pj,
        score=score,
        a_tables=len(a.tables), b_tables=len(b.tables),
        common_tables=len(a.tables & b.tables),
        a_consumers=len(a.consumers),
        b_consumers=len(b.consumers),
        total_consumers=len(a.consumers | b.consumers),
        alias_shared=len(a.visible_fields & b.visible_fields),
        alias_a_only=len(a.visible_fields - b.visible_fields),
        alias_b_only=len(b.visible_fields - a.visible_fields),
        a_calc_fields=len(a.calc_field_names),
        b_calc_fields=len(b.calc_field_names),
        # Frozen columns on A that are NOT exposed by B at all (neither
        # as a base field nor as a visible field). If we dropped A, the
        # calc fields that depend on these columns would be orphans on
        # the B side — there's nothing on B to reconstruct them from.
        a_calc_at_risk=a_calc_at_risk,
        b_calc_at_risk=b_calc_at_risk,
        select_sim=select_sim,
        where_sim=where_sim,
        order_sim=order_sim,
        merge_cost=merge_cost,
        cost_band=cost_band,
        subsumption=subsumption_label(a, b),
    )


def find_candidates(blocks: list[Block], threshold: float,
                    min_tables: int, idf: dict[str, float]) -> list[Pair]:
    pairs: list[Pair] = []
    n = len(blocks)
    for i in range(n):
        a = blocks[i]
        if len(a.tables) < min_tables:
            continue
        for j in range(i + 1, n):
            b = blocks[j]
            if len(b.tables) < min_tables:
                continue
            if not (a.tables & b.tables):
                continue
            p = score_pair(a, b, idf)
            if p.score >= threshold:
                pairs.append(p)
    pairs.sort(key=lambda p: p.score, reverse=True)
    return pairs


# ---------------------------------------------------------------------------
# Transitive clustering via union-find
# ---------------------------------------------------------------------------
class UnionFind:
    def __init__(self, items):
        self.parent = {x: x for x in items}
        self.rank = {x: 0 for x in items}

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, x, y):
        rx, ry = self.find(x), self.find(y)
        if rx == ry:
            return
        if self.rank[rx] < self.rank[ry]:
            rx, ry = ry, rx
        self.parent[ry] = rx
        if self.rank[rx] == self.rank[ry]:
            self.rank[rx] += 1


def build_clusters(pairs: list[Pair]) -> tuple[dict[str, int], list[list[str]]]:
    if not pairs:
        return {}, []
    names: set[str] = set()
    for p in pairs:
        names.add(p.a)
        names.add(p.b)
    uf = UnionFind(names)
    for p in pairs:
        uf.union(p.a, p.b)
    groups: dict[str, list[str]] = {}
    for n in names:
        groups.setdefault(uf.find(n), []).append(n)
    clusters = sorted(
        [sorted(g) for g in groups.values() if len(g) >= 2],
        key=lambda g: (-len(g), g[0]),
    )
    name_to_id: dict[str, int] = {}
    for cid, group in enumerate(clusters, 1):
        for n in group:
            name_to_id[n] = cid
    return name_to_id, clusters


# ---------------------------------------------------------------------------
# Cluster aggregates (v2.1 — needs Block objects for consumers/aliases)
# ---------------------------------------------------------------------------
@dataclass
class ClusterStats:
    cluster_id: int
    size: int
    pair_count: int
    avg_score: float
    max_score: float
    total_consumers: int     # |union of members' consumers|
    alias_universe: int      # |union of members' visible_fields|
    alias_core: int          # |intersection of members' visible_fields|
    # v2.2 — calc-field reverse-index aggregates.
    total_calc_fields: int = 0      # sum of calc_field counts across members
    frozen_universe: int = 0        # |union of members' frozen_columns|
    # v2.3 — consolidation-cost aggregates.
    avg_pair_cost: float = 0.0      # mean across pairs in this cluster
    max_pair_cost: float = 0.0      # the most expensive pair in the cluster
    cost_band: str = ""             # band of the max_pair_cost (low/med/high)
    members: list[str] = field(default_factory=list)


def compute_cluster_stats(
    clusters: list[list[str]],
    pairs: list[Pair],
    name_to_block: dict[str, Block],
) -> list[ClusterStats]:
    out: list[ClusterStats] = []
    for cid, group in enumerate(clusters, 1):
        members_set = set(group)
        in_cluster = [p for p in pairs
                      if p.a in members_set and p.b in members_set]
        n = len(in_cluster)
        avg = (sum(p.score for p in in_cluster) / n) if n else 0.0
        mx = max((p.score for p in in_cluster), default=0.0)
        member_blocks = [name_to_block[m] for m in group if m in name_to_block]
        all_consumers: set[str] = set()
        all_aliases: set[str] = set()
        all_frozen: set[str] = set()
        core_aliases: set[str] | None = None
        total_calc_fields = 0
        for b in member_blocks:
            all_consumers |= b.consumers
            all_aliases |= b.visible_fields
            all_frozen |= b.frozen_columns
            total_calc_fields += len(b.calc_field_names)
            core_aliases = (b.visible_fields.copy() if core_aliases is None
                            else (core_aliases & b.visible_fields))
        # v2.3 — pair-level cost aggregates. The MAX pair cost (and its
        # band) tells you whether ONE problematic pair drags the cluster
        # into HIGH territory even when the rest are cheap.
        if in_cluster:
            costs = [p.merge_cost for p in in_cluster]
            avg_cost = sum(costs) / len(costs)
            max_cost = max(costs)
            if max_cost < 5:
                c_band = "low"
            elif max_cost < 20:
                c_band = "medium"
            else:
                c_band = "high"
        else:
            avg_cost = 0.0
            max_cost = 0.0
            c_band = ""
        out.append(ClusterStats(
            cluster_id=cid,
            size=len(group),
            pair_count=n,
            avg_score=avg,
            max_score=mx,
            total_consumers=len(all_consumers),
            alias_universe=len(all_aliases),
            alias_core=len(core_aliases or set()),
            total_calc_fields=total_calc_fields,
            frozen_universe=len(all_frozen),
            avg_pair_cost=avg_cost,
            max_pair_cost=max_cost,
            cost_band=c_band,
            members=group,
        ))
    return out


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------
def write_pairs_csv(pairs: list[Pair], top: int) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with CSV_OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "rank", "score", "cluster_id",
            "merge_cost", "cost_band",
            "datablock_a", "datablock_b",
            "sql_sim", "select_sim", "where_sim", "order_sim",
            "table_jaccard", "table_cont",
            "field_jaccard", "field_cont",
            "param_jaccard",
            "a_tables", "b_tables", "common_tables",
            "a_consumers", "b_consumers", "total_consumers",
            "alias_shared", "alias_a_only", "alias_b_only",
            "a_calc_fields", "b_calc_fields",
            "a_calc_at_risk", "b_calc_at_risk",
            "subsumption",
        ])
        for rank, p in enumerate(pairs[:top], 1):
            w.writerow([
                rank, f"{p.score:.3f}", p.cluster_id or "",
                f"{p.merge_cost:.2f}", p.cost_band,
                p.a, p.b,
                f"{p.sql_sim:.3f}", f"{p.select_sim:.3f}",
                f"{p.where_sim:.3f}", f"{p.order_sim:.3f}",
                f"{p.table_j:.3f}", f"{p.table_c:.3f}",
                f"{p.field_j:.3f}", f"{p.field_c:.3f}",
                f"{p.param_j:.3f}",
                p.a_tables, p.b_tables, p.common_tables,
                p.a_consumers, p.b_consumers, p.total_consumers,
                p.alias_shared, p.alias_a_only, p.alias_b_only,
                p.a_calc_fields, p.b_calc_fields,
                p.a_calc_at_risk, p.b_calc_at_risk,
                p.subsumption,
            ])


def write_clusters_csv(stats: list[ClusterStats]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with CLUSTERS_OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "cluster_id", "size", "pair_count",
            "avg_score", "max_score",
            "total_consumers", "alias_universe", "alias_core",
            "total_calc_fields", "frozen_universe",
            "avg_pair_cost", "max_pair_cost", "cost_band",
            "datablocks",
        ])
        for s in stats:
            w.writerow([
                s.cluster_id, s.size, s.pair_count,
                f"{s.avg_score:.3f}", f"{s.max_score:.3f}",
                s.total_consumers, s.alias_universe, s.alias_core,
                s.total_calc_fields, s.frozen_universe,
                f"{s.avg_pair_cost:.2f}", f"{s.max_pair_cost:.2f}",
                s.cost_band,
                "|".join(s.members),
            ])


def write_summary(
    pairs: list[Pair],
    cluster_stats: list[ClusterStats],
    orphans: list[str],
    top: int,
    n_blocks: int,
    threshold: float,
) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    L = lines.append
    L("# Argos DataBlock similarity candidates")
    L("")
    plural = "s" if len(cluster_stats) != 1 else ""
    L(f"Scanned **{n_blocks}** DataBlocks from the production Argos "
      f"export. Found **{len(pairs)}** pairs with similarity "
      f"score >= **{threshold}**, which fold into "
      f"**{len(cluster_stats)}** transitive consolidation cluster"
      f"{plural}. Also found **{len(orphans)}** orphan DataBlocks "
      f"(zero Report consumers — see bonus section below).")
    L("")
    L("## What's new in v2.1 + v2.2")
    L("")
    L("- **Blast radius** (v2.1) — every pair carries `a_consumers`, "
      "`b_consumers`, `total_consumers` (Reports a merge would touch). "
      "Every cluster carries `total_consumers`. Use BEFORE deciding.")
    L("- **Alias contract delta** (v2.1) — Argos late-binds Reports to "
      "DataBlocks by COLUMN NAME. Renames ripple into groupings, "
      "conditional print sections, calc fields, sorts. Per pair: "
      "`alias_shared`, `alias_a_only`, `alias_b_only`. Per cluster: "
      "`alias_universe` and `alias_core`.")
    L("- **Orphan DataBlocks** (v2.1) — zero-consumer DataBlocks "
      "listed below; deletable without breaking any Report.")
    L("- **Calc-field reverse-index** (v2.2) — parses every DataBlock's "
      "`calculated_fields[].expression` to discover which BASE columns "
      "each calc depends on (the `frozen_columns` set). Per pair: "
      "`a_calc_fields` / `b_calc_fields` (counts) and the key signal "
      "`a_calc_at_risk` / `b_calc_at_risk` — frozen columns present "
      "ONLY on that side. If `a_calc_at_risk` > 0, dropping A would "
      "orphan calc fields whose dependencies B can't supply. Per "
      "cluster: `total_calc_fields` and `frozen_universe`.")
    L("- **Clause-split SQL similarity** (v2.3) — `select_sim`, "
      "`where_sim`, `order_sim` per pair. The pattern `select_sim "
      "HIGH + where_sim LOW` means 'same shape, different population' "
      "— consolidating requires pushing filter logic to the Report.")
    L("- **Consolidation-cost score** (v2.3) — `merge_cost` (float) + "
      "`cost_band` (low / medium / high) combines all cost signals "
      "into one number. Per cluster: `avg_pair_cost`, `max_pair_cost`, "
      "and a cluster `cost_band`. The fastest filter to start "
      "consolidations: `cost_band = low`.")
    L("")
    L("## How to read this list")
    L("")
    L("Each pair scored above threshold. Multiple pairs that share "
      "members merge into one **cluster**. Clusters are not automatic "
      "merges — they need human review. Use `total_consumers` and "
      "`alias_universe - alias_core` as COST signals when deciding.")
    L("")
    L("Score weights (unchanged):")
    L("- `sql_sim` x 0.40 — TF-IDF cosine on normalized SQL tokens")
    L("- `max(table_jaccard, table_cont)` x 0.30 — table overlap")
    L("- `max(field_jaccard, field_cont)` x 0.20 — visible-field overlap")
    L("- `param_jaccard` x 0.10 — parameter-name overlap")
    L("")
    L("Pairs with high `sql_sim` AND high `table_*` AND low "
      "`alias_a_only + alias_b_only` AND low `total_consumers` are the "
      "cheapest, safest consolidation candidates. See "
      "[[D4_shared_datablocks]] for the consolidation pattern.")
    L("")

    # Orphan DataBlocks — bonus section.
    if orphans:
        L(f"## Bonus: orphan DataBlocks ({len(orphans)})")
        L("")
        L("These DataBlocks have ZERO Report consumers in the export — "
          "no Report references them. They can be retired without "
          "breaking any downstream report. Verify against the live "
          "Argos catalog (the export can lag) before deleting.")
        L("")
        for name in orphans[:30]:
            L(f"- {name}")
        if len(orphans) > 30:
            L(f"- ... (+{len(orphans) - 30} more — see full list when "
              "you re-run; cluster CSV has no entries for these)")
        L("")

    if cluster_stats:
        top_n = min(len(cluster_stats), 20)
        L(f"## Top {top_n} consolidation clusters")
        L("")
        L("| cls | size | pairs | avg score | consumers | aliases U/core | calc | frozen | cost (avg/max) | band | members |")
        L("|---|---|---|---|---|---|---|---|---|---|---|")
        for s in cluster_stats[:top_n]:
            preview = ", ".join(s.members[:4])
            if len(s.members) > 4:
                preview += f" ... (+{len(s.members) - 4} more)"
            L(f"| {s.cluster_id} | {s.size} | {s.pair_count} | "
              f"{s.avg_score:.3f} | {s.total_consumers} | "
              f"{s.alias_universe}/{s.alias_core} | "
              f"{s.total_calc_fields} | {s.frozen_universe} | "
              f"{s.avg_pair_cost:.1f}/{s.max_pair_cost:.1f} | "
              f"**{s.cost_band}** | {preview} |")
        L("")
    else:
        L("## Consolidation clusters")
        L("")
        L("No transitive clusters formed at the current threshold.")
        L("")

    L(f"## Top {min(top, len(pairs))} candidate pairs")
    L("")
    L("| # | score | cost | band | cls | sql | sel/whr | con | dA | risk A/B | A | B | hint |")
    L("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for rank, p in enumerate(pairs[:top], 1):
        cid = str(p.cluster_id) if p.cluster_id else "-"
        dA = p.alias_a_only + p.alias_b_only
        risk = f"{p.a_calc_at_risk}/{p.b_calc_at_risk}"
        sel_whr = f"{p.select_sim:.2f}/{p.where_sim:.2f}"
        hint = p.subsumption or ""
        L(f"| {rank} | {p.score:.3f} | {p.merge_cost:.1f} | "
          f"**{p.cost_band}** | {cid} | {p.sql_sim:.2f} | "
          f"{sel_whr} | "
          f"{p.total_consumers} | {dA} | {risk} | "
          f"{p.a} | {p.b} | {hint} |")
    L("")
    L("Pair columns: `cost` = combined consolidation-cost score. "
      "`band` = low / medium / high. `sel/whr` = clause-split "
      "similarities; sel high + whr low = same shape, different "
      "population. `con` = blast radius (distinct Reports). `dA` = "
      "total alias renames. `risk A/B` = calc-field dependencies "
      "orphaned if A (resp. B) is dropped.")
    L("")
    L("## Suggested next steps")
    L("")
    L("1. **Orphan section first** — if there are orphan DataBlocks, "
      "verify they really have no Report consumers in the live catalog "
      "and retire them. No risk, no harmonization, no testing burden.")
    L("2. **Filter the pairs CSV by `cost_band = low`** — those are "
      "the pairs the script believes are cheap consolidations: few "
      "Reports affected, few aliases to harmonize, no calc-field "
      "dependencies orphaned, no filter divergence. Start there.")
    L("2b. **For clusters: sort by `cost_band` then by `max_pair_cost`** "
      "— a cluster where `cost_band = high` but `avg_pair_cost` is "
      "low usually has ONE problematic pair dragging the whole group. "
      "Look at the pair-CSV rows tagged with that cluster_id to find "
      "the culprit; sometimes the cluster splits cleanly after "
      "excluding it.")
    L("3. **Filter pairs by `subsumption = 'A superset of B'` AND "
      "`alias_b_only = 0` AND `b_calc_at_risk = 0`** — those are the "
      "safest drop-the-subset moves: B's contract is fully a subset "
      "of A's AND none of B's calc fields depend on columns A lacks. "
      "Consumers of B can repoint to A without renames OR calc-field "
      "porting.")
    L("4. **For high-score / high-cost clusters**, push the divergent "
      "logic to the Report side (filters, sorts, formatting) and keep "
      "the DataBlock as a generic superset. The `D4_shared_datablocks` "
      "pattern (UNION ALL + discriminator) is the canonical recipe.")
    L("5. **Track in a backlog** — never merge without testing every "
      "consuming Report.")
    L("")
    L("## Caveats")
    L("")
    L("- **The script reads the EXPORT, not the live Argos catalog.** "
      "If the export is stale, consumer counts and orphan flags can "
      "lie. Re-run the export before acting on this list.")
    L("- **`consumers` counts Reports that bind by NAME** (Argos export "
      "convention). If two Reports share a name across folders the "
      "count may be off by a Report or two; check live for the few "
      "you're about to retire.")
    L("- **Cost weights are heuristic.** The `merge_cost` formula "
      "weights consumers x1, aliases x0.5, calc_at_risk x2.5, filter "
      "divergence x5. Bands at 5 / 20. These reflect one college's "
      "experience that calc-field orphans and filter pushdown are the "
      "expensive failure modes; another shop may want to tune.")
    L("- **Calc-field index covers DataBlock-side calc fields ONLY.** "
      "Argos Reports ALSO have their own calc fields, groupings, and "
      "conditional print sections that bind to DataBlock column names "
      "by string. Those live in the `.rpt` files, NOT in this export, "
      "so a column that this script declares safe to rename may still "
      "be referenced by a Report-side expression. Always read the "
      "Report's design before renaming any shared alias.")
    L("- **TF-IDF is corpus-dependent**: scores will drift as the "
      "export grows. Compare across runs of the same export only.")
    L("- **Threshold default 0.50** is a starting point. 0.70+ for "
      "high confidence; 0.30 to see borderline cases.")
    MD_OUT.write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------------------
# Self-check (smoke) — no production data needed
# ---------------------------------------------------------------------------
def _self_check() -> int:
    """Minimal property checks on the v2.1 logic. Run with --self-check."""
    # jaccard / containment.
    assert jaccard(set(), set()) == 0.0
    assert jaccard({"a"}, {"a"}) == 1.0
    assert jaccard({"a", "b"}, {"b", "c"}) == 1 / 3
    assert containment({"a", "b", "c"}, {"a", "b", "c", "d", "e"}) == 1.0
    assert containment(set(), {"a"}) == 0.0

    # subsumption.
    big = Block("BIG",
                {"spriden", "sgbstdn", "sfrstcr", "stvterm"},
                set(), set(), set(), set(), 0, set())
    small = Block("SMALL", {"spriden", "sgbstdn"},
                  set(), set(), set(), set(), 0, set())
    label = subsumption_label(big, small)
    assert "superset" in label and "BIG" in label and "SMALL" in label, label
    twin = Block("TWIN", big.tables.copy(),
                 set(), set(), set(), set(), 0, set())
    assert "equivalent" in subsumption_label(big, twin)

    # TF-IDF: partial-overlap on rare token should beat partial-overlap
    # on common token, holding the rest equal.
    corpus = [
        Block(f"B{i}", set(), set(), set(), set(),
              {"spriden_pidm", "sgbstdn_term_code", "rprawrd_aidy_code"},
              0, set())
        for i in range(50)
    ] + [
        Block("RAREa", set(), set(), set(), set(),
              {"spnaval_dorm_code", "spriden_pidm"}, 0, set()),
        Block("RAREb", set(), set(), set(), set(),
              {"spnaval_dorm_code", "spriden_pidm"}, 0, set()),
    ]
    idf = compute_idf(corpus)
    only_rare_a = {"spnaval_dorm_code", "fake_x"}
    only_rare_b = {"spnaval_dorm_code", "fake_y"}
    only_common_a = {"spriden_pidm", "fake_x"}
    only_common_b = {"spriden_pidm", "fake_y"}
    rare_partial = tfidf_cosine(only_rare_a, only_rare_b, idf)
    common_partial = tfidf_cosine(only_common_a, only_common_b, idf)
    assert rare_partial > common_partial, (rare_partial, common_partial)

    # Union-find clustering — transitive merge.
    p_ab = Pair("A", "B", 0.9, 0, 0, 0, 0, 0, 0.9, 0, 0, 0)
    p_bc = Pair("B", "C", 0.8, 0, 0, 0, 0, 0, 0.8, 0, 0, 0)
    p_de = Pair("D", "E", 0.7, 0, 0, 0, 0, 0, 0.7, 0, 0, 0)
    n2c, clusters = build_clusters([p_ab, p_bc, p_de])
    assert n2c["A"] == n2c["B"] == n2c["C"]
    assert n2c["D"] == n2c["E"]
    assert n2c["A"] != n2c["D"]
    assert sorted(len(c) for c in clusters) == [2, 3]

    # (v2.1) _block_from_data parses visible_fields and reports.
    b = _block_from_data({
        "name": "Test Block",
        "sql_query": "SELECT 1 FROM spriden",
        "fields": ["Pidm", "Last_Name", "Hidden"],
        "visible_fields": [
            {"field": "Pidm", "type": "field"},
            {"field": "Last_Name", "type": "field"},
        ],
        "reports": ["Report One", "Report Two", "Report Two"],
    }, "fallback")
    assert b.name == "Test Block"
    assert b.visible_fields == {"pidm", "last_name"}
    assert b.fields == {"pidm", "last_name", "hidden"}
    assert b.consumers == {"Report One", "Report Two"}  # dedup
    # Missing keys must default to empty sets, not crash.
    empty = _block_from_data({"sql_query": ""}, "stub")
    assert empty.visible_fields == set() and empty.consumers == set()

    # (v2.1) score_pair populates consumers and alias delta correctly.
    a_blk = Block("A", {"spriden"}, set(),
                  {"pidm", "last_name", "first_name"},
                  set(), set(), 0,
                  {"R1", "R2", "R3"})
    b_blk = Block("B", {"spriden"}, set(),
                  {"pidm", "last_name", "term_code"},
                  set(), set(), 0,
                  {"R2", "R4"})
    pp = score_pair(a_blk, b_blk, {})
    assert pp.a_consumers == 3 and pp.b_consumers == 2
    assert pp.total_consumers == 4   # union {R1, R2, R3, R4}
    assert pp.alias_shared == 2      # pidm, last_name
    assert pp.alias_a_only == 1      # first_name
    assert pp.alias_b_only == 1      # term_code

    # (v2.1) compute_cluster_stats aggregates union (not sum) of consumers
    # and correctly distinguishes universe vs core of aliases.
    c1 = Block("C1", set(), set(), {"a", "b", "c"},
               set(), set(), 0, {"R1", "R2"})
    c2 = Block("C2", set(), set(), {"a", "b", "d"},
               set(), set(), 0, {"R2", "R3"})
    c3 = Block("C3", set(), set(), {"a", "e"},
               set(), set(), 0, {"R3", "R4"})
    name_to_block = {"C1": c1, "C2": c2, "C3": c3}
    pair_c1_c2 = Pair("C1", "C2", 0.8, 0, 0, 0, 0, 0, 0.8, 0, 0, 0)
    pair_c2_c3 = Pair("C2", "C3", 0.7, 0, 0, 0, 0, 0, 0.7, 0, 0, 0)
    cs = compute_cluster_stats([["C1", "C2", "C3"]],
                               [pair_c1_c2, pair_c2_c3], name_to_block)
    assert len(cs) == 1
    s = cs[0]
    assert s.size == 3 and s.pair_count == 2
    assert s.total_consumers == 4    # |{R1, R2, R3, R4}|, not 2+2+2=6
    assert s.alias_universe == 5     # {a, b, c, d, e}
    assert s.alias_core == 1         # only {a} is in ALL three

    # (v2.2) calc-field reverse-index parsing.
    cf_block = _block_from_data({
        "name": "WithCalc",
        "sql_query": "SELECT spriden_first_name, spriden_last_name FROM spriden",
        "fields": ["spriden_first_name", "spriden_last_name"],
        "visible_fields": [
            {"field": "spriden_first_name"},
            {"field": "spriden_last_name"},
            {"field": "FullName"},   # calc field, only in visible
        ],
        "calculated_fields": [{
            "field": "FullName",
            "type": "calculated",
            "expression": "spriden_last_name || ', ' || spriden_first_name",
        }],
    }, "fb")
    assert cf_block.calc_field_names == {"fullname"}
    # Both base columns are referenced in the expression -> frozen.
    assert cf_block.frozen_columns == {
        "spriden_first_name", "spriden_last_name"}, cf_block.frozen_columns

    # Argos params must NOT pollute frozen_columns.
    param_block = _block_from_data({
        "name": "WithParam",
        "fields": ["x", "y"],
        "visible_fields": [{"field": "Computed"}],
        "calculated_fields": [{
            "field": "Computed",
            "expression": "case when x = :main_FOO.Code then y end",
        }],
    }, "fb")
    assert param_block.frozen_columns == {"x", "y"}, param_block.frozen_columns

    # (v2.2) score_pair populates a_calc_at_risk correctly.
    # A has calc field depending on {x, y}. B exposes only {x}. Drop A
    # and the calc field that needs `y` is orphaned -> a_calc_at_risk = 1.
    a2 = Block("A2", set(), {"x", "y"}, {"x", "y", "FullA"},
               set(), set(), 0, set(),
               calc_field_names={"fulla"},
               frozen_columns={"x", "y"})
    b2 = Block("B2", set(), {"x"}, {"x"},
               set(), set(), 0, set(),
               calc_field_names=set(),
               frozen_columns=set())
    pp2 = score_pair(a2, b2, {})
    assert pp2.a_calc_fields == 1
    assert pp2.b_calc_fields == 0
    assert pp2.a_calc_at_risk == 1   # `y` is in a.frozen but not in b
    assert pp2.b_calc_at_risk == 0

    # (v2.2) cluster aggregates total_calc_fields and frozen_universe.
    cs2 = compute_cluster_stats(
        [["A2", "B2"]],
        [Pair("A2", "B2", 0.9, 0, 0, 0, 0, 0, 0.9, 0, 0, 0)],
        {"A2": a2, "B2": b2})
    assert cs2[0].total_calc_fields == 1   # only A2 has a calc
    assert cs2[0].frozen_universe == 2     # union {x, y}

    # (v2.3) split_sql_clauses respects paren depth.
    sql_simple = ("SELECT pidm, name FROM spriden "
                  "WHERE active = 1 ORDER BY name")
    sel, whr, ord_ = split_sql_clauses(sql_simple)
    assert "pidm" in sel and "spriden" in sel
    assert "active" in whr
    assert "name" in ord_

    # Nested SELECT inside parens must NOT confuse the outer clause split.
    # The inner WHERE belongs to the subquery, not the outer SELECT.
    sql_nested = ("SELECT pidm, (SELECT y FROM t2 WHERE z = 1) AS sub "
                  "FROM t1 WHERE x = 1 ORDER BY pidm")
    sel2, whr2, ord2 = split_sql_clauses(sql_nested)
    # Inner WHERE z=1 should be inside select_text (part of the subquery),
    # outer WHERE x=1 should be in where_text. The first top-level WHERE
    # is the outer one.
    assert "x" in whr2 and "=1" in whr2.replace(" ", "")
    # And the inner WHERE z=1 must NOT have leaked into the outer where.
    assert " z " not in whr2
    # Both the inner subquery tokens AND the outer SELECT tokens land
    # in the select_text bucket — that's expected.
    assert "t1" in sel2
    # Outer ORDER BY pidm should land in the order bucket.
    assert "pidm" in ord2

    # (v2.3) clause sims behave as expected when SELECT matches but
    # WHERE diverges -> "same shape, different population".
    same_select_diff_where_a = Block(
        "A3", set(), set(), set(), set(), set(), 0, set(),
        select_tokens={"pidm", "name", "spriden"},
        where_tokens={"term_code", "201610"},
    )
    same_select_diff_where_b = Block(
        "B3", set(), set(), set(), set(), set(), 0, set(),
        select_tokens={"pidm", "name", "spriden"},
        where_tokens={"aidy_code", "2526"},
    )
    pp3 = score_pair(same_select_diff_where_a, same_select_diff_where_b, {})
    assert pp3.select_sim > 0.99   # identical SELECT tokens
    assert pp3.where_sim < 0.01    # disjoint WHERE tokens
    # Filter divergence ~= 1.0 should drive cost up via the 5.0 weight.
    assert pp3.merge_cost >= 5.0, pp3.merge_cost

    # (v2.3) compute_pair_cost bands.
    assert compute_pair_cost(2, 0, 0, 1.0, 1.0)[1] == "low"
    assert compute_pair_cost(10, 5, 0, 1.0, 1.0)[1] == "medium"
    assert compute_pair_cost(30, 0, 0, 1.0, 1.0)[1] == "high"
    # calc_at_risk dominates: 5 orphan calc deps -> 12.5 cost alone.
    assert compute_pair_cost(0, 0, 5, 1.0, 1.0)[1] == "medium"
    # Filter divergence pushes a small pair into medium.
    cost_fd, band_fd = compute_pair_cost(2, 0, 0, 1.0, 0.0)
    assert cost_fd >= 5.0 and band_fd in ("medium", "high"), (cost_fd, band_fd)

    print("[OK] argos_similarity v2.3 self-check passed")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--threshold", type=float, default=0.50,
                    help="minimum score to include (0-1, default 0.50)")
    ap.add_argument("--top", type=int, default=200,
                    help="emit top N pairs (default 200)")
    ap.add_argument("--min-tables", type=int, default=2,
                    help="skip blocks with fewer source tables")
    ap.add_argument("--self-check", action="store_true",
                    help="run internal property tests and exit")
    args = ap.parse_args()

    if args.self_check:
        return _self_check()

    print(f"Loading DataBlocks from {AI_DATA} ...")
    blocks = load_blocks()
    print(f"  loaded {len(blocks)} DataBlocks")

    # Orphans: zero Report consumers in the export.
    orphans = sorted(b.name for b in blocks if not b.consumers)
    print(f"  orphan DataBlocks (zero consumers): {len(orphans)}")

    # Consumer distribution diagnostic.
    consumer_counts = sorted(len(b.consumers) for b in blocks)
    if consumer_counts:
        max_c = consumer_counts[-1]
        mean_c = sum(consumer_counts) / len(consumer_counts)
        print(f"  consumer distribution: max {max_c}, mean {mean_c:.1f}")

    # v2.2 — calc-field distribution diagnostic.
    cf_total = sum(len(b.calc_field_names) for b in blocks)
    cf_blocks = sum(1 for b in blocks if b.calc_field_names)
    frozen_total = sum(len(b.frozen_columns) for b in blocks)
    print(f"  calc_fields: {cf_total} across {cf_blocks} DataBlocks "
          f"({frozen_total} total frozen-column references)")

    print("Computing TF-IDF over SQL token corpus ...")
    idf = compute_idf(blocks)
    common = sorted(idf.items(), key=lambda kv: kv[1])[:10]
    print("  most common tokens (low IDF): "
          + ", ".join(f"{t}({w:.2f})" for t, w in common))

    print(f"Scoring pairs (threshold={args.threshold}, "
          f"min_tables={args.min_tables}) ...")
    pairs = find_candidates(blocks, args.threshold, args.min_tables, idf)
    print(f"  found {len(pairs)} pairs above threshold")

    print("Building transitive clusters ...")
    name_to_id, clusters = build_clusters(pairs)
    for p in pairs:
        p.cluster_id = name_to_id.get(p.a, 0)
    name_to_block = {b.name: b for b in blocks}
    cluster_stats = compute_cluster_stats(clusters, pairs, name_to_block)
    print(f"  formed {len(clusters)} clusters of size >= 2")
    if cluster_stats:
        sizes = [s.size for s in cluster_stats]
        max_consumers = max(s.total_consumers for s in cluster_stats)
        print(f"  cluster sizes: max {max(sizes)}, "
              f"mean {sum(sizes)/len(sizes):.1f}")
        print(f"  cluster blast radius: max {max_consumers} Reports "
              "touched by a single cluster")

    # v2.3 — cost band distribution (per pair and per cluster).
    pair_bands: dict[str, int] = {}
    for p in pairs:
        pair_bands[p.cost_band] = pair_bands.get(p.cost_band, 0) + 1
    cluster_bands: dict[str, int] = {}
    for s in cluster_stats:
        cluster_bands[s.cost_band] = cluster_bands.get(s.cost_band, 0) + 1
    print(f"  pair cost bands:    "
          + ", ".join(f"{k or 'n/a'}={v}"
                      for k, v in sorted(pair_bands.items())))
    print(f"  cluster cost bands: "
          + ", ".join(f"{k or 'n/a'}={v}"
                      for k, v in sorted(cluster_bands.items())))

    write_pairs_csv(pairs, args.top)
    write_clusters_csv(cluster_stats)
    write_summary(pairs, cluster_stats, orphans,
                  args.top, len(blocks), args.threshold)
    print(f"  pairs CSV    -> {CSV_OUT}")
    print(f"  clusters CSV -> {CLUSTERS_OUT}")
    print(f"  summary MD   -> {MD_OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
