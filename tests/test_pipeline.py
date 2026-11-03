from rdflib import RDF, Graph, Literal, URIRef

from iisg_iiif import cli
from iisg_iiif.links import ManifestLink, iter_manifest_links
from iisg_iiif.mapper import MANIFEST_FORMAT, handle_id, map_link
from iisg_iiif.prefixes import IISGV, SDO

RECORD = URIRef("https://iisg.amsterdam/id/collection/COLL00357#2")
HANDLE = "https://hdl.handle.net/10622/COLL00357.2?locatt=view:manifest"
MANIFEST = URIRef("https://access.iisg.amsterdam/iiif/presentation/COLL00357.2/manifest")
THUMBNAIL = URIRef("https://access.iisg.amsterdam/iiif/image/COLL00357.2/full/200,/0/default.jpg")
ITEM = URIRef("https://iisg.amsterdam/id/item/978601")
ITEM_HANDLE = "https://hdl.handle.net/10622/N30051001508412?locatt=view:manifest"

VIEWER = "https://access.iisg.amsterdam/universalviewer/#?manifest="
FINDINGAID_NT = f"""\
<{RECORD}> <https://schema.org/name> "Mustafa Bas" .
<{RECORD}> <https://schema.org/contentUrl> <{VIEWER}{HANDLE}> .
<{RECORD}> <https://schema.org/contentUrl> <{VIEWER}{HANDLE}> .
<https://iisg.amsterdam/id/collection/COLL00357> <https://schema.org/contentUrl> <https://example.org/not-a-viewer> .
"""
BIBLIO_NT = f"""\
<{VIEWER}{ITEM_HANDLE}> <https://schema.org/position> "2"^^<http://www.w3.org/2001/XMLSchema#integer> .
<{ITEM}> <https://schema.org/contentUrl> <{VIEWER}{ITEM_HANDLE}> .
<{ITEM}#x> <https://schema.org/contentUrl> <{VIEWER}https://example.org/manifest.json> .
"""


def test_links_are_read_from_findingaid_nt_and_deduplicated(tmp_path):
    nt = tmp_path / "findingaid.nt"
    nt.write_text(FINDINGAID_NT)
    assert list(iter_manifest_links([nt])) == [ManifestLink(str(RECORD), HANDLE, None)]


def test_link_positions_are_picked_up_wherever_they_are_in_the_file(tmp_path):
    nt = tmp_path / "biblio.nt"
    nt.write_text(BIBLIO_NT)  # the position line comes before its link
    assert ManifestLink(str(ITEM), ITEM_HANDLE, 2) in list(iter_manifest_links([nt]))


def test_handle_id():
    assert handle_id(HANDLE) == "COLL00357.2"
    assert handle_id(ITEM_HANDLE) == "N30051001508412"
    assert handle_id("https://example.org/manifest.json") is None


def test_map_link():
    g = Graph().parse(data="".join(map_link(str(RECORD), HANDLE)), format="nt")
    assert set(g) == {
        (RECORD, IISGV.iiifManifest, MANIFEST),
        (RECORD, SDO.thumbnailUrl, THUMBNAIL),
        (MANIFEST, RDF.type, SDO.MediaObject),
        (MANIFEST, SDO.encodingFormat, Literal(MANIFEST_FORMAT)),
    }


def test_map_link_skips_non_handles():
    assert map_link(str(RECORD), "https://example.org/manifest.json") == []


def test_cli_end_to_end(tmp_path):
    findingaid, biblio = tmp_path / "findingaid.nt", tmp_path / "biblio.nt"
    findingaid.write_text(FINDINGAID_NT)
    biblio.write_text(BIBLIO_NT)
    out = tmp_path / "iiif.nt"
    assert cli.main(["--links-from", str(findingaid), "--links-from", str(biblio),
                     "--links-from", str(tmp_path / "missing.nt"), "--out", str(out)]) == 0
    g = Graph().parse(out, format="nt")
    assert (RECORD, IISGV.iiifManifest, MANIFEST) in g
    assert (ITEM, SDO.thumbnailUrl,
            URIRef("https://access.iisg.amsterdam/iiif/image/N30051001508412/full/200,/0/default.jpg")) in g
    assert (URIRef("https://access.iisg.amsterdam/iiif/presentation/N30051001508412/manifest"),
            SDO.position, Literal(2)) in g
    assert g.value(MANIFEST, SDO.position) is None  # findingaid-etl gives no order
    assert len(g) == 9  # two records x four triples, one position; the non-handle link is skipped
    assert not out.with_name("iiif.nt.tmp").exists()
