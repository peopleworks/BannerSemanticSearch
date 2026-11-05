#!/usr/bin/env python3
"""
Banner Schema Search - Static Site Builder

Reads Banner table_info.txt and field_info.txt, builds a TF-IDF search index,
and generates a self-contained HTML application for searching the schema.

Usage:
    python build.py --data <path_to_data_dir> --output <output_dir>
    python build.py  # uses defaults

Requirements:
    pip install jinja2
"""

import argparse
import sys
import time
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.parser import parse_all
from src.categorizer import categorize_tables
from src.indexer import build_index
from src.relationships import build_relationships
from src.generator import generate_site


def main():
    parser = argparse.ArgumentParser(
        description='Banner Schema Search - Static Site Builder'
    )
    parser.add_argument(
        '--data', '-d',
        default=str(PROJECT_ROOT / 'data'),
        help='Directory containing table_info.txt and field_info.txt'
    )
    parser.add_argument(
        '--output', '-o',
        default=str(PROJECT_ROOT / 'docs'),
        help='Output directory for generated site'
    )
    #  docs/ IS the public site (bss.peopleworksservices.com). The column-trap file
    #  is a null profile of this college's real data: not PII, but an institutional
    #  fingerprint, and it has no business on a public page. The TECHNIQUE ships in
    #  data/security_cases.txt; the MEASUREMENTS stay home. Public is the default so
    #  that forgetting the flag leaks nothing.
    parser.add_argument(
        '--internal',
        action='store_true',
        help='Embed measured column traps (data/column_facts.txt). Internal builds ONLY '
             '- never for the published site.'
    )
    args = parser.parse_args()

    #  The one command that would leak everything: --internal aimed at docs/, which IS
    #  the published site. Refuse it. There is no legitimate reason to do this, and the
    #  gitignore cannot save us here because docs/ is tracked on purpose.
    if args.internal and Path(args.output).resolve() == (PROJECT_ROOT / 'docs').resolve():
        print('\n  REFUSED: --internal writes measured institutional data (null profiles), and\n'
              '           docs/ is the PUBLIC site (bss.peopleworksservices.com).\n\n'
              '           For the internal build:  python build_internal.py\n'
              '           For the public site:     python build.py\n')
        raise SystemExit(2)

    print('=' * 60)
    print('  Banner Schema Search - Build')
    print('=' * 60)

    start_time = time.time()

    # Step 1: Parse data files
    print(f'\n[1/4] Parsing data files from: {args.data}')
    tables = parse_all(args.data)
    #  Before indexing, so the search index follows: the public build leaves local objects out,
    #  the internal build restores the institution's column comments.
    from src import public_scrub
    public_scrub.schema(tables, internal=args.internal)
    total_cols = sum(len(t.columns) for t in tables.values())
    print(f'       Found {len(tables)} tables/views with {total_cols:,} columns')

    # Step 2: Categorize tables
    print('\n[2/4] Categorizing tables by Banner module...')
    module_summary = categorize_tables(tables)
    for mod_name, info in sorted(module_summary.items(), key=lambda x: -x[1]['count']):
        print(f'       {mod_name:25s} {info["count"]:5d} objects')

    # Step 3: Build search index
    print('\n[3/5] Building BM25 search index...')
    index_result = build_index(tables)
    print(f'       Indexed {index_result["total_docs"]:,} documents')
    print(f'       {len(index_result["idf"]):,} unique tokens in vocabulary')
    print(f'       {len(index_result["index"]):,} tokens in inverted index')

    # Step 4: Build relationships
    print(f'\n[4/6] Building table relationships...')
    relationships = build_relationships(tables, args.data)

    # Step 5: Validate Banner Lego catalog against schema
    print(f'\n[5/6] Validating Banner Lego catalog columns...')
    try:
        from scripts.validate_lego_catalog import load_schema, validate as validate_lego
        lego_schema = load_schema()
        lego_status = validate_lego(lego_schema)
        if lego_status != 0:
            print('       [ERROR] Banner Lego catalog has invalid column references. '
                  'Fix the blocks above before the build can continue.')
            sys.exit(lego_status)
    except ImportError:
        print('       (validator not available — skipping)')

    # Step 6: Generate site
    template_dir = str(PROJECT_ROOT / 'templates')
    print(f'\n[6/6] Generating site to: {args.output}')
    print(f'       Build type: {"INTERNAL (embeds measured column traps)" if args.internal else "PUBLIC (no measured data)"}')
    output_file = generate_site(
        tables=tables,
        module_summary=module_summary,
        index_result=index_result,
        relationships=relationships,
        template_dir=template_dir,
        output_dir=args.output,
        internal=args.internal,
    )

    elapsed = time.time() - start_time
    file_size = Path(output_file).stat().st_size
    size_mb = file_size / (1024 * 1024)

    print(f'\n{"=" * 60}')
    print(f'  Build complete in {elapsed:.1f}s')
    print(f'  Output: {output_file}')
    print(f'  Size: {size_mb:.1f} MB')
    print(f'{"=" * 60}')
    print(f'\n  Open in browser: file:///{output_file.replace(chr(92), "/")}')
    print()


if __name__ == '__main__':
    main()
