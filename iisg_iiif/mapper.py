"""Manifest link -> schema.org triples, built from the handle alone.

A record's viewer link names its manifest by handle
(``https://hdl.handle.net/10622/{id}?locatt=view:manifest``), and IISG
derives both the manifest's own IRI and its thumbnail from that same id:

    <record> iisgv:iiifManifest <https://access.iisg.amsterdam/iiif/presentation/{id}/manifest> ;
             sdo:thumbnailUrl   <https://access.iisg.amsterdam/iiif/image/{id}/full/200,/0/default.jpg> .

    <manifest> a sdo:MediaObject ;
               sdo:encodingFormat "application/ld+json;profile=\"http://iiif.io/api/presentation/3/context.json\"" ;
               sdo:position 2 .   # only when the source gives an order (biblio's 856s)

So nothing is fetched: a IIIF viewer fetches the manifest, and the images,
itself when someone opens the item. Both patterns were checked against
every manifest an earlier version of this pipeline harvested (63,368 from
the finding aids) and against biblio's, and all matched.

Design decisions:
  - The manifest's own IRI (on access.iisg.amsterdam) rather than the
    handle: it's what the manifest calls itself, and it resolves without a
    hdl.handle.net redirect.
  - For images whose public copy is capped (Pictoright, restricted), the
    image server redirects the thumbnail to the capped variant, which is
    still at least 200 px wide, so the same thumbnail URL works for all.
  - Page-level data (each scan's image, its pixel size, the page order)
    is only in the manifest itself, and isn't mapped. The git tag
    ``manifest-harvest`` is the last version that harvested it.
"""
from __future__ import annotations

import re

from rdflib import RDF, Literal, URIRef

from .prefixes import IISGV, SDO

MANIFEST_FORMAT = 'application/ld+json;profile="http://iiif.io/api/presentation/3/context.json"'
MANIFEST = "https://access.iisg.amsterdam/iiif/presentation/{id}/manifest"
THUMBNAIL = "https://access.iisg.amsterdam/iiif/image/{id}/full/200,/0/default.jpg"

_HANDLE = re.compile(r"^https?://hdl\.handle\.net/10622/([^?#\s]+)")


def handle_id(manifest_url: str) -> str | None:
    """``https://hdl.handle.net/10622/COLL00357.2?locatt=view:manifest`` -> ``COLL00357.2``."""
    m = _HANDLE.match(manifest_url)
    return m.group(1) if m else None


def map_link(record: str, manifest_url: str, position: int | None = None) -> list[str]:
    """The N-Triples lines for one record's manifest link; empty if it isn't an IISG handle.

    ``position`` is the manifest's place among its record's manifests (a
    multi-volume work's volumes), when the source records one."""
    hid = handle_id(manifest_url)
    if hid is None:
        return []
    r, m = URIRef(record), URIRef(MANIFEST.format(id=hid))
    triples = [
        (r, IISGV.iiifManifest, m),
        (r, SDO.thumbnailUrl, URIRef(THUMBNAIL.format(id=hid))),
        (m, RDF.type, SDO.MediaObject),
        (m, SDO.encodingFormat, Literal(MANIFEST_FORMAT)),
    ]
    if position is not None:
        triples.append((m, SDO.position, Literal(position)))
    return [f"{s.n3()} {p.n3()} {o.n3()} .\n" for s, p, o in triples]
