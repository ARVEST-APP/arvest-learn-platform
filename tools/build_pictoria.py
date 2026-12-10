"""Turn the Archives nationales' finding aids (EAD XML) into the page's data.

    python3 -I tools/build_pictoria.py   # sources/pictoria/**/*.xml -> data/collections/pictoria/corpus/<id>.json + index.json

Each EAD file is recognised by its own <eadid> (FRAN_IR_…), never by its file name, so the
files can be saved under whatever name the browser gives them. Which corpus a finding aid
belongs to is in data/collections/pictoria/corpora.json (`irs`). Files of no corpus are listed and skipped.

Nothing here touches the network: the files are downloaded by hand (sources/pictoria/LINKS.md).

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
SOURCES = ROOT / "sources" / "pictoria"     # downloaded_sources/…: every XML below
OUT = ROOT / "data" / "collections" / "pictoria" / "corpus"
CATALOGUE = ROOT / "data" / "collections" / "pictoria" / "corpora.json"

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


def fold(text):
    """Lower case, no accents: for matching a corpus's `keep` rule."""
    import unicodedata
    t = unicodedata.normalize("NFD", str(text or ""))
    return re.sub(r"\s+", " ", "".join(c for c in t if not unicodedata.combining(c))).lower().strip()


def kept(records, rule):
    """The records a corpus keeps (corpora.json `keep`): {"year": 1751, "subject": "inventaire après décès"}
    keeps those whose dates include the year and whose title or subjects say the subject."""
    if not rule:
        return records
    year, subject = rule.get("year"), fold(rule.get("subject"))
    out = []
    for r in records:
        if year is not None and not (r.get("y") and r["y"][0] <= year <= r["y"][1]):
            continue
        if subject and subject not in fold(" ".join([r.get("t", "")] + r.get("s", []))):
            continue
        out.append(r)
    return out


NUMBERED = re.compile(r"^(.*_)(\d+)(_L)$")


def sequence_bounds(records):
    """For dossiers that link only their first image (corpora.json `pages: "sequence"`): `b`, the most
    images a dossier can have, up to the next dossier's first image (same series, same finding aid,
    at most 400 on). Without a next one close enough, no bound: the page stops at the first image
    missing."""
    by_aid = {}
    for r in records:
        if r.get("m"):
            by_aid.setdefault(r["a"], []).append(r)
    for rs in by_aid.values():
        firsts = []
        for r in rs:
            m = NUMBERED.match(r["m"][0])
            firsts.append((m.group(1), int(m.group(2))) if m else None)
        for n, (r, f) in enumerate(zip(rs, firsts)):
            if not f:
                continue
            following = [g for g in firsts[n + 1:] if g and g[0] == f[0] and g[1] > f[1]]
            if following and following[0][1] - f[1] <= 400:
                r["b"] = following[0][1] - f[1]


def range_records(corpus):
    """Records made from the image ranges the Archives nationales gave (corpora.json `ranges`), for a
    corpus whose images no finding aid lists (Lapie): one record per image, no notice of its own."""
    out = []
    for g in corpus["ranges"]:
        for n in range(g["from"], g["to"] + 1):
            name = f"{g['prefix']}_{n:05d}"
            out.append({"i": name, "t": f"{g['label']}, vue {n:05d}", "d": "1955-1965", "y": [1955, 1965],
                        "c": g["albums"], "p": [g["label"]], "m": [name + "_L"]})
    return out


def write(corpus, data, records, aids_found, built):
    target = OUT / f"{corpus['id']}.json"
    target.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    with_images = sum(1 for r in records if r.get("m"))
    images = sum(len(r.get("m", [])) for r in records)
    built[corpus["id"]] = {"records": len(records), "with_images": with_images, "images": images,
                           "finding_aids": aids_found, "missing": len(data["missing"]),
                           "kb": target.stat().st_size // 1024}
    print(f"{corpus['id']}: {aids_found}/{len(corpus['irs'])} finding aids, {len(records)} records "
          f"({with_images} with images, {images} images linked), {target.stat().st_size // 1024} KB")


def main():
    catalogue = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    corpus_of = {ir["id"]: c["id"] for c in catalogue["corpora"] for ir in c["irs"]
                 if c.get("status") not in ("awaiting", "external") and not c.get("ranges")}
    found = {}
    files = sorted(p for p in SOURCES.rglob("*") if p.is_file() and p.suffix.lower() in (".xml", ".action"))
    for path in files:
        try:
            eadid, title, records = read_finding_aid(path)
        except ET.ParseError as e:
            print(f"  not EAD (skipped): {path.name}: {e}")
            continue
        if eadid not in corpus_of:
            continue
        if eadid in found:
            continue
        found[eadid] = (corpus_of[eadid], title, records)

    OUT.mkdir(parents=True, exist_ok=True)
    built = {}
    for corpus in catalogue["corpora"]:
        target = OUT / f"{corpus['id']}.json"
        if corpus.get("ranges"):
            records = range_records(corpus)
            write(corpus, {"id": corpus["id"], "finding_aids": [], "missing": [], "records": records}, records, 0, built)
            continue
        aids = [(ir, found[ir["id"]]) for ir in corpus["irs"] if ir["id"] in found]
        if not aids:
            if target.exists():
                target.unlink()
            continue
        listed, records = [], []
        for ir, (_, title, recs) in aids:
            recs = kept(recs, corpus.get("keep"))
            trim_shared_levels(recs)
            listed.append({"id": ir["id"], "title": title, "records": len(recs)})
            records += recs
        if corpus.get("pages") == "sequence":
            sequence_bounds(records)
        data = {"id": corpus["id"], "finding_aids": listed,
                "missing": [ir["id"] for ir in corpus["irs"] if ir["id"] not in found], "records": records}
        write(corpus, data, records, len(aids), built)
    (OUT / "index.json").write_text(json.dumps(built, ensure_ascii=False, indent=1), encoding="utf-8")
    if not found:
        print("No finding aid found under sources/: download them first (sources/pictoria/LINKS.md).")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
