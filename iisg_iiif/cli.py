"""Command-line entry point: ``python -m iisg_iiif.cli``.

Reads manifest links out of findingaid-etl's and biblio-etl's N-Triples
(``--links-from``) and writes each record's IIIF manifest and thumbnail as
schema.org N-Triples to ``--out`` (see mapper.py). Makes no requests.
Output is written to a temporary file and only moved into place once the
run finishes, so a crashed run never leaves a half-written graph where the
triplestore would pick it up.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .links import iter_manifest_links
from .mapper import map_link

THIS_REPO = Path(__file__).resolve().parent.parent
DEFAULT_OUT = THIS_REPO / "data" / "iiif.nt"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="IISG IIIF manifest links -> schema.org N-Triples")
    parser.add_argument("--links-from", type=Path, action="append", required=True,
                        help="N-Triples file to read manifest links from (findingaid-etl's "
                             "findingaid.nt, biblio-etl's biblio.nt); repeatable")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT,
                        help=f"output N-Triples path (default: {DEFAULT_OUT.relative_to(THIS_REPO)})")
    args = parser.parse_args(argv)

    # A missing source (say biblio-etl has never produced output on this box)
    # shouldn't stop the others' manifests from being linked.
    sources = [p for p in args.links_from if p.exists()]
    for path in sorted(set(args.links_from) - set(sources)):
        print(f"warning: --links-from file not found, skipped: {path}", file=sys.stderr)
    if not sources:
        parser.error("none of the --links-from files exist")

    stats = {"records": 0, "not a handle": 0, "triples": 0}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    tmp_out = args.out.with_name(args.out.name + ".tmp")
    with tmp_out.open("w", encoding="utf-8") as out:
        for link in iter_manifest_links(sources):
            lines = map_link(link.record, link.manifest_url, link.position)
            if not lines:
                stats["not a handle"] += 1
                print(f"  not an IISG handle, skipped: {link.manifest_url}", file=sys.stderr)
                continue
            stats["records"] += 1
            stats["triples"] += len(lines)
            out.writelines(lines)
    tmp_out.replace(args.out)

    print(", ".join(f"{k}: {v}" for k, v in stats.items()))
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
