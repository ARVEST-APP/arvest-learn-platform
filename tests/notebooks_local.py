"""
Runs Arvest Learn's notebooks against a local Arvest (localhost:3100) and a mock PeerTube, with
no connection leaving this computer (any other is refused, and listed at the end).

    .venv/bin/python tests/notebooks_local.py [notebook-id ...]

Needs: the local Arvest up (arvest-env status: local), its test account
(~/.config/arvest-local/test-account), arvest-api next to this repository (its tests/mock_peertube.py),
and the models already cached (dvt, CLIP; HF_HUB_OFFLINE). The speech notebook needs a Vosk model
download and the FSA one the Library of Congress: both are skipped. Everything made is removed.
"""

import json
import os
import pathlib
import shutil
import socket
import sys
import tempfile
import time
import traceback

ROOT = pathlib.Path(__file__).resolve().parent.parent
API = ROOT.parent / "arvest-api"
sys.path.insert(0, str(API / "tests"))

os.environ.update({"ARVEST_SERVER": "local", "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "MPLBACKEND": "Agg",
                   "LOCAL_DATA": "", "PYTHONWARNINGS": "ignore"})

# ---- nothing leaves this computer: every connection is checked ------------------------------
blocked = []
_connect = socket.socket.connect


def guarded_connect(self, address):
    host = address[0] if isinstance(address, tuple) else address
    if isinstance(host, str) and host not in ("127.0.0.1", "::1", "localhost") and not host.startswith("/"):
        blocked.append(str(address))
        raise ConnectionRefusedError(f"BLOCKED by the check: {address}")
    return _connect(self, address)


socket.socket.connect = guarded_connect

import requests  # noqa: E402
from urllib.parse import urlparse, urlunparse  # noqa: E402

_send = requests.Session.request


def rewrite(self, method, url, *a, **k):   # the mock PeerTube, as Arvest's container names it
    u = urlparse(url)
    if u.hostname == "host.lima.internal":
        url = urlunparse(u._replace(netloc=u.netloc.replace("host.lima.internal", "127.0.0.1")))
    return _send(self, method, url, *a, **k)


requests.Session.request = rewrite

import arvestapi  # noqa: E402
from mock_peertube import make_server  # noqa: E402

SKIP = {}


def account():
    kv = dict(l.split("=", 1) for l in open(os.path.expanduser("~/.config/arvest-local/test-account")).read().split() if "=" in l)
    return kv["mail"], kv["password"]


