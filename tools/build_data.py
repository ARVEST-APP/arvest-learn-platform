"""Turn the Archives nationales' finding aids (EAD XML) into the page's data.

    python3 -I tools/build_data.py     # sources/ead/**/*.xml -> data/corpus/<id>.json + index.json

Each EAD file is recognised by its own <eadid> (FRAN_IR_…), never by its file name, so the
files can be saved under whatever name the browser gives them. Which corpus a finding aid
belongs to is in data/corpora.json (`irs`). Files of no corpus are listed and skipped.

Nothing here touches the network: the files are downloaded by hand (sources/LINKS.md).

A record is a <c> that holds images of its own (<dao>, <daoloc>) or that has no <c> under it.
Its path is the titles of the <c> above it, with the levels every record of the finding aid
shares left out (the fonds itself, a single series). Written per record, in short keys:

    i   the <c>'s id (with `a`, its address on the AN site)
    a   the finding aid (FRAN_IR_…)
    t   title                 d   date as written         y   [first year, last year] or null
    c   call number (cote)    p   path (list of titles)   n   note (scope and content)
    g   places                h   people (persnames, corpnames)
    s   subjects (subject, genreform, function, occupation)
    m   image names (FRAN_0528_0054_L…: the page makes the address)
"""
import json
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCES = ROOT / "sources" / "ead"
OUT = ROOT / "data" / "corpus"
CATALOGUE = ROOT / "data" / "corpora.json"

C_TAG = re.compile(r"^c(\d\d)?$")
YEAR = re.compile(r"(?<!\d)(\d{4})(?!\d)")
NOTE_MAX = 600


def local(tag):
    """The tag without its namespace ({urn:isbn:1-931666-22-9}c -> c)."""
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def text(node):
    if node is None:
        return ""
    return re.sub(r"\s+", " ", "".join(node.itertext())).strip()


def child(node, name):
    for c in node:
        if local(c.tag) == name:
            return c
    return None


def children(node, name):
    return [c for c in node if local(c.tag) == name]


def is_c(node):
    return bool(C_TAG.match(local(node.tag)))


def attr(node, name):
    """An attribute, with or without a namespace (href, xlink:href)."""
    for k, v in node.attrib.items():
        if local(k) == name:
            return v
    return None


def years(date_node):
    """[first, last] from @normal ("1933-01-01/1938-12-31") or the text, else None."""
    if date_node is None:
        return None
    found = [int(y) for y in YEAR.findall(attr(date_node, "normal") or text(date_node))]
    found = [y for y in found if 1000 <= y <= 2100]
    return [min(found), max(found)] if found else None


def image_names(c):
    """Image names held by this <c> itself (not its children)."""
    names = []
    for node in own_iter(c):
        if local(node.tag) in ("dao", "daoloc"):
            href = attr(node, "href") or ""
            name = href.rstrip("/").rsplit("/", 1)[-1]
            if name and name not in names:
                names.append(name)
    return names


def own_iter(c):
    """The nodes of this <c>, its own children <c> left out."""
    stack = list(c)
    while stack:
        node = stack.pop(0)
        if is_c(node):
            continue
        yield node
        stack[0:0] = list(node)


def access_points(c):
    places, people, subjects = [], [], []
    for node in own_iter(c):
        tag = local(node.tag)
        value = text(node)
        if not value:
            continue
        if tag == "geogname":
            places.append(value)
        elif tag in ("persname", "corpname", "famname"):
            people.append(value)
        elif tag in ("subject", "genreform", "function", "occupation"):
            subjects.append(value)
    dedupe = lambda xs: list(dict.fromkeys(xs))
    return dedupe(places), dedupe(people), dedupe(subjects)


def call_number(did):
    ids = children(did, "unitid") if did is not None else []
    for u in ids:
        if (attr(u, "type") or "").startswith("cote"):
            return text(u)
    return text(ids[0]) if ids else ""


