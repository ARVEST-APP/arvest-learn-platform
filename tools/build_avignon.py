"""Festival d'Avignon collection: Pina Bausch's Café Müller -> data/collections/avignon/corpus/

    python3 -I tools/build_avignon.py
    python3 -I tools/build_avignon.py --programmes <folder>   # first: copy the programme scans in

From sources/avignon/cafe-muller.json (kept by hand). `--programmes` takes a folder of scans
(<id>/<id>_page_N.png, as in ARVEST-APP/arvest-workshops resources/imgs/programmes) and writes
them as JPEGs (1600 px at most) and thumbnails in data/collections/avignon/media/, which the
site serves; it needs Pillow. Nothing here reads the network.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SPEC = ROOT / "sources" / "avignon" / "cafe-muller.json"
OUT = ROOT / "data" / "collections" / "avignon"
MEDIA = OUT / "media" / "programmes"
MEDIA_URL = "data/collections/avignon/media/programmes"   # relative to the site: the page makes it absolute for Arvest
PEOPLE = ["Pina Bausch", "Tanztheater Wuppertal"]


def page_no(p):
    return int(re.search(r"_page_(\d+)", p.name).group(1))


def import_programmes(folder):
    from PIL import Image
    spec = json.loads(SPEC.read_text())
    for prog in spec["programmes"]:
        src = pathlib.Path(folder) / prog["id"]
        dst = MEDIA / prog["id"]
        (dst / "thumbnails").mkdir(parents=True, exist_ok=True)
        pages = sorted(src.glob(f"{prog['id']}_page_*.png"), key=page_no)
        for p in pages:
            with Image.open(p) as im:
                im = im.convert("RGB")
                big = im.copy()
                big.thumbnail((1600, 1600))
                big.save(dst / f"{p.stem}.jpg", quality=82, optimize=True, progressive=True)
                if page_no(p) == 1:
                    im.thumbnail((400, 400))
                    im.save(dst / "thumbnails" / f"{p.stem}.jpg", quality=80, optimize=True)
        print(f"{prog['id']}: {len(pages)} pages")


def years(date):
    return [int(y) for y in re.findall(r"\b(1[89]\d\d|20\d\d)\b", date or "")][:1]


def build():
    spec = json.loads(SPEC.read_text())
    corpora = {}

    corpora["excerpts"] = [{
        "i": e["id"], "k": "excerpts",
        "t": f"{e['scene']} · {e['production']} ({e['date']})" + (f" [{e['part']}]" if e.get("part") else ""),
        "d": e["date"], "y": years(e["date"]), "p": [e["scene"], e["production"]], "h": PEOPLE,
        "n": spec["scenes"][e["scene"]] + " Excerpt prepared for the Arvest workshops (Rennes 2 University).",
        "m": [e["thumbnail"]], "tn": e["thumbnail"], "v": e["video"], "u": e["video"],
    } for e in spec["excerpts"]]

    corpora["recordings"] = [{
        "i": r["id"], "k": "recordings", "t": r["title"], "d": r.get("date", ""), "y": years(r.get("date")),
        "p": [r["channel"]], "h": PEOPLE, "g": [r["production"]] if r.get("production") else [],
        "n": f"Published on YouTube by {r['channel']}.",
        "m": [f"https://i.ytimg.com/vi/{r['id']}/hqdefault.jpg"], "tn": f"https://i.ytimg.com/vi/{r['id']}/hqdefault.jpg",
        "v": f"https://www.youtube.com/watch?v={r['id']}", "u": f"https://www.youtube.com/watch?v={r['id']}",
    } for r in spec["recordings"]]

    progs = []
    for p in spec["programmes"]:
        pages = sorted((MEDIA / p["id"]).glob(f"{p['id']}_page_*.jpg"), key=page_no)
        if not pages:
            print(f"{p['id']}: no pages in {MEDIA / p['id']}: run with --programmes first", file=sys.stderr)
            continue
        progs.append({
            "i": p["id"], "k": "programmes", "t": f"Programme · {p['title']}", "d": p["date"], "y": years(p["date"]),
            "p": [p["place"]], "g": [p["place"]], "h": PEOPLE, "s": [p["language"]] if p.get("language") else [],
            "n": f"{len(pages)} pages" + (f", in {p['language']}" if p.get("language") else "") + ". Scanned for the Arvest workshops (Rennes 2 University).",
            "m": [f"{MEDIA_URL}/{p['id']}/{x.name}" for x in pages],
            "tn": f"{MEDIA_URL}/{p['id']}/thumbnails/{pages[0].name}",
            "u": f"https://github.com/ARVEST-APP/arvest-workshops/tree/main/resources/imgs/programmes/{p['id']}",
        })
    corpora["programmes"] = progs

    (OUT / "corpus").mkdir(parents=True, exist_ok=True)
    index = {}
    for cid, records in corpora.items():
        text = json.dumps({"records": records}, ensure_ascii=False, separators=(",", ":"))
        (OUT / "corpus" / f"{cid}.json").write_text(text + "\n", encoding="utf-8")
        index[cid] = {"records": len(records), "with_images": len(records), "images": sum(len(r["m"]) for r in records),
                      "finding_aids": 0, "missing": 0, "kb": max(1, len(text) // 1024)}
        print(f"{cid}: {len(records)} records")
    (OUT / "corpus" / "index.json").write_text(json.dumps(index, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if "--programmes" in sys.argv:
        import_programmes(sys.argv[sys.argv.index("--programmes") + 1])
    build()