def cells(path):
    nb = json.load(open(path))
    return [("".join(c["source"]) if isinstance(c["source"], list) else c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]


def run(nb_id, path, env, edits=(), after=None):
    """Runs a notebook's code cells in order, in one namespace. Returns (ok, the error)."""
    work = tempfile.mkdtemp(prefix=f"nb-{nb_id}-")
    here = os.getcwd()
    os.chdir(work)
    if after:
        after(work)
    old = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    def _no_install(cmd, **k):
        raise RuntimeError("would install: " + " ".join(cmd[-3:]))
    ns = {"__name__": "__main__", "_no_install": _no_install}
    try:
        for n, src in enumerate(cells(path), 1):
            for a, b in edits:
                if a.startswith("CELL:") and a[5:] in src:   # the whole cell replaced
                    src = b
                else:
                    src = src.replace(a, b)
            if "need(" in src:   # installs nothing: everything must already be in the environment
                src = src.replace("subprocess.run([sys.executable", "_no_install([sys.executable")
            try:
                exec(compile(src, f"{nb_id} cell {n}", "exec"), ns)
            except SystemExit as e:
                return False, f"cell {n}: SystemExit {e}", ns
            except Exception:
                return False, f"cell {n}:\n" + traceback.format_exc(limit=6), ns
        return True, "", ns
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        os.chdir(here)
        shutil.rmtree(work, ignore_errors=True)


def main(only):
    import cv2
    import numpy as np
    mail, password = account()
    pt = make_server()
    ar = arvestapi.Arvest(mail, password)
    assert ar.connected and ar._servers["api"].startswith("http://localhost"), "not the local Arvest"
    base = {"ARVEST_EMAIL": mail, "ARVEST_PASSWORD": password}
    before = {d.id for d in ar.get_documents()}
    seed = []
    tmp = tempfile.mkdtemp(prefix="nb-seed-")
    results = []
    try:
        # -- Arvest Learn's data as the notebooks read it, with the mock's images and video ---------
        learn = os.path.join(tmp, "learn")
        for col in ("fsa", "avignon"):
            os.makedirs(os.path.join(learn, col, "corpus"))
            shutil.copy(ROOT / f"data/collections/{col}/corpora.json", os.path.join(learn, col, "corpora.json"))
        fsa = json.load(open(ROOT / "data/collections/fsa/corpus/fsa-color.json"))
        fsa["records"] = fsa["records"][:8]
        for n, r in enumerate(fsa["records"]):
            r["m"] = [f"{pt.origin}/img/fsa-{n}.jpg"]
            r["tn"] = f"{pt.origin}/img/fsa-{n}-small.jpg"
        json.dump(fsa, open(os.path.join(learn, "fsa", "corpus", "fsa-color.json"), "w"))
        exc = json.load(open(ROOT / "data/collections/avignon/corpus/excerpts.json"))
        exc["records"] = exc["records"][:2]
        for r in exc["records"]:
            r["v"] = f"{pt.origin}/w/vid480"   # their page (homepage) stays theirs
        json.dump(exc, open(os.path.join(learn, "avignon", "corpus", "excerpts.json"), "w"))
        for col, ids in (("fsa", {"fsa-color": len(fsa["records"])}), ("avignon", {"excerpts": len(exc["records"])})):   # the corpora copied
            json.dump({k: {"records": n, "kb": 1} for k, n in ids.items()}, open(os.path.join(learn, col, "corpus", "index.json"), "w"))
        os.symlink(ROOT / "data/collections/pictoria", os.path.join(learn, "pictoria"))   # read as it is (no image is fetched)
        base["ARVEST_LEARN_DATA"] = learn + "/"
        fsa_dir = os.path.join(learn, "fsa")

        catalogue = json.load(open(ROOT / "notebooks/catalogue.json"))
        entries = catalogue["notebooks"] if isinstance(catalogue, dict) else catalogue
        path_of = {e["id"]: ROOT / e["path"] for e in entries}

        # results that may be Data alone, in documents that were there before (their check reads them)
        DATA_ONLY = {"pictoria-cadastre-mentions"}
        # Kraken would change torch and scikit-learn here: it is tried apart (see the README); a stand-in reads
        NO_KRAKEN = ('need(("kraken", "kraken"))', "pass")

        def run_one(nb_id, cfg, check=None):
            t0 = time.time()
            ok, err, ns = run(nb_id, path_of[nb_id], {**base, **cfg.get("env", {})}, cfg.get("edits", ()), cfg.get("after"))
            if ok and check:
                try:
                    ok = bool(check())
                    err = "" if ok else "its result in Arvest is not as expected"
                except Exception:
                    ok, err = False, "checking its result: " + traceback.format_exc(limit=3)
            if ok:   # every notebook ends with a result in Arvest, which its clean-up finds again
                made = ar.marked("arvest_learn", f"arvest-learn:{nb_id}")
                if "clean_up" not in ns:
                    ok, err = False, "no clean-up step"
                elif not (made["documents"] or made["projects"]) and nb_id not in DATA_ONLY:
                    ok, err = False, "nothing in Arvest at the end (nothing marked as made by it)"
                else:
                    ns["clean_up"](ns["ar"], really=True)
                    left = ar.marked("arvest_learn", f"arvest-learn:{nb_id}")
                    if left["documents"] or left["media"] or left["projects"]:
                        ok, err = False, f"clean-up left {len(left['documents'])} documents, {len(left['media'])} media, {len(left['projects'])} projects"
            results.append((ok, nb_id))
            print(f"{'PASS' if ok else 'FAIL'}  {nb_id}  ({time.time() - t0:.0f} s)" + (f"\n{err}" if err else ""))

        # -- an empty account: the notebooks add Arvest Learn's examples first ---------------------
        fresh = {
            "connect-and-explore": (dict(env={"ARVEST_PICK": "1"}), lambda: len(ar.get_documents(folder="FSA-OWI")) == 6
                                    and len(ar.marked("arvest_learn", "arvest-learn:connect-and-explore")["projects"]) == 1),
            "upload-media": (dict(), lambda: sum(1 for d in ar.get_documents(folder="Arvest Learn") if d.data.get("subject") == "workshop") == 3),
            "create-image-manifest": (dict(env={"ARVEST_PICK": "1-2"}), lambda: len(ar.get_documents(folder="FSA-OWI")) == 6),
            "video-shot-decomposition": (dict(env={"ARVEST_PICK": "1"}), lambda: len(ar.get_documents(folder="Café Müller")) == 2),
            # changed, then put back: nothing of "workshop" stays
            "edit-descriptions": (dict(env={"ARVEST_PICK": "1-3"}, edits=[("UNDO = False", "UNDO = True")]),
                                  lambda: not any("workshop" in d.data for d in ar.get_documents())),
            "pictoria-cadastre-mentions": (dict(env={"LOCAL_DATA": str(ROOT / "data/collections/pictoria") + "/"}, edits=[NO_KRAKEN]),   # none of its documents: the chart
                                           lambda: any(d.title.startswith("Plans cadastraux de Paris") for d in ar.get_documents())),
            "image-embeddings-projection": (dict(), lambda: (lambda docs: len(docs) == 8 and all("likeness y" in d.data for d in docs))(
                ar.get_documents(folder="FSA-OWI"))),
            "build-project": (dict(env={"ARVEST_PICK": "1-6"}), lambda: (lambda p: len(p.workspaces()) == 2 and p.workspaces()[0]["groups"] and p.workspaces()[0]["edges"])(
                ar.marked("arvest_learn", "arvest-learn:build-project")["projects"][0])),
        }
        if not before:
            for nb_id, (cfg, check) in fresh.items():
                if not only or nb_id in only:
                    run_one(nb_id, cfg, check)
            gone = ar.marked("arvest_learn", "arvest-learn:examples")
            for item in gone["documents"] + gone["media"]:
                item.remove()
            print(f"  examples removed: {len(gone['documents'])}\n")
        else:
            print("SKIP  the empty-account runs: the test account is not empty")

        # -- the account's documents, as a participant's might be -------------------------------
        rng = np.random.default_rng(0)
        for i in range(6):
            p = os.path.join(tmp, f"photo-{i}.jpg")
            img = np.full((240, 320, 3), rng.integers(0, 255, 3), np.uint8)
            cv2.circle(img, (int(rng.integers(40, 280)), 120), 50, tuple(int(x) for x in rng.integers(0, 255, 3)), -1)
            cv2.imwrite(p, img)
            seed.append(ar.add_document(p, title=f"Seed photo {i}", folder="Seed/Photos", data={"Lieux": ["Paris", "Lyon"][i % 2]}))
        seed.append(ar.add_document(f"{pt.origin}/w/vid480", title="Seed rehearsal (PeerTube)", folder="Seed/Videos"))
        cad = json.load(open(ROOT / "data/collections/pictoria/corpus/cadastre.json"))["records"]
        rec = next(r for r in cad if "boutique" in (r.get("t", "") + r.get("n", "")).lower())
        an = {"@context": "http://iiif.io/api/presentation/3/context.json", "id": "https://placeholder.org/m.json", "type": "Manifest",
              "label": {"fr": [rec["t"][:100]]},
              "homepage": [{"id": f"https://www.siv.archives-nationales.culture.gouv.fr/siv/UD/{rec['a']}/{rec['i']}", "type": "Text"}],
              "items": [arvestapi.iiif.pages(arvestapi.iiif.new_manifest("x", f"{pt.origin}/img/{rec['m'][0]}-medium.jpg",
                                                                          {"type": "Image", "format": "image/jpeg", "width": 160, "height": 90}))[0]]}
        cadastre_doc = ar.upload_document(an, title=rec["t"][:100], folder="PictorIA/Plans cadastraux (Paris)")
        seed.append(cadastre_doc)
        # FSA: one photograph already added (from the collection page)
        first = fsa["records"][0]
        had = arvestapi.iiif.new_manifest(first["t"][:100], first["m"][0], {"type": "Image", "format": "image/jpeg", "width": 160, "height": 90})
        had["homepage"] = [{"id": first["u"], "type": "Text"}]
        seed.append(ar.upload_document(had, title=first["t"][:100], folder="FSA-OWI/Colour photographs (1939–1944)"))
        assert all(seed), "the seed documents"
        print(f"seed: {len(seed)} documents\n")

        def my_files(work):
            os.makedirs("my_files")
            shutil.copy(os.path.join(tmp, "photo-0.jpg"), "my_files/upload one.jpg")

        def images_in(folder):
            def put(work):
                os.makedirs(folder)
                for i in range(3):
                    shutil.copy(os.path.join(tmp, f"photo-{i}.jpg"), f"{folder}/FRAN_0001_000{i}_L-medium.jpg")
            return put
        my_photos = images_in("my_photos")

        def saved(folder, names):   # images saved from Arvest Learn, under their records' names
            def put(work):
                os.makedirs(folder)
                for n, name in enumerate(names):
                    shutil.copy(os.path.join(tmp, f"photo-{n}.jpg"), f"{folder}/{name}-medium.jpg")
            return put
        pic = lambda c: json.load(open(ROOT / f"data/collections/pictoria/corpus/{c}.json"))["records"]
        iad_image = next(r["m"][0] for r in pic("iad-1751") if r.get("m") and "Intervenant" in (r.get("n") or ""))
        card_image = next(r["m"][0] for r in pic("ecclesiastiques") if r.get("m") and "Périgueux" in (r.get("p") or [""])[0] and r.get("n"))

        local_data = {"LOCAL_DATA": str(ROOT / "data/collections/pictoria") + "/"}
        # A list: one FSA photograph already in the account (no page key: found by its homepage), one
        # to add, a PeerTube excerpt, the cadastre plan already there, a PictorIA photograph from its
        # saved image, and a line that names nothing.
        photo = next(r for r in pic("photos-idf") if r.get("m"))
        lists = os.path.join(tmp, "lists")
        os.makedirs(lists)
        with open(os.path.join(lists, "test.csv"), "w", encoding="utf-8") as f:
            f.write("id;corpus;group;year;subjects\n"
                    f"{fsa['records'][0]['i']};;A;1941;Commuters | Buses\n{fsa['records'][1]['i']};;B;;\n"
                    f"{exc['records'][0]['i']};;A;1985;\n{rec['a']}/{rec['i']};;C;1809;\n{photo['i']};photos-idf;D;;\nnothing-like-this;;E;;\n")
        plan = {
            "connect-and-explore": dict(env={"ARVEST_PICK": "seed rehearsal"}),
            "upload-media": dict(after=my_files),
            "link-online-media": dict(edits=[("ONLINE_MEDIA = [", f'ONLINE_MEDIA = ["{pt.origin}/w/vid480", "{pt.origin}/img/a.jpg"]\n_ = [')]),
            "link-online-manifests": dict(edits=[("ONLINE_MANIFESTS = [", f'ONLINE_MANIFESTS = ["{pt.origin}/iiif/ms1.json", "{pt.origin}/iiif/ms2.json"]\n_ = [')]),
            "create-image-manifest": dict(env={"ARVEST_PICK": "seed photo 1"}),
            "edit-descriptions": dict(env={"ARVEST_PICK": "seed photo"}, edits=[('# table.loc[table.index[0], "description"] = "Seen at the workshop."',
                'table.loc[table.index[0], "description"] = "Seen at the workshop."\ntable["library: creator"] = "Arvest Learn"\ntable["data: Lieux"] = [l.replace("Lyon", "Lyon | Rennes") for l in table["data: Lieux"]]')]),
            "build-project": dict(env={"ARVEST_PICK": "seed"}),
            "annotations-table": dict(env={"ARVEST_PICK": "seed"}),
            "image-embeddings-projection": dict(env={"ARVEST_PICK": "seed photo"}, edits=[("USE_EXAMPLE = True", "USE_EXAMPLE = False")]),
            "video-shot-decomposition": dict(env={"ARVEST_PICK": "seed rehearsal"}),
            "video-frames-clustering": dict(env={"ARVEST_PICK": "seed rehearsal"}, edits=[("EVERY = 2", "EVERY = 0.2"), ("GROUPS = 6", "GROUPS = 3")]),
            "network-from-metadata": dict(env={"ARVEST_PICK": "seed photo"}),
            # no Vosk model here, and the mock video has no sound: fixed words stand for the recognition
            "speech-recognition": dict(env={"ARVEST_PICK": "seed rehearsal"}, edits=[
                ("CELL:model = vosk.Model", "MODEL = \"vosk-model-small-fr-0.22\"\nmodel = None"),
                ("CELL:wav = os.path.splitext(video_path)", "wav = None"),
                ("CELL:recognizer = vosk.KaldiRecognizer", "words = [{'word': w, 'start': s, 'end': s + 0.3, 'conf': 0.9} for w, s in "
                 "[('bonjour', 0.1), ('à', 0.5), ('tous', 0.8), ('on', 2.5), ('reprend', 2.8)]]"),
                ('if not shutil.which("ffmpeg")', "if False"),
            ]),
            "fsa-colour-palettes": dict(env={"LOCAL_DATA": fsa_dir + "/"}, edits=[("N = 60", "N = 8")]),
            "pictoria-cadastre-mentions": dict(env=local_data, after=saved("my_plans", [rec["m"][0]]), edits=[NO_KRAKEN, (
                "readings = read_all(paths)", "readings = {image_name(p): {'size': [320, 240], 'lines': [{'text': 'Plan de la boutique et du magazin', "
                "'box': {'x': 20, 'y': 30, 'w': 200, 'h': 24}, 'conf': 0.9}]} for p in paths}")]),
            "pictoria-iad-people": dict(env=local_data, after=saved("my_inventories", [iad_image]), edits=[NO_KRAKEN, (
                "readings = read_all(paths)", "readings = {image_name(p): {'size': [320, 240], 'lines': [{'text': ' '.join(expected_words(iad.loc[records_of(iad)[image_name(p)], 'key'])), "
                "'box': {'x': 20, 'y': 30, 'w': 200, 'h': 24}, 'conf': 0.9}]} for p in paths}")]),
            "pictoria-ecclesiastiques-fields": dict(env=local_data, after=saved("my_cards", [card_image]), edits=[NO_KRAKEN, (
                "readings = read_all(paths)", "readings = {image_name(p): {'size': [320, 240], 'lines': ["
                "{'text': 'e le 3 mars 1852 a Sarlat', 'box': {'x': 20, 'y': 30, 'w': 200, 'h': 24}, 'conf': 0.9}, "
                "{'text': 'Renseignements. tres bon pretre', 'box': {'x': 20, 'y': 80, 'w': 200, 'h': 24}, 'conf': 0.9}]} for p in paths}")]),
            "pictoria-photos-objects": dict(env=local_data, after=my_photos),
            "add-a-list": dict(env={"ARVEST_LEARN_LISTS": lists + "/"}, edits=[('LIST = "example:fsa-photographers"', 'LIST = "example:test"')],
                               after=saved("my_images", [photo["m"][0]])),
            "pictoria-films-descriptions": dict(env=local_data),
            "pictoria-lapie-places": dict(env=local_data, after=images_in("my_lapie")),
            "pictoria-emigres-similar": dict(env=local_data, after=images_in("my_emigres")),
        }
        def project_of(nb_id):
            return ar.marked("arvest_learn", f"arvest-learn:{nb_id}")["projects"][0]
        def controls_shown(nb_id):
            p = project_of(nb_id)
            return all(i.get("embed_controller") for w in p.workspaces() for i in w["items"] if i["item_type"] == "iiif_manifest")
        checks = {
            "connect-and-explore": lambda: controls_shown("connect-and-explore"),
            "edit-descriptions": lambda: (lambda photos: all(d.data.get("workshop") == "Arvest Learn" for d in photos)
                and {d.title: d.description for d in photos}["Seed photo 0"] == "Seen at the workshop."
                and {d.title: d.data["Lieux"] for d in photos}["Seed photo 1"] == ["Lyon", "Rennes"]
                and all((d.get_metadata() or {}).get("creator") == "Arvest Learn" for d in photos)
                and len(project_of("edit-descriptions").documents()) == 6)(ar.get_documents(folder="Seed/Photos")),
            "build-project": lambda: (lambda p: len(p.workspaces()) == 2 and any(i["item_type"] == "metadata" for i in p.workspaces()[0]["items"])
                and len(p.documents()) == 7 and controls_shown("build-project"))(project_of("build-project")),
            "annotations-table": lambda: (lambda ds: len(ds) >= 7 and all(d.annotations() for d in ds)
                and any("t=0," in json.dumps(d.annotations()) for d in ds) and any("xywh=" in json.dumps(d.annotations()) for d in ds))(
                [d for d in ar.get_documents() if d.title.endswith("(annotated)")]),
            "upload-media": lambda: any(d.title == "upload one.jpg" and d.data.get("subject") == "workshop" for d in ar.get_documents()),
            "link-online-media": lambda: sum(1 for d in ar.get_documents(folder="Arvest Learn") if d.data.get("rights")) == 2,
            "link-online-manifests": lambda: {d.title for d in ar.get_documents(folder="Arvest Learn")} >= {"Library manuscript ms1", "Library manuscript ms2"},
            "create-image-manifest": lambda: sum(1 for d in ar.get_documents() if "manifest)" in d.title) == 2,
            "image-embeddings-projection": lambda: len(next(d for d in ar.get_documents() if d.title == "Projection by likeness").annotations()) == 6
                and all(isinstance(d.data.get("likeness x"), (int, float)) and d.data.get("likeness group", "").startswith("group ") for d in ar.get_documents(folder="Seed/Photos"))
                and (lambda p: len(p.documents()) == 6 and p.workspaces()[0]["groups"])(project_of("image-embeddings-projection")),
            "video-shot-decomposition": lambda: (lambda d: d.kind == "video" and d.annotations() and all(a.get("arvest:status") == "proposed" for a in d.annotations()))(
                next(d for d in ar.get_documents() if d.title.endswith("(shots)"))),
            "video-frames-clustering": lambda: all(a["body"][-1].get("purpose") == "linking" for a in next(d for d in ar.get_documents() if d.title == "Frames by likeness").annotations())
                and (lambda frames: len(frames) >= 3 and all("likeness x" in d.data and d.data.get("video") for d in frames)
                     and len(project_of("video-frames-clustering").documents()) == len(frames))(
                    [d for d in ar.get_documents() if d.folder.endswith("/Frames")]),
            "speech-recognition": lambda: [a["body"][0]["value"] for a in next(d for d in ar.get_documents() if d.title.endswith("(speech)")).annotations()]
                == ["bonjour à tous", "on reprend"],
            "network-from-metadata": lambda: (lambda w: len([i for i in w["items"] if i["item_type"] == "iiif_manifest"]) == 6
                and any(i["item_type"] == "comment" and "Paris" in i["comment_content"] for i in w["items"]) and len(w["edges"]) >= 8)(
                project_of("network-from-metadata").workspaces()[0])
                and not any(d.title.startswith("Network of documents") for d in ar.get_documents()),
            "pictoria-cadastre-mentions": lambda: (lambda data: "boutique" in data.get("Mentions (liste fermée)", []) and data.get("Mentions (nombre)", 0) >= 1
                                                     and {"boutique", "magasin"} <= set(data.get("Mentions (lues sur le plan)", [])))(
                ar.get_manifest(cadastre_doc.id).data)
                and len(ar.get_manifest(cadastre_doc.id).annotations()) == 2
                and not any(d.title.startswith("Plans cadastraux de Paris") for d in ar.get_documents()),
            "pictoria-photos-objects": lambda: True,
            "add-a-list": lambda: (lambda had, plan, made: had.data == {**had.data, "group": "A", "year": 1941, "subjects": ["Commuters", "Buses"]}
                and had._meta.get("arvest_learn_page") == fsa["records"][0]["u"] and had._meta.get("dimension_info", {}).get("subjects", {}).get("type") == "list"
                and plan.data.get("group") == "C" and plan.data.get("year") == 1809
                and sorted(d.data.get("group") for d in made) == ["A", "B", "D"]
                and {d.folder for d in made} == {"FSA-OWI/Colour photographs (1939–1944)", "Café Müller/Two scenes across productions",
                                                 "PictorIA/Photographies de la région parisienne (années 1930)"} or print({d.title: (d.folder, d.data) for d in made}))(
                ar.get_manifest(seed[-1].id), ar.get_manifest(cadastre_doc.id), ar.marked("arvest_learn", "arvest-learn:add-a-list")["documents"]),
            "pictoria-iad-people": lambda: any(d.data.get("Mots retrouvés (part)") == 1.0 and len(d.annotations()) >= 2 for d in ar.get_documents()),
            "pictoria-ecclesiastiques-fields": lambda: any(d.data.get("Année de naissance (fiche)") == 1852 and "date de naissance" in d.data.get("À compléter (fiche)", [])
                                                           and len(d.annotations()) == 2 for d in ar.get_documents()),
            "fsa-colour-palettes": lambda: (lambda docs: len(docs) == 8 and all("warmth" in d.data and len(d.data.get("palette", [])) == 5 for d in docs) and sum(1 for d in docs if d.data.get("year")) >= 6
                                            and sum(d.id == seed[-1].id for d in docs) == 1
                                            and all(d.get_content()["homepage"][0]["id"].startswith("https://www.loc.gov/item/") for d in docs))(
                ar.get_documents(folder="FSA-OWI")),
        }
        for e in entries:
            nb_id = e["id"]
            if only and nb_id not in only:
                continue
            if nb_id in SKIP or nb_id not in plan:
                print(f"SKIP  {nb_id}: {SKIP.get(nb_id, 'not planned')}")
                continue
            run_one(nb_id, plan[nb_id], checks.get(nb_id))
    finally:
        for d in seed:
            if d:
                d.remove()
        for m in ar.get_medias() or []:   # the seed's media, and anything a failed run left
            if m.title.startswith("Seed") or m.title.startswith("photo-") or m._meta.get("arvest_learn"):
                m.remove()
        for e in json.load(open(ROOT / "notebooks/catalogue.json"))["notebooks"]:   # projects a failed run left
            for p in ar.marked("arvest_learn", f"arvest-learn:{e['id']}")["projects"]:
                print("  left over, removed: project", p.title)
                p.remove()
        for d in ar.get_documents() or []:
            if d.id not in before:
                print("  left over, removed:", d.title)
                d.remove()
        pt.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{sum(ok for ok, _ in results)} passed, {sum(not ok for ok, _ in results)} failed")
    print("No connection left this computer." if not blocked else "BLOCKED: " + ", ".join(sorted(set(blocked))))
    return 0 if results and all(ok for ok, _ in results) and not blocked else 1


if __name__ == "__main__":
    sys.exit(main(set(sys.argv[1:])))