def read_finding_aid(path):
    """(ir id, title, records) of one EAD file."""
    tree = ET.parse(path)
    root = tree.getroot()
    eadid = text(next((n for n in root.iter() if local(n.tag) == "eadid"), None))
    title = text(next((n for n in root.iter() if local(n.tag) == "titleproper"), None))
    archdesc = next((n for n in root.iter() if local(n.tag) == "archdesc"), None)
    dsc = child(archdesc, "dsc") if archdesc is not None else None
    records = []

    def walk(c, path, inherited_cote):
        did = child(c, "did")
        title = text(child(did, "unittitle")) if did is not None else ""
        cote = call_number(did) or inherited_cote
        kids = [k for k in c if is_c(k)]
        images = image_names(c)
        if images or not kids:
            note = text(child(c, "scopecontent"))
            if len(note) > NOTE_MAX:
                note = note[: NOTE_MAX - 1].rstrip() + "…"
            places, people, subjects = access_points(c)
            date = child(did, "unitdate") if did is not None else None
            rec = {"i": c.get("id") or "", "a": eadid, "t": title or "(sans titre)", "d": text(date),
                   "y": years(date), "c": cote, "p": list(path), "n": note,
                   "g": places, "h": people, "s": subjects, "m": images}
            records.append({k: v for k, v in rec.items() if v not in ("", [], None)})
        for k in kids:
            walk(k, path + [title] if title else path, cote)

    if dsc is not None:
        for c in dsc:
            if is_c(c):
                walk(c, [], "")
    return eadid, title, records


def trim_shared_levels(records):
    """Leave out the leading path levels that every record shares (the fonds, a lone series)."""
    while records and all(r.get("p") for r in records):
        first = records[0]["p"][0]
        if any(r["p"][0] != first for r in records):
            break
        for r in records:
            r["p"] = r["p"][1:]
            if not r["p"]:
                del r["p"]


def main():
    catalogue = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    corpus_of = {ir["id"]: c["id"] for c in catalogue["corpora"] for ir in c["irs"]}
    found = {}
    files = sorted(p for p in SOURCES.rglob("*") if p.is_file() and p.suffix.lower() in (".xml", ".action", ""))
    for path in files:
        try:
            eadid, title, records = read_finding_aid(path)
        except ET.ParseError as e:
            print(f"  not EAD (skipped): {path.name}: {e}")
            continue
        if eadid not in corpus_of:
            print(f"  in no corpus (skipped): {eadid} {title[:70]}  [{path.name}]")
            continue
        if eadid in found:
            print(f"  twice (kept the first): {eadid}  [{path.name}]")
            continue
        trim_shared_levels(records)
        found[eadid] = (corpus_of[eadid], title, records)

    OUT.mkdir(parents=True, exist_ok=True)
    built = {}
    for corpus in catalogue["corpora"]:
        aids = [(ir, found[ir["id"]]) for ir in corpus["irs"] if ir["id"] in found]
        target = OUT / f"{corpus['id']}.json"
        if not aids:
            if target.exists():
                target.unlink()
            continue
        records = [r for _, (_, _, recs) in aids for r in recs]
        data = {"id": corpus["id"],
                "finding_aids": [{"id": ir["id"], "title": title, "records": len(recs)} for ir, (_, title, recs) in aids],
                "missing": [ir["id"] for ir in corpus["irs"] if ir["id"] not in found],
                "records": records}
        target.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        with_images = sum(1 for r in records if r.get("m"))
        images = sum(len(r.get("m", [])) for r in records)
        built[corpus["id"]] = {"records": len(records), "with_images": with_images, "images": images,
                               "finding_aids": len(aids), "missing": len(data["missing"]),
                               "kb": target.stat().st_size // 1024}
        print(f"{corpus['id']}: {len(aids)}/{len(corpus['irs'])} finding aids, {len(records)} records "
              f"({with_images} with images, {images} images), {target.stat().st_size // 1024} KB")
    (OUT / "index.json").write_text(json.dumps(built, ensure_ascii=False, indent=1), encoding="utf-8")
    if not found:
        print("No finding aid found in sources/ead/: download them first (sources/LINKS.md).")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
