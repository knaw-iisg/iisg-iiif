# iisg-iiif

Links IISG's digitised records to their [IIIF](https://iiif.io/) manifest
and a thumbnail, as schema.org RDF: everything a IIIF viewer (Universal
Viewer, Mirador, ...) needs to open an item, and a thumbnail to show it
in a list. It works for the
[findingaid-etl](https://github.com/knaw-iisg/findingaid-etl) and
[biblio-etl](https://github.com/knaw-iisg/biblio-etl) records.

Both pipelines already emit each record's manifest, but only wrapped in a
Universal Viewer link (`sdo:contentUrl <https://access.iisg.amsterdam/universalviewer/#?manifest=https://hdl.handle.net/10622/{id}?locatt=view:manifest>`;
findingaid-etl from EAD `<daoloc>`, biblio-etl from MARC 856). This
pipeline turns that into a plain manifest IRI and a thumbnail, both built
from the handle's `{id}`. **It makes no requests**: a viewer fetches the
manifest, and the images, itself when someone opens the item.

## Public instance

This pipeline's output is one of the graphs merged into the public
knowledge graph at **https://kb.zijdeman.nl** (SPARQL:
**https://sparql.zijdeman.nl**), in the named graph
`https://iisg.amsterdam/graph/iiif` -- see
[iisg-kg-etl](https://github.com/knaw-iisg/iisg-kg-etl) and
[triplestore](https://github.com/knaw-iisg/triplestore).

## Setup

```bash
python -m venv .venv && .venv/bin/pip install -e '.[test]'
```

## Usage

```bash
.venv/bin/python -m iisg_iiif.cli \
    --links-from ../iisg-kg-etl/output/findingaid.nt \
    --links-from ../iisg-kg-etl/output/biblio.nt
```

Each `--links-from` is another pipeline's N-Triples output, which it scans
for those viewer links; a missing file is skipped with a warning. Output
goes to `data/iiif.nt` unless you pass `--out`. It takes about a minute
for all ~118k records.

## What it produces

```turtle
<https://iisg.amsterdam/id/collection/COLL00357#2>
    iisgv:iiifManifest <https://access.iisg.amsterdam/iiif/presentation/COLL00357.2/manifest> ;
    sdo:thumbnailUrl   <https://access.iisg.amsterdam/iiif/image/COLL00357.2/full/200,/0/default.jpg> .

<https://access.iisg.amsterdam/iiif/presentation/COLL00357.2/manifest>
    a sdo:MediaObject ;
    sdo:encodingFormat "application/ld+json;profile=\"http://iiif.io/api/presentation/3/context.json\"" .
```

To open a record in a viewer, hand it the `iisgv:iiifManifest` IRI, e.g.
`https://access.iisg.amsterdam/universalviewer/#?manifest={manifest}`.
A catalogue item digitised in parts (the volumes of a multi-volume work)
has one manifest per part; each gets `sdo:position` (1, 2, ...) in the
order the catalogue lists them, carried over from biblio-etl's MARC 856
links. Finding-aid records have one manifest each, so theirs get none.

The thumbnail is 200 px wide; the same IIIF Image API URL gives other
sizes by changing `200,` (e.g. `400,`). For images whose public copy is
capped (Pictoright, restricted), the image server redirects to the capped
version by itself.

Both URL patterns were checked against every manifest an earlier version
of this pipeline harvested in full (63,368 finding-aid manifests) and
against biblio's; all matched. That version also mapped each page's
image, pixel size and access level; it's kept as the git tag
`manifest-harvest`, in case page-level data is ever needed. Access levels
for catalogue items are in biblio-etl's graph (MARC 542 $m).

## Tests

```bash
.venv/bin/python -m pytest
```
