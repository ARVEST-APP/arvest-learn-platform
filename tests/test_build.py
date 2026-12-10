"""python3 -I tests/test_build.py: the EAD reading of tools/build_data.py, on a small EAD."""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tools"))
import build_data as B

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
