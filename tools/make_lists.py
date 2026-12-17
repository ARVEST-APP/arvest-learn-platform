"""Example lists for "Add a list to Arvest" (import.html, the add-a-list notebook) -> data/lists/

    python3 -I tools/make_lists.py

Each list names records of Arvest Learn's collections, in one of the forms a participant would have
(the identifier a record's card shows, a saved image's file name, a mix of collections), with Data
columns drawn from the records' own descriptions: what a participant could have noted by hand.
Run after rebuilding a collection; data/lists/index.json describes them for the page.
"""
import csv
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "collections"
OUT = ROOT / "data" / "lists"
SEP = " | "
MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


def records(collection, corpus):
    return json.loads((DATA / collection / "corpus" / f"{corpus}.json").read_text(encoding="utf-8"))["records"]


def year(r):
    return (r.get("y") or [""])[0]


def file_name(url):
    return url.rsplit("/", 1)[-1]


def write(name, header, rows, about):
    OUT.mkdir(exist_ok=True)
    with open(OUT / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"{name}.csv: {len(rows)} lines")
    return {"id": name, "file": f"data/lists/{name}.csv", "lines": len(rows), "columns": header, **about}


def spread(rs, n):
    """n records spread across a list (not only its first)."""
    step = max(1, len(rs) // n)
    return rs[::step][:n]


def main():
    lists = []

    # FSA / OWI: the Library of Congress's identifiers, photographer, year, state, city, subjects (a list)
    rows = []
    for corpus in ("fsa-color", "lange", "lee", "parks", "evans"):
        for r in spread([r for r in records("fsa", corpus) if r.get("m")], 3):
            p = r.get("p") or ["", ""]
            subjects = [s for s in r.get("s") or [] if "--" not in s]
            rows.append([r["i"], (r.get("h") or [""])[0], year(r), p[0], p[1] if len(p) > 1 else "", SEP.join(subjects)])
    lists.append(write("fsa-photographers", ["id", "photographer", "year", "state", "city", "subjects"], rows, {
        "collection": "fsa", "title": "FSA / OWI: photographers, years and places",
        "about": "15 photographs named by their Library of Congress number, with their photographer, year, state, city and subjects (a list).",
        "fr": {"title": "FSA / OWI : photographes, années et lieux",
               "about": "15 photographies désignées par leur numéro à la Bibliothèque du Congrès, avec leur photographe, année, État, ville et sujets (une liste)."}}))

    # FSA / OWI: the images as saved from the collection page (their file names), and a value of one's own
    rows = []
    for r in spread([r for r in records("fsa", "lange") if r.get("m")], 6):
        subject = next((x for x in r.get("s") or [] if not x.startswith("United States")), "")
        rows.append([file_name(r["m"][0]), year(r), subject.split("--")[0], ""])
    rows[0][3] = "Seen at the workshop"
    lists.append(write("fsa-saved-images", ["file", "year", "subject", "note"], rows, {
        "collection": "fsa", "title": "FSA / OWI: images you saved",
        "about": "6 of Dorothea Lange's photographs named by the files saved from the collection page (8b31…v.jpg), with a subject and a note of one's own (empty cells leave a value as it is).",
        "fr": {"title": "FSA / OWI : des images enregistrées",
               "about": "6 photographies de Dorothea Lange désignées par les fichiers enregistrés depuis la page de la collection (8b31…v.jpg), avec un sujet et une note à soi (une cellule vide laisse la valeur telle quelle)."}}))

    # PictorIA, cadastre: saved images' names; street, arrondissements and owner from the finding aid
    rows = []
    for r in spread([r for r in records("pictoria", "cadastre") if (r.get("m") or [""])[0].startswith("FRAN_") and "propriétaire" in (r.get("n") or "")], 8):
        old = re.search(r"(\d+)e arr\. \(ancien\)", r["t"])
        new = re.search(r"(\d+)(?:er|e) arr\. \(actuel\)", r["t"])
        owner = re.search(r"propriétaire\s*:\s*([^;]+)", r.get("n") or "")
        rows.append([r["m"][0] + "-medium.jpg", r["t"].split(" ; ")[0], old.group(1) if old else "", new.group(1) if new else "",
                     owner.group(1).strip() if owner else "", year(r)])
    lists.append(write("pictoria-cadastre", ["fichier", "rue", "arrondissement ancien", "arrondissement actuel", "propriétaire", "année"], rows, {
        "collection": "pictoria", "title": "PictorIA: cadastre plans, by their saved images",
        "about": "8 plans named by the image files saved from the collection page, with street, old and new arrondissement, owner and year, from the finding aid.",
        "fr": {"title": "PictorIA : plans cadastraux, par leurs images enregistrées",
               "about": "8 plans désignés par les fichiers d'image enregistrés depuis la page de la collection, avec rue, arrondissement ancien et actuel, propriétaire et année, d'après l'instrument de recherche."}}))

    # PictorIA, 1751 inventories: finding aid/id; the deceased, the notary, the date (ISO), the study
    rows = []
    for r in spread([r for r in records("pictoria", "iad-1751") if r.get("m") and r["t"].startswith("Inventaire après décès")], 6):
        d = re.match(r"(\d{1,2})(?:er)? (\w+) (\d{4})", r.get("d") or "")
        date = f"{d.group(3)}-{MONTHS.index(d.group(2)) + 1:02d}-{int(d.group(1)):02d}" if d and d.group(2) in MONTHS else ""
        who = re.sub(r"^Inventaire après décès (de |d')", "", r["t"]).rstrip(".")
        notary = next((re.sub(r"^Minutes de ", "", x).title() for x in r.get("p") or [] if x.startswith("Minutes de ")), "")
        study = (r.get("c") or "").split("/")[2] if (r.get("c") or "").count("/") >= 3 else ""
        rows.append([f"{r['a']}/{r['i']}", who, notary, date, study])
    lists.append(write("pictoria-inventaires", ["id", "défunt", "notaire", "date", "étude"], rows, {
        "collection": "pictoria", "title": "PictorIA: 1751 inventories, by their identifiers",
        "about": "6 inventories named by the identifier their card shows (finding aid/id), with the deceased, the notary, the date (an ISO date: a date in Arvest) and the notary's study.",
        "fr": {"title": "PictorIA : inventaires de 1751, par leurs identifiants",
               "about": "6 inventaires désignés par l'identifiant de leur fiche (instrument de recherche/id), avec le défunt, le notaire, la date (une date ISO : une date dans Arvest) et l'étude."}}))

    # PictorIA, photographs of Île-de-France: commune, département, photographer (corpus column: ids repeat elsewhere)
    rows = []
    for r in spread([r for r in records("pictoria", "photos-idf") if r.get("m")], 6):
        p = r.get("p") or ["", ""]
        author = re.search(r"Auteur du cliché\s*:\s*(.+)", r.get("n") or "")
        rows.append([r["i"], "photos-idf", p[1] if len(p) > 1 else "", p[0], author.group(1).strip() if author else "", year(r)])
    lists.append(write("pictoria-photos", ["id", "corpus", "commune", "département", "photographe", "année"], rows, {
        "collection": "pictoria", "title": "PictorIA: photographs, with a corpus column",
        "about": "6 photographs of Île-de-France named by their record's id, with a corpus column (ids such as photo_60 could repeat in other corpora), commune, département, photographer and year.",
        "fr": {"title": "PictorIA : photographies, avec une colonne corpus",
               "about": "6 photographies d'Île-de-France désignées par l'id de leur notice, avec une colonne corpus (un id comme photo_60 pourrait se répéter ailleurs), commune, département, photographe et année."}}))

    # Café Müller: every record; kind, year, place, scene (excerpts), pages (programmes)
    rows = []
    for corpus, kind in (("excerpts", "excerpt"), ("recordings", "recording"), ("programmes", "programme")):
        for r in records("avignon", corpus):
            pages = re.match(r"(\d+) pages", r.get("n") or "")
            rows.append([r["i"], kind, year(r), (r.get("g") or r.get("p")[-1:] or [""])[0],
                         r["p"][0] if corpus == "excerpts" else "", pages.group(1) if pages else ""])
    lists.append(write("cafe-muller", ["id", "kind", "year", "place", "scene", "pages"], rows, {
        "collection": "avignon", "title": "Café Müller: excerpts, recordings and programmes",
        "about": "Every record of the collection (videos on PeerTube and YouTube, scanned programmes) with its kind, year, place, scene and number of pages.",
        "fr": {"title": "Café Müller : extraits, captations et programmes",
               "about": "Toutes les notices de la collection (vidéos sur PeerTube et YouTube, programmes numérisés) avec leur genre, année, lieu, scène et nombre de pages."}}))

    # Mixed: a collection column, and a value one gives oneself (a workshop group)
    rows = []
    for coll, corpus, n in (("fsa", "parks", 2), ("avignon", "programmes", 2), ("pictoria", "photos-idf", 2)):
        for k, r in enumerate(spread([r for r in records(coll, corpus) if r.get("m")], n)):
            rows.append([f"{r['a']}/{r['i']}" if r.get("a") else r["i"], coll, "A" if k % 2 == 0 else "B", year(r)])
    lists.append(write("mixed", ["id", "collection", "group", "year"], rows, {
        "collection": None, "title": "Three collections in one list",
        "about": "Two records of each collection, with a collection column and a value of one's own: the workshop group that will study them.",
        "fr": {"title": "Trois collections dans une liste",
               "about": "Deux notices de chaque collection, avec une colonne collection et une valeur à soi : le groupe d'atelier qui les étudiera."}}))

    (OUT / "index.json").write_text(json.dumps(lists, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
