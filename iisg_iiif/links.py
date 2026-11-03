"""Find each record's IIIF manifest, by reading it out of another
pipeline's N-Triples output rather than harvesting EAD and MARC a second time.

findingaid-etl emits, for every component with a ``manifest``-labeled
``<daoloc>``::

    <https://iisg.amsterdam/id/collection/COLL00357#2>
        <https://schema.org/contentUrl>
        <https://access.iisg.amsterdam/universalviewer/#?manifest=https://hdl.handle.net/10622/COLL00357.2?locatt=view:manifest> .

biblio-etl emits the same shape from MARC 856 for digitised catalogue
items (``<https://iisg.amsterdam/id/item/978601>``), plus the link's place
among the item's 856s, since RDF keeps no order between them::

    <https://access.iisg.amsterdam/universalviewer/#?manifest=...> <https://schema.org/position> "2"^^<...#integer> .

The record IRI is what this pipeline attaches its triples to; the part
after ``manifest=`` is the manifest URL.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Iterator, NamedTuple

from .prefixes import SDO, UNIVERSAL_VIEWER_PREFIX

_LINE = re.compile(
    r"^<([^>]+)> <" + re.escape(str(SDO.contentUrl)) + r"> <"
    + re.escape(UNIVERSAL_VIEWER_PREFIX) + r"([^>]+)> \.\s*$"
)
_POSITION = re.compile(
    r"^<" + re.escape(UNIVERSAL_VIEWER_PREFIX) + r"([^>]+)> <" + re.escape(str(SDO.position))
    + r"> \"(\d+)\"(?:\^\^<[^>]+>)? \.\s*$"
)


class ManifestLink(NamedTuple):
    record: str  # the findingaid-etl or biblio-etl subject IRI
    manifest_url: str
    position: int | None = None  # among the record's manifests, when the source gives one


def iter_manifest_links(paths: list[Path]) -> Iterator[ManifestLink]:
    """Yield each distinct (record, manifest) pair across ``paths``, in file order.

    A plain line scan rather than an rdflib parse: findingaid.nt is ~600 MB,
    and only these two line shapes matter here. A position can come before
    or after its link in the file, so the links are collected first (about
    a hundred thousand, a few tens of MB) and yielded once every file has
    been read.
    """
    links: dict[tuple[str, str], None] = {}
    positions: dict[str, int] = {}
    for path in paths:
        with path.open(encoding="utf-8") as f:
            for line in f:
                if UNIVERSAL_VIEWER_PREFIX not in line:
                    continue
                m = _LINE.match(line)
                if m:
                    links[(m.group(1), m.group(2))] = None
                    continue
                m = _POSITION.match(line)
                if m:
                    positions[m.group(1)] = int(m.group(2))
    for record, manifest_url in links:
        yield ManifestLink(record, manifest_url, positions.get(manifest_url))
