"""FSA / OWI photographs (Library of Congress) -> data/collections/fsa/corpus/<id>.json + index.json

    python3 -I tools/build_fsa.py

Reads the loc.gov JSON pages saved by hand (sources/fsa/LINKS.md) in sources/fsa/downloaded_sources/:
`<corpus>.json`, or several pages in `<corpus>/*.json`. Nothing here touches the network: the
Library of Congress answers scripts with a robot check.

Only photographs free to use are kept: not access-restricted, rights "No known restrictions"
(not "…images copied from other sources may be restricted"), with a full-size image.
Records use the short keys of tools/build_pictoria.py, plus `u` (the record's page) and `tn`
(a smaller image, for thumbnails).
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCES = ROOT / "sources" / "fsa" / "downloaded_sources"
OUT = ROOT / "data" / "collections" / "fsa" / "corpus"
CATALOGUE = ROOT / "data" / "collections" / "fsa" / "corpora.json"

SIZE = re.compile(r"(?:_150px\.jpg|t\.gif|r\.jpg|v\.jpg)(?:#.*)?$")


def rights_of(r):
    item = r.get("item") or {}
    v = item.get("rights_advisory") or item.get("rights") or ""
    return (v[0] if isinstance(v, list) and v else v) or ""


def free(r):
    """Free to use: the Library's own flags and rights statement say so."""
    if r.get("access_restricted"):
        return False
    rights = rights_of(r)
    return rights.startswith("No known restrictions") and "copied from other sources" not in rights


def image(r, kind):
    """The record's image: "v" 1024 px, "r" 640 px (loc.gov lists them in image_url)."""
    for u in r.get("image_url") or []:
        u = u.split("#")[0]
        if u.endswith(f"{kind}.jpg") and not u.endswith("_150px.jpg"):
            return u
    return None


SMALL = {"of", "and", "the", "on", "in", "de", "du", "la", "le"}


def title_case(s):
    words = s.split(" ")
    return " ".join(w if (n and w in SMALL) else w[:1].upper() + w[1:] for n, w in enumerate(words))


def photographer(name):
    """"lange, dorothea" -> "Dorothea Lange"."""
    last, _, first = name.partition(", ")
    return title_case(f"{first} {last}".strip())


def first(v):
    """loc.gov gives some fields as a string, others as a list of strings."""
    return (v[0] if v else None) if isinstance(v, list) else v


def years(text):
    found = [int(y) for y in re.findall(r"\b(18\d\d|19\d\d)\b", text or "")]
    return [min(found), max(found)] if found else None


def record(r):
    item = r.get("item") or {}
    big = image(r, "v") or image(r, "r")
    if not big:
        return None
    date = item.get("created_published") or r.get("date") or ""
    if isinstance(date, list):
        date = date[0] if date else ""
    date = str(date).rstrip(".")
    states = [title_case(s) for s in r.get("location_state") or []]
    cities = [title_case(s) for s in r.get("location_city") or []]
    out = {
        "i": str(item.get("control_number") or r["id"].rstrip("/").split("/")[-1]),
        "u": r.get("url") or r["id"],
        "t": first(item.get("title")) or first(r.get("title")) or "",
        "d": date,
        "y": years(date),
        "c": first(item.get("call_number")) or first(r.get("shelf_id")) or "",
        "p": [p for p in (states[:1] + cities[:1])],
        "g": [p["title"] for p in item.get("place") or [] if p.get("title")],
        "h": [photographer(c) for c in r.get("contributor") or []],
        "s": item.get("subjects") or [],
        "n": " ".join(n for n in item.get("notes") or [] if n.startswith(("Title from", "Caption", "Photographer's caption"))),
        "m": [big],
        "tn": image(r, "r") or big,
    }
    return {k: v for k, v in out.items() if v not in (None, "", [])}


def pages(corpus_id):
    one = SOURCES / f"{corpus_id}.json"
    many = sorted((SOURCES / corpus_id).glob("*.json")) if (SOURCES / corpus_id).is_dir() else []
    return ([one] if one.exists() else []) + many


def main():
    catalogue = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    index = {}
    for c in catalogue["corpora"]:
        files = pages(c["id"])
        if not files:
            print(f"{c['id']}: nothing saved yet")
            continue
        seen, records, refused, total = set(), [], 0, 0
        for f in files:
            data = json.loads(f.read_text(encoding="utf-8"))
            total = max(total, (data.get("pagination") or {}).get("of") or 0)
            for r in data.get("results") or []:
                if r.get("id") in seen:
                    continue
                seen.add(r.get("id"))
                rec = record(r) if free(r) else None
                if rec:
                    records.append(rec)
                else:
                    refused += 1
        text = json.dumps({"records": records}, ensure_ascii=False, separators=(",", ":"))
        (OUT / f"{c['id']}.json").write_text(text, encoding="utf-8")
        index[c["id"]] = {"records": len(records), "with_images": len(records), "images": len(records),
                          "finding_aids": 0, "missing": 0, "kb": round(len(text.encode()) / 1024),
                          "saved": len(seen), "total": total, "left_out": refused}
        print(f"{c['id']}: {len(seen)} saved of {total}, {len(records)} kept, {refused} left out (rights or no image)")
    (OUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
