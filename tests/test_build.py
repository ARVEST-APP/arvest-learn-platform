"""python3 -I tests/test_build.py: the EAD reading of tools/build_pictoria.py, on a small EAD."""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tools"))
import build_pictoria as B

EAD = """<?xml version="1.0" encoding="UTF-8"?>
<ead xmlns:xlink="http://www.w3.org/1999/xlink"><eadheader><eadid>FRAN_IR_TEST</eadid>
<filedesc><titlestmt><titleproper>Fonds d'essai</titleproper></titlestmt></filedesc></eadheader>
<archdesc level="fonds"><did><unittitle>Fonds</unittitle></did><dsc>
 <c id="root"><did><unittitle>Photographies</unittitle><unitid type="cote-de-consultation">F/2/1</unitid></did>
  <c id="dep"><did><unittitle><geogname>Oise</geogname></unittitle></did>
   <c id="p1"><did><unittitle> Boran.  - La plage </unittitle><unitdate normal="1935-09-01/1935-09-30">[septembre 1935]</unitdate></did>
     <scopecontent><p>Auteur : M. Henrot</p></scopecontent>
     <daogrp><daoloc href="http://x/siv/media/FRAN_IR_TEST/p1/FRAN_0001_0001_L"/></daogrp>
     <controlaccess><geogname>Boran (Oise)</geogname><persname>Henrot</persname><subject>plage</subject></controlaccess></c>
   <c id="p2"><did><unittitle>Dossier</unittitle><unitdate>1790-1795</unitdate></did>
     <dao xlink:href="FRAN_0001_0002_L"/><dao xlink:href="FRAN_0001_0003_L"/>
     <c id="p2a"><did><unittitle>Pièce</unittitle></did><dao xlink:href="FRAN_0001_0004_L"/></c></c>
  </c></c></dsc></archdesc></ead>"""

with tempfile.TemporaryDirectory() as d:
    path = pathlib.Path(d) / "export.action"
    path.write_text(EAD, encoding="utf-8")
    eadid, title, recs = B.read_finding_aid(path)
assert eadid == "FRAN_IR_TEST" and title == "Fonds d'essai", (eadid, title)
by = {r["i"]: r for r in recs}
assert set(by) == {"p1", "p2", "p2a"}, set(by)                     # containers without images are not records
assert by["p1"]["t"] == "Boran. - La plage"
assert by["p1"]["y"] == [1935, 1935] and by["p1"]["d"] == "[septembre 1935]"
assert by["p1"]["c"] == "F/2/1"                                     # the call number comes down from above
assert by["p1"]["m"] == ["FRAN_0001_0001_L"]
assert by["p1"]["g"] == ["Boran (Oise)"] and by["p1"]["h"] == ["Henrot"] and by["p1"]["s"] == ["plage"]
assert by["p2"]["m"] == ["FRAN_0001_0002_L", "FRAN_0001_0003_L"]   # a child's images stay the child's
assert by["p2"]["y"] == [1790, 1795]
assert by["p2a"]["p"] == ["Photographies", "Oise", "Dossier"]
B.trim_shared_levels(recs)
assert "p" not in by["p1"] and by["p2a"]["p"] == ["Dossier"]   # levels all share go
print("ok")

# The corpus rules: keep (the 1751 inventories), sequence bounds (dossiers linking their first image).
recs = [{"t": "Inventaire après décès de X", "y": [1751, 1751]}, {"t": "Bail", "y": [1751, 1751], "s": []},
        {"t": "Acte", "y": [1751, 1751], "s": ["inventaire apres deces"]}, {"t": "Inventaire après décès de Y", "y": [1752, 1752]}]
assert [r["t"] for r in B.kept(recs, {"year": 1751, "subject": "inventaire après décès"})] == ["Inventaire après décès de X", "Acte"]
seq = [{"a": "I", "m": ["FRAN_0451_000008_L"]}, {"a": "I", "m": ["FRAN_0451_000020_L"]},
       {"a": "I", "m": ["FRAN_0451_009000_L"]}, {"a": "J", "m": ["FRAN_0451_009001_L"]}]
B.sequence_bounds(seq)
assert seq[0]["b"] == 12                # up to the next dossier's first image
assert "b" not in seq[1]                 # the next one is too far (another campaign): no bound
assert "b" not in seq[2] and "b" not in seq[3]   # last of its finding aid
lapie = B.range_records({"ranges": [{"label": "Somme", "albums": "1PH/C/139", "prefix": "FRAN_0242", "from": 8225, "to": 8227}]})
assert [r["m"][0] for r in lapie] == ["FRAN_0242_08225_L", "FRAN_0242_08226_L", "FRAN_0242_08227_L"] and lapie[0]["p"] == ["Somme"]
print("rules ok")
