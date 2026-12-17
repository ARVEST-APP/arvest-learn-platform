"""Arvest Learn's notebooks -> notebooks/<section>/<id>.ipynb + notebooks/catalogue.json

    python3 -I tools/make_notebooks.py

Every notebook is written here, in one layout: a header (its animated diagram, what it does,
what it needs), Setup, numbered steps, Back in Arvest, Clean up. They use the online Arvest
(arvest.app) and ask for the email and password when they run: nothing is written in them.
Edit the notebooks here, not in Colab, then run this script (tools/notebook_schemas.py makes
the diagrams).

Sources that refuse programs are never downloaded from: the Archives nationales' images
(robots.txt Disallow: /) are uploaded by the participant, who saved them by hand.
"""
import hashlib
import json
import pathlib
import sys
import textwrap

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "notebooks"
sys.path.insert(0, str(ROOT / "tools"))
import notebooks_fr  # noqa: E402  (the catalogue in French)
REPO = "ARVEST-APP/arvest-learn-platform"
SITE = "https://arvest-app.github.io/arvest-learn-platform"   # GitHub Pages: the diagrams (served as SVG)
RAW = f"https://raw.githubusercontent.com/{REPO}/main"           # the corpora's JSON
COLAB = f"https://colab.research.google.com/github/{REPO}/blob/main"


# Tools and models a notebook relies on, credited in its header, a Credits section, its card on
# the site and the documents it saves in Arvest.
CREDITS = {
    "dvt": {"name": "Distant Viewing Toolkit", "by": "Taylor Arnold and Lauren Tilton (Distant Viewing Lab)", "short": "Arnold & Tilton",
            "url": "https://github.com/distant-viewing/dvt", "licence": "MIT",
            "cite": "Arnold, T. and Tilton, L. (2020). Distant Viewing Toolkit: A Python Package for the Analysis of Visual Culture. "
                    "*Journal of Open Source Software*, 5(45), 1800. https://doi.org/10.21105/joss.01800"},
    "transnet": {"name": "TransNet V2", "by": "Tomáš Souček and Jakub Lokoč", "short": "Souček & Lokoč",
                 "url": "https://github.com/soCzech/TransNetV2", "licence": "MIT", "role": "the shot detection model, as the toolkit packages it",
                 "cite": "Souček, T. and Lokoč, J. (2020). TransNet V2: An effective deep network architecture for fast shot transition detection. "
                         "arXiv:2008.04838. https://arxiv.org/abs/2008.04838"},
    "efficientnet": {"name": "EfficientNet", "by": "Mingxing Tan and Quoc V. Le", "short": "Tan & Le",
                     "url": "https://arxiv.org/abs/1905.11946", "role": "the image model (trained on ImageNet) behind the embeddings, as the toolkit packages it",
                     "cite": "Tan, M. and Le, Q. V. (2019). EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks. "
                             "ICML 2019. https://arxiv.org/abs/1905.11946"},
    "kraken": {"name": "Kraken", "by": "Benjamin Kiessling", "short": "Kiessling",
               "url": "https://kraken.re", "licence": "Apache 2.0", "role": "the text recognition engine (finds the lines, then reads them)",
               "cite": "Kiessling, B. (2019). Kraken - an Universal Text Recognizer for the Humanities. DH2019, Utrecht. https://kraken.re"},
    "mccatmus": {"name": "McCATMuS", "by": "Alix Chagué and the CATMuS project", "short": "Chagué",
                 "url": "https://doi.org/10.5281/zenodo.13788177", "licence": "CC BY 4.0",
                 "role": "the model that reads handwritten, printed and typed French (16th-21st c.)",
                 "cite": "Chagué, A. (2024). McCATMuS - Transcription model for handwritten, printed and typewritten documents from the 16th century "
                         "to the 21st century. Zenodo. https://doi.org/10.5281/zenodo.13788177"},
    "openclip": {"name": "OpenCLIP", "by": "Gabriel Ilharco, Mitchell Wortsman, Ross Wightman et al., after CLIP (Radford et al., OpenAI)",
                 "short": "OpenCLIP", "url": "https://github.com/mlfoundations/open_clip", "licence": "MIT",
                 "role": "the image and text model (ViT-B-32 trained on LAION-2B) that scores or embeds the images",
                 "cite": "Ilharco, G. et al. (2021). OpenCLIP. Zenodo. https://doi.org/10.5281/zenodo.5143773 ; Radford, A. et al. (2021). "
                         "Learning Transferable Visual Models From Natural Language Supervision. ICML 2021. https://arxiv.org/abs/2103.00020"},
}


def dedent(s):
    return textwrap.dedent(s).strip("\n")


class Notebook:
    def __init__(self, id, section, title, lead, schema, task, media, level, minutes, needs, steps,
                 collection=None, corpus=None, uses_arvest=True, credits=()):
        self.id, self.section, self.title, self.lead, self.schema = id, section, title, lead, schema
        self.task, self.media, self.level, self.minutes, self.needs, self.steps = task, media, level, minutes, needs, steps
        self.collection, self.corpus, self.uses_arvest, self.credits = collection, corpus, uses_arvest, tuple(credits)
        self.cells = []
        self.path = f"notebooks/{section}/{id}.ipynb"
        self._n = 0
        self.header()

    def schema_path(self):
        """Its diagram's address, with a fingerprint of its content: a changed diagram gets a new
        address, so browsers and Colab never keep showing the old one."""
        path = ROOT / "notebooks" / "schemas" / f"{self.schema}.svg"
        return f"notebooks/schemas/{self.schema}.svg?v={hashlib.sha1(path.read_bytes()).hexdigest()[:8]}"

    def md(self, s):
        self.cells.append({"cell_type": "markdown", "metadata": {}, "source": dedent(s)})

    def code(self, s, title=None):
        """A code cell; with a title, folded: Colab shows only its title (form view), Jupyter hides its code."""
        meta, src = {}, dedent(s)
        if title:
            meta = {"cellView": "form", "jupyter": {"source_hidden": True}}
            src = f"#@title {title}\n" + src
        self.cells.append({"cell_type": "code", "metadata": meta, "execution_count": None, "outputs": [], "source": src})

    def step(self, title, text=""):
        """A numbered section: ## 1 · Title."""
        self._n += 1
        self.md(f"## {self._n} · {title}\n\n{dedent(text)}" if text else f"## {self._n} · {title}")

    def header(self):
        rows = [("Task", self.task), ("Media", self.media), ("Level", f"{self.level} · about {self.minutes} min"), ("You need", self.needs)]
        if self.credits:
            rows.append(("Built with", ", ".join(f"[{CREDITS[k]['name']}]({CREDITS[k]['url']}) ({CREDITS[k]['short']})" for k in self.credits)))
        steps = "\n".join(f"{n}. {s}" for n, s in enumerate(self.steps, 1))
        self.md(f"""
<img src="{SITE}/{self.schema_path()}" width="100%" alt="">

# {self.title}

{self.lead}

| | |
|---|---|
""" + "\n".join(f"| **{k}** | {v} |" for k, v in rows) + f"""

**What you will do**

{steps}

<sub>Part of [Arvest Learn]({SITE}/notebooks.html). Run the cells in order, top to bottom (▶ or Shift + Enter). <a href="{COLAB}/{self.path}">Open in Colab</a></sub>
""")

    def credits_md(self):
        lines = []
        for k in self.credits:
            c = CREDITS[k]
            what = f", {c['role']}" if c.get("role") else ""
            lines.append(f"- **[{c['name']}]({c['url']})** by {c['by']}{what}" + (f" ({c['licence']} licence)" if c.get("licence") else "") + f". Please cite: {c['cite']}")
        return "## Credits\n\nThis notebook relies on the work of others; if you publish its results, cite them:\n\n" + "\n".join(lines)

    def json(self):
        cells = list(self.cells)
        if self.credits:   # before the clean-up (else at the end)
            at = next((n for n, c in enumerate(cells) if c["cell_type"] == "markdown" and c["source"].startswith("## Clean up")), len(cells))
            cells.insert(at, {"cell_type": "markdown", "metadata": {}, "source": self.credits_md()})
        return {"cells": cells, "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"}, "colab": {"provenance": [], "toc_visible": True}},
            "nbformat": 4, "nbformat_minor": 5}

    def entry(self):
        return {"id": self.id, "section": self.section, "title": self.title, "about": self.lead.split("\n")[0],
                "schema": self.schema_path(), "task": self.task, "media": self.media,
                "level": self.level, "minutes": self.minutes, "needs": self.needs, "steps": self.steps,
                "collection": self.collection, "corpus": self.corpus, "path": self.path,
                "colab": f"{COLAB}/{self.path}", "github": f"https://github.com/{REPO}/blob/main/{self.path}",
                "credits": [{"name": CREDITS[k]["name"], "by": CREDITS[k]["short"], "url": CREDITS[k]["url"]} for k in self.credits],
                "fr": self.french()}

    def french(self):
        """Its catalogue entry in French (tools/notebooks_fr.py): stops if anything is missing."""
        fr = notebooks_fr.NOTEBOOKS.get(self.id)
        if not fr:
            sys.exit(f"{self.id}: no French in tools/notebooks_fr.py")
        if len(fr["steps"]) != len(self.steps):
            sys.exit(f"{self.id}: {len(self.steps)} steps, {len(fr['steps'])} in French")
        def term(text):
            if text not in notebooks_fr.TERMS:
                sys.exit(f"{self.id}: no French for {text!r} in tools/notebooks_fr.py TERMS")
            return notebooks_fr.TERMS[text]
        media = " · ".join(term(m) for m in self.media.split(" · "))
        return {**fr, "task": term(self.task), "media": media, "level": term(self.level), "needs": term(self.needs)}


# ------------------------------------------------------------------ shared code

def helpers(nb):
    """The Arvest helpers every notebook that talks to Arvest defines in its setup."""
    folder = nb.title.split(":")[0].replace("/", "-")
    return dedent(f"""
    # ---- Arvest helpers (the same in every Arvest Learn notebook) ----
    import os, re, json, getpass, time, requests
    import arvestapi
    from arvestapi import iiif
    from arvestapi.widgets import pick_documents, show
    from tqdm.auto import tqdm

    NOTEBOOK = "arvest-learn:{nb.id}"
    RESULTS = "Arvest Learn/{folder}"     # the folder of your Arvest documents where its results go
    MARK = {{"arvest_learn": NOTEBOOK}}      # marks what it makes, for the clean-up step

    def connect():
        \"\"\"Logs in to Arvest: your email, then your password (typed hidden, kept only while the notebook runs).\"\"\"
        email = os.environ.get("ARVEST_EMAIL") or input("Arvest email: ").strip()
        password = os.environ.get("ARVEST_PASSWORD") or getpass.getpass("Arvest password: ")
        ar = arvestapi.Arvest(email, password)
        if not ar.connected:
            raise SystemExit("Arvest did not accept this email and password: run the cell again.")
        print(f"👍 Connected to Arvest as {{ar.profile.name}}")
        return ar

    def clean_up(ar, really=False):
        \"\"\"Lists what this notebook made in your Arvest (documents, and the files behind them); with really=True, removes it.\"\"\"
        made = ar.marked("arvest_learn", NOTEBOOK)
        for d in made["documents"] + made["projects"]:
            print(" ·", d.title)
        if really:
            for item in made["projects"] + made["documents"] + made["media"]:
                item.remove()
        n = len(made["documents"]) + len(made["projects"])
        print(f"{{n}} documents and projects {{'removed' if really else 'made by this notebook (set REMOVE = True to remove them)'}}")

    def download(url, folder="_downloads", name=None):
        \"\"\"Downloads a file once (later calls reuse it). A PeerTube page gives its video's file.\"\"\"
        return arvestapi.sources.download(url, folder=folder, name=name)

    def save_result(ar, path, title, annotations=(), description="Made by an Arvest Learn notebook.", data=None):
        \"\"\"A result image (a map, a network) as a document of your Arvest, in RESULTS, with its annotations.\"\"\"
        doc = ar.add_document(path, title=title, description=description, folder=RESULTS, data=data, mark=MARK, annotations=list(annotations))
        if doc is None:
            raise SystemExit("Arvest did not take the result: see the message above.")
        print(f"👍 {{title}}: in your documents, folder {{RESULTS}}")
        show(doc)
        return doc

    def slugify(s):
        return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")[:80] or "item"
    """)


# What a notebook needs: need() installs only what is missing (or older than asked), into the
# notebook's own Python (Colab, or a local environment: tools/setup_notebooks_env.sh).
NEED = """
import importlib.util, importlib.metadata, re, subprocess, sys
def need(*packages):
    \"\"\"Installs the packages (module, pip name[, least version[, "nodeps"]]) this Python lacks, or has older.
    A library already in use is never changed under it: if pip changes one, the cell says to restart.\"\"\"
    def old(module, least):
        if not least:
            return False
        try:
            have = [int(x) for x in re.findall(r"\\d+", importlib.metadata.version(module))[:3]]
        except importlib.metadata.PackageNotFoundError:
            return True
        return have < [int(x) for x in least.split(".")]
    missing = [p for p in packages if importlib.util.find_spec(p[0]) is None or (len(p) > 2 and old(p[0], p[2]))]
    if not missing:
        return
    in_use = {}   # the libraries this Python has loaded, and their versions
    names = importlib.metadata.packages_distributions()
    for top in {m.split(".")[0] for m in list(sys.modules)}:
        for dist in names.get(top, []):
            try:
                in_use[dist] = importlib.metadata.version(dist)
            except importlib.metadata.PackageNotFoundError:
                pass
    pip = [sys.executable, "-m", "pip", "install", "-q", "-U", "--disable-pip-version-check"]
    with_deps = [p[1] for p in missing if "nodeps" not in p[3:]]
    without = [p[1] for p in missing if "nodeps" in p[3:]]
    if with_deps:
        subprocess.run(pip + with_deps, check=True)
    if without:   # its own requirements would replace a library Colab has already loaded
        subprocess.run(pip + ["--no-deps"] + without, check=True)
    asked = {re.split(r"[\\[ @<>=]", p[1])[0].lower().replace("_", "-") for p in missing}
    changed = []
    for dist, version in in_use.items():
        try:
            now = importlib.metadata.version(dist)
        except importlib.metadata.PackageNotFoundError:
            now = None
        if now != version and dist.lower().replace("_", "-") not in asked:
            changed.append(f"{dist} {version} → {now}")
    if changed:
        raise SystemExit("Installing changed a library already in use (" + ", ".join(changed) + "): "
                         "restart the session (Colab: Runtime › Restart session), then run this cell again.")
    # A version loaded earlier in this session would stay in memory: forget it, so the new one is imported.
    importlib.invalidate_caches()
    for p in missing:
        for name in [m for m in sys.modules if m == p[0] or m.startswith(p[0] + ".")]:
            del sys.modules[name]
"""
PIP_ARVEST = 'need(("arvestapi", "arvestapi[widgets] @ git+https://github.com/ARVEST-APP/arvest-api.git", "0.2.4"), ("ipywidgets", "ipywidgets"), ("tqdm", "tqdm"), ("requests", "requests"))'
PIP_PREZI = 'need(("iiif_prezi3", "iiif-prezi3", None, "nodeps"), ("pydantic", "pydantic"), ("PIL", "pillow"))'   # its Pillow<=12 pin would break Colab's Pillow

# Arvest Learn's own records, added to an account as the collection pages add them; examples when
# an account has nothing a notebook can work on (so every notebook ends with a result in Arvest).
LEARN = '''
import unicodedata
LEARN_DATA = os.environ.get("ARVEST_LEARN_DATA") or "@RAW@/data/collections/"
EXAMPLES = {"image": ("fsa", "fsa-color"), "video": ("avignon", "excerpts")}   # FSA photographs; Café Müller excerpts (PeerTube)

def learn_json(path):
    """A file of Arvest Learn's collections (its site, or ARVEST_LEARN_DATA for a local copy)."""
    if LEARN_DATA.startswith("http"):
        return requests.get(LEARN_DATA + path, timeout=120).json()
    with open(os.path.join(LEARN_DATA, path), encoding="utf-8") as f:
        return json.load(f)

PAGE_KEY = "arvest_learn_page"   # in a document's own metadata: the page of the record it was made from (the site writes it too)

def fold(s):
    """Lower case, no accents, single spaces (as the site compares titles)."""
    s = unicodedata.normalize("NFD", str(s or ""))
    return re.sub(r"\s+", " ", "".join(ch for ch in s if not unicodedata.combining(ch))).lower().strip()

def media_url(config, c, name):
    """The address of a record's image or video (images kept by Arvest Learn's site: on the site)."""
    if name.startswith("http"):
        return name
    url = (c.get("image_url") or config["image_url"]).replace("{name}", name)
    return url if url.startswith("http") else "@SITE@/" + url.lstrip("/")

def learn_page(config, c, r):
    """A record's page at its source: its document's homepage, and how the document is found again."""
    if r.get("u"):
        return r["u"]
    if r.get("a"):
        return (c.get("record_url") or config["record_url"]).replace("{ir}", r["a"]).replace("{id}", r["i"])
    return media_url(config, c, r["m"][0])

def learn_folder(config, c):
    """Where a corpus's documents go: one folder per corpus, inside the collection's."""
    return f"{config.get('folder') or config['name']}/{c['title'].replace('/', '-')}"

def learn_documents(ar, docs=None, wanted=None):
    """
    {record page: document} for your documents made from Arvest Learn's records: by the page kept
    in their metadata, else by their manifest's homepage. `wanted` ({page: title}): only documents
    titled like one of these are read (one request each), the others are left alone.
    """
    docs = ar.get_documents() if docs is None else docs
    found, rest = {}, []
    for d in docs or []:
        if not d.editable:
            continue
        if d._meta.get(PAGE_KEY):
            found.setdefault(d._meta[PAGE_KEY], d)
        else:
            rest.append(d)
    if wanted is not None:
        titles = {fold(t)[:80] for page, t in wanted.items() if page not in found}
        rest = [d for d in rest if fold(d.title).rstrip("…")[:80] in titles]
    for d in rest:
        for h in (d.get_content() or {}).get("homepage") or []:
            if h.get("id") and h["id"] not in found:
                found[h["id"]] = d
    return found

def describe_record(doc, config, c, r):
    """Writes a record's description into its document's manifest, as the collection pages do."""
    page = learn_page(config, c, r)
    content = doc.get_content(refresh=True)
    aid = next((i["title"] for i in c.get("irs") or [] if i.get("id") == r.get("a")), r.get("a"))
    content["label"] = {"fr": [r["t"]]}
    content["metadata"] = [{"label": {"fr": [k]}, "value": {"fr": [v]}} for k, v in [
        ("Cote", r.get("c")), ("Date", r.get("d")), ("Corpus", c["title"]),
        ("Instrument de recherche", f"{aid} ({r['a']})" if r.get("a") else ""), ("Classement", " › ".join(r.get("p") or [])),
        ("Lieux", " ; ".join(r.get("g") or [])), ("Personnes", " ; ".join(r.get("h") or [])), ("Sujets", " ; ".join(r.get("s") or [])),
        ("Note", r.get("n")), ("Notice", page), ("Source", config.get("source_note")), ("Droits", c.get("rights"))] if v]
    content["homepage"] = [{"id": page, "type": "Text", "format": "text/html", "label": {"fr": [r["t"]]}}]
    content["requiredStatement"] = {"label": {"fr": ["Attribution"]}, "value": {"fr": [c.get("attribution") or config.get("attribution")]}}
    doc.update_content(content)

def add_record(ar, config, c, r, data=None, types=None, mark=None, path=None):
    """
    One record of Arvest Learn's collections as a document of your Arvest, as its collection pages
    add it (same folder, description, metadata, page and credit), with `data` in its Data. `path`:
    a file of yours that shows it (an image you saved), instead of its address. A record of several
    images gets its first here (the site's pages add them all). Returns the document, or None.
    """
    page = learn_page(config, c, r)
    media = path or r.get("v") or media_url(config, c, r["m"][0])
    doc = ar.add_document(media, title=r["t"], folder=learn_folder(config, c),
                          mark={**(mark or {"arvest_learn": "arvest-learn:examples"}), PAGE_KEY: page},
                          description=" · ".join(x for x in (r.get("c"), r.get("d"), c["title"]) if x), data=data or None)
    if doc is None:
        return None
    if types:
        doc.set_data({}, types=types)
    describe_record(doc, config, c, r)
    time.sleep(0.5)   # gently: Arvest's server fetches each media from its site
    return doc

def add_from_learn(ar, collection, corpus, records=None, n=6, add=True, mark=None):
    """
    Records of Arvest Learn's collections as documents of your Arvest, added as its collection pages
    add them (same folder, description, metadata, page and credit). Those already in your Arvest are
    found again (by their page), never added twice. Returns {record page: document}.
    """
    if collection == "pictoria":
        raise SystemExit("The Archives nationales ask programs not to download their images: add these documents from Arvest Learn's collection page.")
    config = learn_json(f"{collection}/corpora.json")
    c = next(x for x in config["corpora"] if x["id"] == corpus)
    if records is None:
        records = learn_json(f"{collection}/corpus/{corpus}.json")["records"][:n]
    mine = learn_documents(ar, ar.get_documents(folder=config.get("folder") or config["name"]))
    out = {}
    for r in tqdm(records, desc="Your Arvest"):
        page = learn_page(config, c, r)
        if page in mine or not add:
            if page in mine:
                out[page] = mine[page]
            continue
        doc = add_record(ar, config, c, r, mark=mark,
                         data={k: v for k, v in {"year": (r.get("y") or [None])[0], "places": r.get("g"), "people": r.get("h"),
                                                 "subjects": r.get("s")}.items() if v})
        if doc is not None:
            out[page] = doc
    return out

def examples(ar, kind=None):
    """When you have no documents (of this kind) yet, adds Arvest Learn's examples to your Arvest, so the notebook has something to work on."""
    kinds = [kind] if isinstance(kind, str) else list(kind or [])
    docs = ar.get_documents() or []
    if kinds:
        if any(k in kinds for k in ar.kinds(docs).values()):   # read several at a time, kept for the list that follows
            return []
    elif docs:
        return []
    what = "video" if {"video", "audio"} & set(kinds) else "image"
    collection, corpus = EXAMPLES[what]
    print(f"You have no {' or '.join(kinds) or ''} documents yet: adding Arvest Learn's examples to your Arvest (they stay, as if added from Arvest Learn).")
    return list(add_from_learn(ar, collection, corpus).values())
'''.replace("@RAW@", RAW).replace("@SITE@", SITE)

# Manifests: arvestapi.iiif builds them and their annotations, as Arvest writes them.
MANIFESTS = """
import mimetypes
from arvestapi.iiif import file_info, new_manifest, annotation, add_annotations, painted
"""


def setup(nb, pips=(), imports="", note=""):
    nb.md(f"## Setup\n\nRun this cell first: it installs what the notebook needs and defines a few helpers (its code is folded: double-click it to see it). {note}".strip())
    lines = ['print("Installing what is missing…")', dedent(NEED), PIP_ARVEST if nb.uses_arvest else "", *pips, "", helpers(nb) if nb.uses_arvest else "",
             dedent(LEARN) if nb.uses_arvest else "", dedent(imports), 'print("👍 Ready")']
    nb.code("\n".join(l for l in lines if l is not None), title="⚙️ Setup: run me first")


def connect_step(nb, text=""):
    nb.step("Connect to Arvest", text or "Your Arvest account on arvest.app: the cell asks for your email, then your password (hidden). Nothing is saved in the notebook.")
    nb.code("ar = connect()")


def pick_step(nb, title, text, kind=None, multiple=True, folder=None, what="documents", var="picker"):
    """A step that shows the document picker; the next cell reads what was chosen."""
    nb.step(title, dedent(text) + "\n\nTick them in the list (a folder menu, kinds and a search help), **then run the next cell**. Without widgets, the cell asks in words instead. If you have none yet, Arvest Learn's examples are added to your Arvest first.")
    args = [f'kind={kind!r}' if kind else None, f'folder={folder!r}' if folder else None,
            "multiple=False" if not multiple else None, f'what={what!r}' if what != "documents" else None]
    nb.code(f"examples(ar{', ' + repr(kind) if kind else ''})   # only if you have no such documents yet\n"
            f"{var} = pick_documents(ar" + "".join(f", {a}" for a in args if a) + f")\n{var}")


def cleanup_step(nb, also_local="_downloads"):
    nb.md(f"""
## Clean up

What this notebook made in your Arvest is marked, so it can be found again: the cell lists it, and removes it (with the files behind it) when you set `REMOVE = True`. ⚠️ There is no going back. Values it added to your own documents' Data stay, and so do examples added from Arvest Learn (remove them in Arvest if you wish).
""")
    nb.code(f'''
REMOVE = False
clean_up(ar, really=REMOVE)

import shutil
shutil.rmtree("{also_local}", ignore_errors=True)   # the files downloaded into this session
''')


def next_md(nb, links):
    nb.md("## Next\n\n" + "\n".join(f"- [{t}]({u})" for t, u in links))


NB = []


def notebook(**kw):
    nb = Notebook(**kw)
    NB.append(nb)
    return nb


def site_nb(id):
    """The address of another notebook's page, for "Next" links."""
    return f"{SITE}/notebooks.html#{id}"


# ================================================================== Arvest basics

nb = notebook(id="connect-and-explore", section="arvest", title="Connect to Arvest and look around",
    lead="Log in to your Arvest account from Python, see your documents by folder and by kind, choose one and read its IIIF manifest: the first steps of every other notebook.",
    schema="account", task="Get started", media="Any", level="Beginner", minutes=10,
    needs="An Arvest account ([arvest.app](https://arvest.app))",
    steps=["Connect to Arvest", "Your documents and their folders", "Choose a document", "Read its manifest", "Open it in Arvest", "Make your first project"])
setup(nb, imports="import collections")
connect_step(nb)
nb.step("Your documents and their folders", """
A *document* in Arvest is a IIIF manifest: a small JSON file that brings together media (images, a video, a sound), their metadata and annotations. Here are yours, counted by folder (documents added from Arvest Learn go into a folder per corpus). `ar.get_documents(folder=…)` gives those of one folder.
""")
nb.code('''
docs = ar.get_documents()
print(f"{len(docs)} documents\\n")
for folder, n in sorted(collections.Counter(d.folder or "(no folder)" for d in docs).items()):
    print(f"{n:>5}  {folder}")
''')
pick_step(nb, "Choose a document", "One of your documents, to look inside.", multiple=False, what="document")
nb.step("Read its manifest", "`get_content()` returns the manifest as a Python dict: its title, its metadata, its pages. `kind` says what it shows; `painted()` what its first page shows (for a video uploaded to Arvest, its PeerTube page); `data` its values in Arvest's Data tab.")
nb.code('''
doc = picker.document
content = doc.get_content()
print("Title:", iiif.label_of(content.get("label")))
print("Kind:", doc.kind, "·", len(doc.pages()), "page(s)")
for entry in content.get("metadata", [])[:12]:
    print(f"  {iiif.label_of(entry.get('label'))}: {iiif.label_of(entry.get('value'))[:120]}")
print("Its first page shows:", doc.media_url())
print("Its data:", doc.data or "(none)")
print("Annotations kept in it:", len(doc.annotations()))
''')
nb.step("Open it in Arvest", "Each document has its own page, open to anyone who has its address.")
nb.code('''
show(doc)
print("Your documents:", ar._servers["viewer"] + "/documents")
''')
nb.step("Make your first project", "A project is a workspace where documents sit side by side with notes, links and drawings. This one holds the document you chose and a note: open it, move things around, add more.")
nb.code('''
project = ar.create_project(title=f"First steps · {doc.title}"[:100], documents=[doc], metadata=MARK,
                            note=f"<h2>{doc.title}</h2><p>Made from a notebook (Arvest Learn). Drag documents from your list into this workspace.</p>")
print("👍 Your project:", project.view_url())
''')
cleanup_step(nb)
next_md(nb, [("Upload files from your computer", site_nb("upload-media")), ("Link to online media", site_nb("link-online-media"))])

# ------------------------------------------------------------------
nb = notebook(id="upload-media", section="arvest", title="Upload files from your computer",
    lead="Send a batch of images, videos or sounds to Arvest: each becomes a document, in a folder, with a description and data values you choose.",
    schema="upload", task="Add content", media="Images · Video · Audio", level="Beginner", minutes=10,
    needs="An Arvest account; a few files (images, videos, sounds), or example photographs",
    steps=["Choose the files to upload", "Connect to Arvest", "Upload them as documents", "Give them data values"])
setup(nb)
nb.step("Choose your files", "The cell opens a file picker: choose images (JPEG, PNG, WebP), videos (MP4, WebM, MOV) or sounds (MP3, WAV, M4A) from your computer. They are copied into this session, in `my_files/`.")
nb.code('''
FOLDER = "my_files"
os.makedirs(FOLDER, exist_ok=True)
try:
    from google.colab import files
    for name, data in files.upload().items():
        open(os.path.join(FOLDER, name), "wb").write(data)
except ImportError:
    print(f"Not in Colab: put your files in {FOLDER}/")

ACCEPTED = (".jpg", ".jpeg", ".png", ".webp", ".mp4", ".webm", ".mov", ".m4v", ".mp3", ".wav", ".m4a", ".ogg")
paths = sorted(os.path.join(FOLDER, f) for f in os.listdir(FOLDER) if f.lower().endswith(ACCEPTED))
if not paths:   # nothing chosen: three example photographs (FSA, free to use), to see how it works
    print("No files: three example photographs instead (FSA colour photographs, Library of Congress, free to use).")
    for r in learn_json("fsa/corpus/fsa-color.json")["records"][:3]:
        paths.append(download(r["tn"], FOLDER, name=slugify(r["t"])[:60] + ".jpg"))
        time.sleep(0.5)
print(f"🔍 {len(paths)} files ready to upload")
''')
connect_step(nb)
nb.step("Upload them as documents", "`add_document()` does what Arvest's own upload does: the file goes to Arvest, and a document is made to show it. They go in the folder `UPLOAD_FOLDER` of your documents.")
nb.code('''
UPLOAD_FOLDER = RESULTS + "/Uploads"
uploaded = []
for path in tqdm(paths, desc="Uploading"):
    doc = ar.add_document(path, title=os.path.basename(path), description="Uploaded from a notebook (Arvest Learn).",
                          folder=UPLOAD_FOLDER, mark=MARK)
    if doc:
        uploaded.append(doc)
print(f"👏 {len(uploaded)} documents in Arvest, in {UPLOAD_FOLDER}")
show(uploaded)
''')
nb.step("Give them data values", """
A document's **data** (the *Data* tab of its information in Arvest) are values of your own: a year, a place, a subject, a list of names. Arvest's Documents page filters and sorts by them, and its graph view plots them. Change the values below to yours.
""")
nb.code('''
for doc in tqdm(uploaded, desc="Data"):
    doc.set_data({"subject": "workshop", "year": 2026, "rights": "© the photographer"})
print("👍 Done: in Arvest, open a document's information › Data")
''')
cleanup_step(nb, "my_files")
next_md(nb, [("Create a IIIF manifest from your images", site_nb("create-image-manifest"))])

# ------------------------------------------------------------------
nb = notebook(id="link-online-media", section="arvest", title="Link to media that are online",
    lead="Make documents of images, videos (YouTube, PeerTube) and sounds that are already on the web, without downloading them.",
    schema="link-media", task="Add content", media="Images · Video", level="Beginner", minutes=5,
    needs="An Arvest account, addresses of online media you may use",
    steps=["List the addresses", "Connect to Arvest", "Make documents of them", "Give them data values"])
setup(nb)
nb.step("List the addresses", """
Direct addresses of files (an image's `.jpg`), or of videos on YouTube or PeerTube. Only media you are allowed to use: the examples are FSA colour photographs of the Library of Congress (no known restrictions on publication).
""")
nb.code('''
ONLINE_MEDIA = [
    "https://tile.loc.gov/storage-services/service/pnp/fsac/1a34000/1a34600/1a34630v.jpg",
    "https://tile.loc.gov/storage-services/service/pnp/fsac/1a33000/1a33800/1a33849v.jpg",
    "https://tile.loc.gov/storage-services/service/pnp/fsac/1a35000/1a35000/1a35013v.jpg",
]
print(f"{len(ONLINE_MEDIA)} addresses")
''')
connect_step(nb)
nb.step("Make documents of them", "`add_document(<address>)` links the media (Arvest keeps the address and makes a thumbnail) and makes a document showing it.")
nb.code('''
linked = []
for url in tqdm(ONLINE_MEDIA, desc="Linking"):
    doc = ar.add_document(url, title=url.split("/")[-1], description=f"Linked from {url}", folder=RESULTS, mark=MARK)
    if doc:
        linked.append(doc)
print(f"👏 {len(linked)} documents")
show(linked)
''')
nb.step("Give them data values", "Values in each document's *Data* tab: here, where it comes from and on which terms.")
nb.code('''
for doc, url in zip(linked, ONLINE_MEDIA):
    doc.set_data({"source": url, "rights": "Library of Congress: no known restrictions on publication"})
print("👍 Done")
''')
cleanup_step(nb)
next_md(nb, [("Link to online IIIF manifests", site_nb("link-online-manifests"))])

# ------------------------------------------------------------------
nb = notebook(id="link-online-manifests", section="arvest", title="Add IIIF manifests from libraries and museums",
    lead="Many libraries, archives and museums publish their documents as IIIF manifests. Add some to your Arvest documents, then organise them with a folder and data values.",
    schema="link-manifest", task="Add content", media="IIIF manifests", level="Beginner", minutes=5,
    needs="An Arvest account, addresses of IIIF manifests",
    steps=["List the manifests", "Connect to Arvest", "Add them", "Give them data values"])
setup(nb)
nb.step("List the manifests", "The address of each manifest (it usually ends in `manifest.json` or `/manifest`). Look for the IIIF logo on a library's page.")
nb.code('''
ONLINE_MANIFESTS = [
    "https://iiif.harvardartmuseums.org/manifests/object/299843",
    "https://iiif.bodleian.ox.ac.uk/iiif/manifest/e32a277e-91e2-4a6d-8ba6-cc4bad230410.json",
    "https://www.e-codices.unifr.ch/metadata/iiif/gau-Fragment/manifest.json",
]
''')
connect_step(nb)
nb.step("Add them", "`link_document(<address>)` links a manifest: it stays where it is published (its images keep coming from the library), and opens in Arvest. Its title is the manifest's own.")
nb.code('''
added = [d for d in (ar.link_document(url, folder=RESULTS, mark=MARK) for url in tqdm(ONLINE_MANIFESTS, desc="Adding")) if d]
print(f"👏 {len(added)} documents added")
show(added)
''')
nb.step("Give them data values", "Values in each document's *Data* tab (to find, sort and plot your documents), not the manifest's own metadata, which stays as its library made it.")
nb.code('''
for doc in added:
    doc.set_data({"subject": "manuscripts", "pages": len(doc.pages())})
print("👍 Done")
''')
cleanup_step(nb)
next_md(nb, [("Draw a network from your documents", site_nb("network-from-metadata"))])

# ------------------------------------------------------------------
nb = notebook(id="create-image-manifest", section="arvest", title="Create a IIIF manifest from an image",
    lead="Build a IIIF manifest step by step around images of your Arvest documents, with the iiif-prezi3 package, then upload it and open it in Arvest. At the end, the one-line version.",
    schema="manifest", task="Add content", media="Images · IIIF manifests", level="Intermediate", minutes=20,
    needs="An Arvest account (your image documents, or Arvest Learn's examples)",
    steps=["Connect and choose images", "Read their size", "Build the manifest: canvas, annotation page, painting annotation, thumbnail", "Upload and open it", "The quick version"])
setup(nb, pips=[PIP_PREZI], imports=MANIFESTS + '''
import iiif_prezi3
from PIL import Image
''')
connect_step(nb)
pick_step(nb, "Choose images", "Your image documents: choose a few.", kind="image")
nb.step("Read their size", "A IIIF canvas needs the image's width and height: the cell downloads each image into this session to measure it.")
nb.code('''
chosen = picker.documents
info = {}
for d in tqdm(chosen, desc="Measuring"):
    try:
        path = d.download_media()
    except arvestapi.NotDownloadable as e:
        print("⏭️", d.title, "·", e)
        continue
    with Image.open(path) as im:
        info[d.id] = {"width": im.width, "height": im.height, "url": d.media_url(),
                      "format": mimetypes.guess_type(path)[0] or "image/jpeg"}
info
''')
nb.step("Build the manifests", """
A manifest holds **canvases** (pages); a canvas holds an **annotation page**, whose **painting annotation** puts the image on it:

```
Manifest ─ Canvas ─ AnnotationPage ─ Annotation (motivation: painting) ─ body: the image
```

The addresses (`id`) are placeholders: once the manifest is uploaded, Arvest gives it its own address.
""")
nb.code('''
manifests = {}
chosen = [d for d in chosen if d.id in info]   # those that could be measured
for d in chosen:
    i = info[d.id]
    manifest = iiif_prezi3.Manifest(id=f"https://placeholder.org/{slugify(d.title)}.json", label={"en": [d.title]})
    canvas = iiif_prezi3.Canvas(id="https://placeholder.org/canvas/1", label={"en": [d.title]}, width=i["width"], height=i["height"])
    page = iiif_prezi3.AnnotationPage(id="https://placeholder.org/canvas/1/page/1")
    page.items.append(iiif_prezi3.Annotation(
        id="https://placeholder.org/canvas/1/page/1/1", motivation="painting",
        target="https://placeholder.org/canvas/1",
        body={"id": i["url"], "type": "Image", "format": i["format"], "width": i["width"], "height": i["height"]}))
    canvas.items.append(page)
    manifest.items.append(canvas)
    if d.thumbnail_url:
        manifest.thumbnail = [{"id": d.thumbnail_url, "type": "Image", "format": "image/webp"}]
    manifests[d.id] = manifest
print(manifests[chosen[0].id].json(indent=2)[:1500])
''')
nb.step("Upload and open them", "`upload_document()` sends each manifest to Arvest, which keeps it and gives it (and its pages) its own address.")
nb.code('''
made = []
for d in tqdm(chosen, desc="Uploading"):
    doc = ar.upload_document(json.loads(manifests[d.id].json()), title=f"{d.title} (manifest)", folder=RESULTS, mark=MARK)
    if doc:
        made.append(doc)
show(made)
''')
nb.step("The quick version", "`arvestapi.iiif.new_manifest()` does all of the above in one call, with plain Python dictionaries.")
nb.code('''
for d in tqdm(chosen, desc="Quick version"):
    manifest = new_manifest(d.title, info[d.id]["url"], {k: v for k, v in info[d.id].items() if k != "url"} | {"type": "Image"}, thumbnail=d.thumbnail_url)
    show(ar.upload_document(manifest, title=f"{d.title} (quick manifest)", folder=RESULTS, mark=MARK))
''')
cleanup_step(nb)
next_md(nb, [("Lay images out by similarity", site_nb("image-embeddings-projection"))])

# ------------------------------------------------------------------
DESCRIBE = r'''
import copy, numbers
import pandas as pd
from IPython.display import display
LIST_SEP = " | "   # a list of values in one cell: "Paris | Lyon"

def text(v):
    """A value as the table shows it: text; a list joined by LIST_SEP; whole numbers without ".0"."""
    if isinstance(v, list):
        return LIST_SEP.join(text(x) for x in v)
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    if isinstance(v, numbers.Number) and not isinstance(v, bool):
        return str(int(v)) if float(v).is_integer() else str(v)
    return str(v).strip()

def value(cell, was=None):
    """A cell read back as a value: a list when it was one (or holds LIST_SEP), a number when it reads as one, else text; None when empty."""
    t = text(cell)
    if t == "":
        return None
    if isinstance(was, list) or LIST_SEP.strip() in t:
        return [x.strip() for x in t.split(LIST_SEP.strip()) if x.strip()]
    if re.fullmatch(r"-?\d+", t) and not (isinstance(was, str) and was.startswith("0")):
        return int(t)
    if re.fullmatch(r"-?\d+\.\d+", t):
        return float(t)
    return t

def read_table(ar, docs, manifest=True, library=True):
    """Your documents as a table, one row each: title, description, folder, "data: …" (the Data tab),
    "manifest: …" (the metadata inside documents Arvest keeps) and "library: …" (library metadata)."""
    formats = (ar.get_metadata_formats() or []) if library else []
    rows = []
    for d in tqdm(docs, desc="Reading"):
        row = {"id": str(d.id), "title": d.title or "", "description": d.description or "", "folder": d.folder}
        for k, v in d.data.items():
            row[f"data: {k}"] = text(v)
        if manifest and d.editable:
            for e in (d.get_content(refresh=True) or {}).get("metadata") or []:
                row[f"manifest: {iiif.label_of(e.get('label'))}"] = iiif.label_of(e.get("value"))
        if formats:
            for k, v in (d.get_metadata() or {}).items():
                row[f"library: {k}"] = text(v)
        rows.append(row)
    table = pd.DataFrame(rows).set_index("id").fillna("").astype(str)
    empty = [c for c in table.columns if c.startswith("library: ") and not table[c].str.strip().any()]
    return table.drop(columns=empty)   # your format's terms nobody filled: add a column "library: …" to fill one

def changes(before, after, every_column=False):
    """What differs between two tables, cell by cell: (id, column, old, new). A column missing
    from `after` is left as it is (with every_column=True: emptied)."""
    columns = list(after.columns) + ([c for c in before.columns if c not in after.columns] if every_column else [])
    out = []
    for id in after.index:
        for col in columns:
            old = text(before.at[id, col]) if (id in before.index and col in before.columns) else ""
            new = text(after.at[id, col]) if col in after.columns else ""
            if old != new:
                out.append((id, col, old, new))
    return out

def set_manifest_metadata(content, label, new):
    """Changes one entry of a manifest's metadata (made when missing, removed when empty)."""
    entries = content.setdefault("metadata", [])
    for e in list(entries):
        if iiif.label_of(e.get("label")) == label:
            if new == "":
                entries.remove(e)
            else:
                lang = next(iter(e.get("value") or {}), "none") if isinstance(e.get("value"), dict) else "none"
                e["value"] = {lang: [new]}
            return
    if new != "":
        entries.append({"label": {"none": [label]}, "value": {"none": [new]}})

def write(ar, docs, todo):
    """Writes changes (from changes()) to the documents: one save per kind of field and document."""
    by_doc = {}
    for id, col, old, new in todo:
        by_doc.setdefault(id, []).append((col, new))
    done, skipped = [], []
    for id, cols in tqdm(by_doc.items(), desc="Writing"):
        d = docs[id]
        fields = {c: new for c, new in cols if c in ("title", "description")}
        data = {c[6:]: new for c, new in cols if c.startswith("data: ")}
        manifest = {c[10:]: new for c, new in cols if c.startswith("manifest: ")}
        library = {c[9:]: new for c, new in cols if c.startswith("library: ")}
        ok = True
        if fields:
            ok &= d.update(**fields)
        for c, new in cols:
            if c == "folder":
                ok &= d.set_folder(new)
        if data:
            values = dict(d.data)
            for k, new in data.items():
                v = value(new, was=values.get(k))
                if v is None:
                    values.pop(k, None)
                else:
                    values[k] = v
            ok &= d.set_data(values, replace=True)
        if manifest:
            if not d.editable:
                skipped.append(f"{d.title}: its manifest belongs to its library (linked), so its metadata stays as published")
            else:
                content = copy.deepcopy(d.get_content(refresh=True))
                for label, new in manifest.items():
                    set_manifest_metadata(content, label, new)
                ok &= d.update_content(content) is not None
        if library:
            record = dict(d.get_metadata() or {})
            record.update(library)
            ok &= d.update_metadata(record) is not None
        (done if ok else skipped).append(d if ok else f"{d.title}: Arvest refused a change (see the message above)")
    for s in skipped:
        print("⏭️", s)
    return done
'''

nb = notebook(id="edit-descriptions", section="arvest", title="Edit titles, descriptions and data in a table",
    lead="Read your documents into a table (title, description, folder, Data values, the metadata in their manifest, library metadata), change it in the notebook or in a spreadsheet, see what will change, then write it back to Arvest; the old values can be put back.",
    schema="describe", task="Describe", media="Any", level="Beginner", minutes=15,
    needs="An Arvest account (your documents, or Arvest Learn's examples)",
    steps=["Connect to Arvest", "Choose documents", "Read them into a table", "Change the table, here or in a spreadsheet", "See what will change",
           "Write the changes to Arvest", "Gather them in a project", "Put the old values back (if you wish)"])
setup(nb, pips=['need(("pandas", "pandas"))'], imports=DESCRIBE)
connect_step(nb)
pick_step(nb, "Choose documents", "The documents to describe: a few, or a whole folder (choose it in the folder menu, then tick them all).")
nb.step("Read them into a table", """
One row per document, one column per field:

- **title**, **description**, **folder**: as Arvest's Documents page shows them;
- **data: …**: the values of the *Data* tab (lists are written `Paris | Lyon`); Arvest's lists filter and sort by them, its graph plots them;
- **manifest: …**: the metadata written inside the document's IIIF manifest (*Date*, *Lieux*…), for documents Arvest keeps (uploaded or made in Arvest; a linked manifest belongs to its library);
- **library: …**: the document's record in your library metadata format (Dublin Core…), if you made one in Arvest: the terms filled in at least once (add a column, `library: creator` for instance, to fill another).

A copy is kept as `before.csv`: the last step puts these values back.
""")
nb.code('''
docs = {str(d.id): d for d in picker.documents}
before = read_table(ar, docs.values())
before.to_csv("before.csv")
print(f"{len(before)} documents, {len(before.columns)} columns:", ", ".join(before.columns))
display(before.head(20))
''')
nb.step("Change the table", """
Two ways, as you prefer:

- **here**, in Python: the cell gives three examples (a new Data value for all, a value read from the title, one cell). Change them, or remove them.
- **in a spreadsheet**: set `SPREADSHEET = True`. The cell saves the table as `my_documents.csv` (Colab downloads it), you change it in LibreOffice, Excel or Google Sheets and save it as CSV, then the cell reads it back (Colab asks for the file).

An emptied cell removes that value; a new column `data: …` adds a Data value; a column you delete is left as it is. Keep the `id` column: it says which document each row is.
""")
nb.code(r'''
table = before.copy()

# 1. the same Data value for every document (a new column):
table["data: workshop"] = "Arvest Learn"
# 2. a year read from the title, for documents that have none yet:
if "data: year" not in table:
    table["data: year"] = ""
table["data: year"] = [y or (m.group(0) if (m := re.search(r"\b(1[5-9]\d\d|20\d\d)\b", t)) else "") for t, y in zip(table["title"], table["data: year"])]
# 3. one cell (uncomment): the description of the first document
# table.loc[table.index[0], "description"] = "Seen at the workshop."

SPREADSHEET = False
if SPREADSHEET:
    table.to_csv("my_documents.csv")
    try:
        from google.colab import files
        files.download("my_documents.csv")
        input("Change my_documents.csv in a spreadsheet, save it as CSV, then press Enter here and choose it… ")
        name, content = next(iter(files.upload().items()))
        open("my_documents.csv", "wb").write(content)
    except ImportError:
        input("Change my_documents.csv (next to this notebook) in a spreadsheet, save it as CSV, then press Enter… ")
    table = pd.read_csv("my_documents.csv", dtype=str, keep_default_na=False).set_index("id")
print("👍 The table is ready: run the next cell to see what will change")
''')
nb.step("See what will change", "Nothing is written yet: here is every cell that differs from Arvest, old value and new.")
nb.code('''
todo = [c for c in changes(before, table) if c[0] in docs]
if not todo:
    print("Nothing to change: the table is as Arvest has it.")
else:
    display(pd.DataFrame([(docs[id].title, col, old, new) for id, col, old, new in todo], columns=["document", "field", "now", "will be"]))
    print(f"{len(todo)} changes in {len({c[0] for c in todo})} documents")
''')
nb.step("Write the changes to Arvest", "Each document is saved once per kind of field (its information, its Data, its manifest, its library record). Open one in Arvest: *information › Data*, or its metadata.")
nb.code('''
changed = write(ar, docs, todo)
print(f"👏 {len(changed)} documents changed in Arvest")
''')
nb.step("Gather them in a project", "A project with the documents you changed, and a note that lists the changes: the notebook's record of what it did, to open in Arvest. (Clean up removes this project, not your changes.)")
nb.code('''
lines = "".join(f"<li><b>{docs[id].title}</b> · {col}: {old or '—'} → {new or '—'}</li>" for id, col, old, new in todo[:40])
project = ar.create_project(title=f"Described from a notebook · {time.strftime('%Y-%m-%d %H:%M')}", documents=changed or list(docs.values())[:12],
                            metadata=MARK, description="Made by an Arvest Learn notebook.",
                            note=f"<h2>What changed</h2><ul>{lines}</ul>" + (f"<p>… and {len(todo) - 40} more.</p>" if len(todo) > 40 else ""))
print("👍 The project:", project.view_url())
''')
nb.step("Put the old values back (if you wish)", "Set `UNDO = True` and run the cell: it reads the documents again and writes back what `before.csv` holds (also emptying the columns you added).")
nb.code('''
UNDO = False
if UNDO:
    saved = pd.read_csv("before.csv", dtype=str, keep_default_na=False).set_index("id")
    now = read_table(ar, docs.values())
    back = write(ar, docs, [c for c in changes(now, saved, every_column=True) if c[0] in docs])
    print(f"↩️ {len(back)} documents as they were")
''')
cleanup_step(nb)
next_md(nb, [("Build a project from code", site_nb("build-project")), ("A network from metadata", site_nb("network-from-metadata"))])

# ------------------------------------------------------------------
PROJECT = r'''
import copy, uuid, collections
from IPython.display import display
from arvestapi.project import new_workspace, document_item, note_item
GROUP_COLOURS = ["#800080", "#e4572e", "#f0a202", "#2e9e5b", "#1f7a8c", "#3d5a80", "#c2185b", "#6d4c41"]   # Arvest's

def metadata_item(x, y, width=520, height=440):
    """A Metadata object: linked to documents, it shows their metadata."""
    return {"uuid": str(uuid.uuid4()), "x": round(x), "y": round(y), "z": 10, "width": width, "height": height,
            "rotation": 0, "selected": False, "item_type": "metadata", "font_size": 16}

def link(a, b, label=None):
    """A link between two objects of a workspace (their dicts), as the editor draws one."""
    edge = {"source": a["uuid"], "target": b["uuid"], "selected": False}
    if label:
        edge["label"] = label
    return edge

def group(name, members, n=0):
    """A named group of objects, ringed in its colour."""
    return {"uuid": str(uuid.uuid4()), "name": str(name)[:60], "items": [m["uuid"] for m in members],
            "colour": GROUP_COLOURS[n % len(GROUP_COLOURS)], "highlight": True}

def value_of(doc, name):
    """A document's folder (name "folder"), or one of its Data values (a list's first)."""
    if name == "folder":
        return doc.folder or "(no folder)"
    v = doc.data.get(name)
    if isinstance(v, list):
        v = v[0] if v else None
    if v in (None, "") and name in ("year", "date"):   # else a year in its title
        m = re.search(r"\b(1[5-9]\d\d|20\d\d)\b", doc.title or "")
        v = m.group(0) if m else None
    return v
'''

nb = notebook(id="build-project", section="arvest", title="Build a project from code",
    lead="Write a project as JSON: your documents laid out by a rule (a grid, a timeline, a column per folder), groups, links, notes and a Metadata object; upload it to Arvest, then read it back and change it.",
    schema="project", task="Organise", media="Any", level="Intermediate", minutes=20,
    needs="An Arvest account (your documents, or Arvest Learn's examples)",
    steps=["Connect to Arvest", "Choose documents", "Choose a layout", "Write the project's JSON", "Upload it as a project", "Read it back and change it"])
setup(nb, imports=PROJECT)
connect_step(nb)
pick_step(nb, "Choose documents", "The documents of the project: from a few to a few dozen.")
nb.step("Choose a layout", """
- `LAYOUT`: `"grid"`, `"timeline"` (left to right by a Data value, `ORDER_BY`: a year, a date; a year in the title when there is none) or `"folders"` (a column per folder);
- `GROUP_BY`: each value is a group, ringed in its colour in the editor (`"folder"`, a Data value, or `None`);
- `SIZE`, `GAP`: each document's box and the space between, in the workspace's units.
""")
nb.code('''
LAYOUT = "timeline"
ORDER_BY = "year"
GROUP_BY = "folder"
SIZE, GAP = 600, 120
TITLE = "My project, from a notebook"
DESCRIPTION = "Made by an Arvest Learn notebook."

docs = picker.documents
positions, labels = {}, []   # where each document goes; titles above the columns
step = SIZE + GAP
if LAYOUT == "timeline" and not any(value_of(d, ORDER_BY) not in (None, "") for d in docs):
    print(f"None of these documents has a {ORDER_BY!r}: a grid instead.")
    LAYOUT = "grid"
if LAYOUT == "timeline":
    values = sorted({str(value_of(d, ORDER_BY)) for d in docs if value_of(d, ORDER_BY) not in (None, "")})
    columns = {v: [d for d in docs if str(value_of(d, ORDER_BY)) == v] for v in values}
    missing = [d for d in docs if value_of(d, ORDER_BY) in (None, "")]
    if missing:
        columns[f"no {ORDER_BY}"] = missing
elif LAYOUT == "folders":
    columns = collections.defaultdict(list)
    for d in docs:
        columns[d.folder or "(no folder)"].append(d)
    columns = dict(sorted(columns.items()))
else:
    per_row = max(1, min(6, round(len(docs) ** 0.5 + 0.49)))
    columns = {}
    for n, d in enumerate(docs):
        columns.setdefault(n % per_row, []).append(d)
for c, (name, ds) in enumerate(columns.items()):
    if LAYOUT != "grid":
        labels.append((c * step, -260, name))
    for r, d in enumerate(ds):
        positions[d.id] = (c * step, r * step)
print(f"{LAYOUT}: {len(columns)} columns, {len(docs)} documents")
''')
nb.step("Write the project's JSON", """
A project's content is plain JSON: a list of **workspaces**, each with its **items** (documents, notes, objects: each a box `x, y, width, height` and its `item_type`), its **edges** (links, between two items' `uuid`), its **groups** and its annotations. The cell builds one workspace, shows its beginning and saves it as `project.json`.
""")
nb.code('''
ws = new_workspace("Main workspace")
kinds = ar.kinds(docs)   # a sound shows its waveform and spectrogram; every player its controls
items = {d.id: document_item(*positions[d.id], SIZE, SIZE, d.get_full_url(), sound_view="both" if kinds[d.id] == "audio" else None) for d in docs}
ws["items"] += list(items.values())
ws["items"] += [note_item(x, y, f"<h2>{name}</h2>", width=SIZE, font_size=28) for x, y, name in labels]
ws["items"].append(note_item(0, -620, f"<h1>{TITLE}</h1><p>{len(docs)} documents, laid out by {LAYOUT}{f' ({ORDER_BY})' if LAYOUT == 'timeline' else ''}.</p>", width=2 * SIZE))

if GROUP_BY:   # one group per value
    members = collections.defaultdict(list)
    for d in docs:
        v = value_of(d, GROUP_BY)
        if v not in (None, ""):
            members[str(v)].append(items[d.id])
    ws["groups"] = [group(name, ms, n) for n, (name, ms) in enumerate(sorted(members.items())) if len(ms) < len(docs) or len(members) == 1]

if LAYOUT == "timeline":   # each document linked to the next in time
    order = sorted(docs, key=lambda d: positions[d.id])
    ws["edges"] += [link(items[a.id], items[b.id], "then") for a, b in zip(order, order[1:])]

meta = metadata_item(-2 * SIZE, 0)   # a Metadata object, linked to every document: click one to see its metadata
ws["items"].append(meta)
ws["edges"] += [link(meta, item) for item in items.values()]

project_json = {"name": TITLE, "description": DESCRIPTION, "authors": [], "thumbnail_url": None,
                "workspaces": [ws], "current_workspace": 0, "documents": None}
json.dump(project_json, open("project.json", "w"), indent=1, ensure_ascii=False)
print(f"{len(ws['items'])} items, {len(ws['edges'])} links, {len(ws['groups'])} groups · saved as project.json\\n")
print(json.dumps(project_json, indent=1, ensure_ascii=False)[:1200], "…")
''')
nb.step("Upload it as a project", """
`create_project()` sends the JSON to Arvest as a new project. A project JSON you already have (one this notebook saved, or a project's content from elsewhere) goes the same way: put its file name in `PROJECT_FILE` (in Colab, upload it in the *Files* panel first).
""")
nb.code('''
project = ar.create_project(title=TITLE, description=DESCRIPTION, user_workspace=project_json, metadata=MARK)
print("👍 Your project:", project.view_url())

PROJECT_FILE = None   # e.g. "my_project.json"
if PROJECT_FILE:
    other = json.load(open(PROJECT_FILE))
    other = other.get("userWorkspace", other)   # a whole project, or its content only
    copy_of = ar.create_project(title=f"{other.get('name') or PROJECT_FILE} (from a file)", user_workspace=other, metadata=MARK)
    print("👍 From the file:", copy_of.view_url())
''')
nb.step("Read it back and change it", "A project is read and changed the same way: here a note is added, and a second workspace (the same documents in a grid), then the project is saved again. Reload it in Arvest: the *Project* tab lists both workspaces.")
nb.code('''
again = ar.get_project(project.id)
content = copy.deepcopy(again.user_workspace)
first = content["workspaces"][0]
bottom = max(i["y"] + i["height"] for i in first["items"])
first["items"].append(note_item(0, bottom + GAP, "<p>Added later, from the notebook.</p>"))

grid = new_workspace("All in a grid")
per_row = max(1, round(len(docs) ** 0.5 + 0.49))
grid["items"] = [document_item((n % per_row) * step, (n // per_row) * step, SIZE, SIZE, d.get_full_url()) for n, d in enumerate(docs)]
content["workspaces"].append(grid)
again.update_workspace(content)
print(f"👍 {len(content['workspaces'])} workspaces:", ", ".join(w["name"] for w in content["workspaces"]))
print(again.view_url())
''')
cleanup_step(nb)
next_md(nb, [("Edit titles, descriptions and data in a table", site_nb("edit-descriptions")), ("A network from metadata", site_nb("network-from-metadata"))])

# ------------------------------------------------------------------
ANNOTATIONS_TABLE = r'''
import copy, collections
import pandas as pd
from IPython.display import display
COLUMNS = ["document", "page", "kind", "text", "tags", "description", "region", "start", "end", "status", "id"]
KINDS = ["comment", "tag", "transcription", "identification", "detail", "link", "question", "machine"]

def row_of(doc, page, a):
    """An annotation (W3C, as Arvest writes them) as a row of the table."""
    bodies = a.get("body") or []
    bodies = [bodies] if isinstance(bodies, dict) else bodies
    said = [b.get("value", "") for b in bodies if b.get("type") == "TextualBody" and b.get("purpose") in (None, "commenting", "transcribing", "identifying")]
    target = a.get("target")
    sel = (target.get("selector") or {}).get("value", "") if isinstance(target, dict) else (target.split("#", 1)[1] if isinstance(target, str) and "#" in target else "")
    xywh, t = re.search(r"xywh=(?:pixel:)?([\d.,]+)", sel), re.search(r"t=([\d.]+)(?:,([\d.]+))?", sel)
    return {"document": doc.title, "page": page + 1, "kind": a.get("arvest:kind") or a.get("motivation", ""),
            "text": re.sub("<[^>]+>", "", said[0]) if said else "",
            "tags": " | ".join(b.get("value", "") for b in bodies if b.get("purpose") == "tagging"),
            "description": next((b.get("value", "") for b in bodies if b.get("purpose") == "describing"), ""),
            "region": xywh.group(1) if xywh else "", "start": t.group(1) if t else "", "end": (t.group(2) or "") if t else "",
            "status": a.get("arvest:status", ""), "id": a.get("id", "")}

def table_of(docs):
    """The annotations kept in documents, one row each."""
    rows = []
    for d in tqdm(docs, desc="Reading"):
        for n, page in enumerate(iiif.pages(d.get_content(refresh=True) or {})):
            for ap in page.get("annotations") or []:
                rows += [row_of(d, n, a) for a in (ap or {}).get("items") or [] if isinstance(a, dict)]
    return pd.DataFrame(rows, columns=COLUMNS).fillna("")

def cell(row, name):
    v = row.get(name, "")
    return "" if v is None or (isinstance(v, float) and pd.isna(v)) else str(v).strip()

def check(row, docs):
    """The document, page and annotation a row asks for, or what is wrong with it."""
    name = cell(row, "document")
    doc = next((d for d in docs if name in (d.id, d.title)), None) or next((d for d in docs if d.title.lower() == name.lower()), None)
    if doc is None:
        return None, None, f"no chosen document is called {name!r}"
    pages = iiif.pages(doc.get_content() or {})
    n = int(float(cell(row, "page") or 1)) - 1
    if not 0 <= n < len(pages):
        return None, None, f"{doc.title} has {len(pages)} page(s), not {n + 1}"
    page, kind = pages[n], cell(row, "kind") or "comment"
    if kind not in KINDS:
        return None, None, f"kind {kind!r}: one of {', '.join(KINDS)}"
    region = [float(v) for v in cell(row, "region").split(",")] if cell(row, "region") else None
    if region and (len(region) != 4 or (page.get("width") and (region[0] + region[2] > page["width"] or region[1] + region[3] > page["height"]))):
        return None, None, f"the region {cell(row, 'region')} is not inside the page ({page.get('width')} × {page.get('height')})"
    t = (float(cell(row, "start")), float(cell(row, "end")) if cell(row, "end") else None) if cell(row, "start") else None
    if t and page.get("duration") and t[0] > page["duration"]:
        return None, None, f"starts at {t[0]} s, after the end ({page['duration']} s)"
    tags = [x.strip() for x in cell(row, "tags").split("|") if x.strip()]
    a = iiif.annotation(cell(row, "text") or None, canvas=page, xywh=region, t=t, kind=kind, tags=tags, description=cell(row, "description") or None)
    return doc, n, a
'''

nb = notebook(id="annotations-table", section="arvest", title="Annotations to and from a table",
    lead="Export the annotations of your documents to a table (CSV: text, tags, region, time), and turn a table you wrote (in a spreadsheet, or from another program) into annotations in Arvest.",
    schema="annotations-table", task="Annotate", media="Images · Video · Audio", level="Beginner", minutes=15,
    needs="An Arvest account (your documents, or Arvest Learn's examples)",
    steps=["Connect to Arvest", "Choose documents", "Their annotations as a table", "Write new annotations as a table", "Check the rows", "Add them in Arvest"])
setup(nb, pips=['need(("pandas", "pandas"))'], imports=ANNOTATIONS_TABLE)
connect_step(nb)
pick_step(nb, "Choose documents", "The documents whose annotations you want to read, or to annotate.")
nb.step("Their annotations as a table", """
One row per annotation: its document and page, its kind (comment, tag, transcription…), its text and tags, and where it is: a **region** `x,y,w,h` in the page's pixels, and/or a moment from **start** to **end** (seconds). `status` is *proposed* for a program's results not checked yet. The table is saved as `annotations.csv`, to open in a spreadsheet.
""")
nb.code('''
docs = picker.documents
existing = table_of(docs)
existing.to_csv("annotations.csv", index=False)
print(f"{len(existing)} annotations in {len(docs)} documents · saved as annotations.csv")
display(existing.head(20))
''')
nb.step("Write new annotations as a table", """
The same columns (`status` and `id` are left out): `document` is a document's title (or id), `page` counts from 1, `kind` one of Arvest's kinds, `tags` separated by `|`; a `region`, a `start` (and `end`), both, or neither (the whole page).

The cell writes an example row or two per document (the middle of each picture, the first seconds of each video). Your own: a CSV with these columns (from a spreadsheet, or another program's results), its name in `NEW_ANNOTATIONS` (in Colab, upload it in the *Files* panel first).
""")
nb.code('''
NEW_ANNOTATIONS = None   # e.g. "my_annotations.csv"
if NEW_ANNOTATIONS:
    new = pd.read_csv(NEW_ANNOTATIONS, dtype=str, keep_default_na=False)
else:
    rows = []
    for d in docs:
        page = iiif.pages(d.get_content() or {})[0]
        w, h = page.get("width"), page.get("height")
        if page.get("duration"):
            rows.append({"document": d.title, "page": 1, "kind": "tag", "text": "The first seconds", "tags": "example | opening",
                         "start": 0, "end": min(5, page["duration"])})
        elif w and h:
            rows.append({"document": d.title, "page": 1, "kind": "comment", "text": "The middle of the picture", "tags": "example | middle",
                         "region": f"{w // 4},{h // 4},{w // 2},{h // 2}"})
    new = pd.DataFrame(rows, columns=COLUMNS[:-2]).fillna("")
display(new)
''')
nb.step("Check the rows", "Each row is read as an annotation: its document found, its page there, its region inside the page, its moment inside the duration. Rows that are wrong are listed, and left out.")
nb.code('''
ready = collections.defaultdict(list)   # (document id, page) -> annotations
for n, row in new.iterrows():
    doc, page, a = check(row.to_dict(), docs)
    if doc is None:
        print(f"⏭️ row {n + 1}: {a}")
    else:
        ready[(doc.id, page)].append(a)
print(f"👍 {sum(len(v) for v in ready.values())} annotations ready, on {len({d for d, _ in ready})} documents")
''')
nb.step("Add them in Arvest", """
By default each document is **copied**, with the new annotations, into your folder `RESULTS` ("… (annotated)"): yours stay as they were, and clean up removes the copies. With `IN_PLACE = True`, they go into the documents themselves, when Arvest keeps them (uploaded or made in Arvest; a linked manifest belongs to its library, so it is copied anyway). Open a document in Arvest: its annotations are listed beside it.
""")
nb.code('''
IN_PLACE = False
by_id = {d.id: d for d in docs}
made = []
for doc_id in tqdm(list(dict.fromkeys(d for d, _ in ready)), desc="Adding"):
    doc = by_id[doc_id]
    content = copy.deepcopy(doc.get_content(refresh=True))
    try:
        for (d, page), anns in ready.items():
            if d == doc_id:
                iiif.add_annotations(content, anns, page)
    except ValueError as e:   # an older (IIIF 2) manifest
        print("⏭️", doc.title, ":", e)
        continue
    if IN_PLACE and doc.editable:
        doc.update_content(content)
        made.append(doc)
    else:
        copy_of = doc.copy(title=f"{doc.title} (annotated)", content=content, folder=RESULTS, mark=MARK)
        if copy_of:
            made.append(copy_of)
print(f"👏 {len(made)} documents with their new annotations")
show(made)
print(f"Read back: {len(table_of(made))} annotations")
''')
cleanup_step(nb)
next_md(nb, [("Edit titles, descriptions and data in a table", site_nb("edit-descriptions")), ("Video shot decomposition", site_nb("video-shot-decomposition"))])

# ------------------------------------------------------------------
# A list of records (CSV) -> documents of Arvest Learn's collections, with Data. The same reading as
# the site's list page (js/lists.js): change both.
LIST_CODE = '''
import csv, io
from IPython.display import display
import pandas as pd
LISTS = os.environ.get("ARVEST_LEARN_LISTS") or "@RAW@/data/lists/"
COLLECTIONS = ["fsa", "avignon", "pictoria"]   # looked in in this order; PictorIA (large) only for lines not found before
LIST_SEP = "|"   # a list of values in one cell: "Paris | Lyon"
ID_NAMES = {"id", "identifier", "identifiant", "record", "notice", "file", "filename", "file name", "fichier", "nom du fichier", "image", "ark"}

def read_list(source):
    \"\"\"A CSV table (commas, semicolons or tabs): "example:<name>" (Arvest Learn's examples), a file's path, or None (Colab's file picker).\"\"\"
    if source is None:
        from google.colab import files
        name, data = next(iter(files.upload().items()))
        text = data.decode("utf-8-sig")
    elif source.startswith("example:"):
        name = source.split(":", 1)[1].strip()
        url = LISTS + name + ("" if name.endswith(".csv") else ".csv")
        text = requests.get(url, timeout=60).text if url.startswith("http") else open(url, encoding="utf-8-sig").read()
    else:
        text = open(source, encoding="utf-8-sig").read()
    first = text.split("\\n", 1)[0]
    sep = max([",", ";", "\\t"], key=lambda c: re.sub(r'"[^"]*"', "", first).count(c))
    rows = [[c.strip() for c in r] for r in csv.reader(io.StringIO(text), delimiter=sep) if any(c.strip() for c in r)]
    header = [h or f"column {n + 1}" for n, h in enumerate(rows[0])] if rows else []
    return header, [(r + [""] * len(header))[:len(header)] for r in rows[1:]]

def column_roles(header):
    \"\"\"Which column is the identifier (named so, else the first), the collection, the corpus; the others are Data.\"\"\"
    names = [fold(h) for h in header]
    find = lambda wanted: next((n for n, x in enumerate(names) if x in wanted), None)
    roles = {"id": find(ID_NAMES), "collection": find({"collection"}), "corpus": find({"corpus"})}
    if roles["id"] is None and header:
        roles["id"] = 0
    roles["data"] = [(n, h.strip()) for n, h in enumerate(header) if n not in roles.values()]
    return roles

def column_kinds(rows, data):
    \"\"\"Each Data column's kind: number, date (ISO), list (a cell holds LIST_SEP) or text.\"\"\"
    kinds = {}
    for n, name in data:
        cells = [r[n] for r in rows if r[n] != ""]
        kinds[name] = ("text" if not cells else "list" if any(LIST_SEP in c for c in cells)
                       else "number" if all(re.fullmatch(r"-?\\d+(\\.\\d+)?", c) for c in cells)
                       else "date" if all(re.fullmatch(r"\\d{4}-\\d{2}(-\\d{2})?", c) for c in cells) else "text")
    return kinds

def cell_value(cell, kind):
    c = (cell or "").strip()
    if c == "":
        return None   # an empty cell leaves the value as it is
    if kind == "number":
        return float(c) if "." in c else int(c)
    if kind == "list":
        return [x.strip() for x in c.split(LIST_SEP) if x.strip()]
    return c

def norm_key(s):
    from urllib.parse import unquote
    k = unquote(str(s or "").strip()).lower()
    k = re.sub(r"^https?://(www\\.)?", "", k)
    return re.sub(r"[?#].*$", "", k).rstrip("/")

def file_key(s):
    \"\"\"A file's name without folder, extension or "-medium": FRAN_0198_0002_L-medium.jpg -> fran_0198_0002_l.\"\"\"
    base = norm_key(s).split("/")[-1]
    return re.sub(r"-(medium|small|large|thumb)$", "", re.sub(r"\\.(jpe?g|png|webp|tiff?|gif)$", "", base))

class Finder:
    \"\"\"The records of the collections read so far, by any of their identifiers; then call number; then title.\"\"\"
    def __init__(self):
        self.strong, self.calls, self.titles, self.loaded = {}, {}, {}, set()
        self.configs = {}

    def add(self, collection, corpus_id, records):
        config = self.configs[collection]
        c = next(x for x in config["corpora"] if x["id"] == corpus_id)
        for r in records:
            e = (collection, corpus_id, r)
            keys = {norm_key(r["i"]), norm_key(learn_page(config, c, r)) if (r.get("m") or r.get("u") or r.get("a")) else ""}
            if r.get("a"):
                keys |= {norm_key(f"{r['a']}/{r['i']}"), norm_key(f"{r['a']}:{r['i']}")}
            keys |= {file_key(m) for m in r.get("m") or []}
            if r.get("v"):
                keys.add(norm_key(r["v"]))
                y = re.search(r"(?:v=|youtu\\.be/|embed/)([\\w-]{11})", r["v"])
                if y:
                    keys.add(y.group(1).lower())
            if r.get("u"):
                keys.add(norm_key(r["u"]))
            for k in keys - {""}:
                self.strong.setdefault(k, []).append(e)
            if r.get("c"):
                self.calls.setdefault(norm_key(r["c"]), []).append(e)
            self.titles.setdefault(fold(r["t"]), []).append(e)

    def load(self, collection, corpora=None, enough=lambda: False):
        \"\"\"Reads a collection's corpora (those named, else all), once each, smallest first, until `enough()`.\"\"\"
        if collection not in self.configs:
            self.configs[collection] = learn_json(f"{collection}/corpora.json")
        built = learn_json(f"{collection}/corpus/index.json")
        for cid in sorted(built, key=lambda c: built[c].get("kb", 0)):
            if (corpora and cid not in corpora) or (collection, cid) in self.loaded:
                continue
            print(f"  reading {collection}/{cid} ({built[cid].get('records', '?')} records)")
            self.add(collection, cid, learn_json(f"{collection}/corpus/{cid}.json")["records"])
            self.loaded.add((collection, cid))
            if enough():
                return

    def find(self, identifier, collection=None, corpus=None):
        ok = lambda e: (not collection or e[0] == collection) and (not corpus or e[1] == corpus)
        for by, table, key in [("identifier", self.strong, norm_key(identifier)), ("identifier", self.strong, file_key(identifier)),
                               ("call number", self.calls, norm_key(identifier)), ("title", self.titles, fold(identifier))]:
            hits = [e for e in table.get(key, []) if ok(e)] if key else []
            if hits:
                return hits, by
        return [], None

def which(name, options):
    \"\"\"A collection or corpus named in the list (its id, title or name), as an id.\"\"\"
    if not name:
        return None
    f = fold(name)
    for oid, labels in options.items():
        if f in {fold(x) for x in labels if x}:
            return oid
    return "?" + name

def find_records(header, rows, finder=None):
    \"\"\"Each line of the list with its record: a table (pandas) of lines, what was found, and their Data.\"\"\"
    roles = column_roles(header)
    kinds = column_kinds(rows, roles["data"])
    finder = finder or Finder()
    for coll in COLLECTIONS:
        finder.configs.setdefault(coll, learn_json(f"{coll}/corpora.json"))
    coll_names = {k: [k, v.get("name"), v.get("folder")] for k, v in finder.configs.items()}
    corpus_names = {(k, c["id"]): [c["id"], c["title"], (c.get("fr") or {}).get("title")] for k, v in finder.configs.items() for c in v["corpora"]}
    lines = []
    for n, row in enumerate(rows, 2):
        coll = which(row[roles["collection"]], coll_names) if roles["collection"] is not None else None
        corpus = None
        if roles["corpus"] is not None and row[roles["corpus"]]:
            hit = which(row[roles["corpus"]], {k: v for k, v in corpus_names.items() if not coll or k[0] == coll})
            corpus, coll = (hit[1], hit[0]) if isinstance(hit, tuple) else (hit, coll)
        lines.append({"line": n, "identifier": row[roles["id"]], "collection": coll, "corpus": corpus,
                      "data": {name: v for i, name in roles["data"] if (v := cell_value(row[i], kinds[name])) is not None}})
    for coll in COLLECTIONS:   # read only what the lines still need
        todo = lambda: [l for l in lines if l["identifier"] and l["collection"] in (None, coll) and not str(l["corpus"] or "").startswith("?")
                        and not finder.find(l["identifier"], l["collection"], l["corpus"])[0]]
        if todo():
            named = {l["corpus"] for l in todo() if l["corpus"]}
            finder.load(coll, None if any(not l["corpus"] for l in todo()) else named, enough=lambda: not todo())
    for l in lines:
        if not l["identifier"]:
            l.update(status="no identifier", record=None)
            continue
        if str(l["collection"] or "").startswith("?") or str(l["corpus"] or "").startswith("?"):
            l.update(status=f"unknown collection or corpus: {str(l['corpus'] or l['collection'])[1:]}", record=None)
            continue
        hits, by = finder.find(l["identifier"], l["collection"], l["corpus"])
        if len(hits) == 1:
            coll, cid, r = hits[0]
            config = finder.configs[coll]
            c = next(x for x in config["corpora"] if x["id"] == cid)
            l.update(status="found" + ("" if by == "identifier" else f" (by its {by})"), collection=coll, corpus=cid, record=r,
                     config=config, c=c, page=learn_page(config, c, r) if (r.get("m") or r.get("u")) else None)
        else:
            l.update(status=f"{len(hits)} records have this {by}: add a corpus column, or use the identifier its card shows" if hits else "not found",
                     record=None)
    return lines, kinds

def staging(lines, kinds, ar=None, mine=None):
    \"\"\"What each line will do in your Arvest, before anything is sent: add, update its Data, nothing; or why not.\"\"\"
    out = []
    for l in lines:
        r, doc = l.get("record"), (mine or {}).get(l.get("page"))
        if r is None:
            action = "—"
        elif doc is not None:
            changed = {k: v for k, v in l["data"].items() if doc.data.get(k) != v}
            action = "update Data: " + ", ".join(f"{k} {doc.data.get(k, '∅')!r} → {v!r}" for k, v in changed.items()) if changed else "nothing to change"
        elif not (r.get("m") or r.get("v")):
            action = "cannot be added: no image online"
        else:
            action = f"add, to {learn_folder(l['config'], l['c'])}" + (" (with your saved image)" if l.get("saved") else "")
            if l["collection"] == "pictoria" and not l.get("saved"):
                action = "add it from the list page (images of the Archives nationales are not fetched by programs), or save its image into SAVED"
        l["action"] = action
        out.append({"line": l["line"], "identifier": l["identifier"], "found": l["status"],
                    "record": (r or {}).get("t", "")[:70], "corpus": l.get("corpus") or "", "will": action,
                    **{k: (LIST_SEP.join(v) if isinstance(v, list) else v) for k, v in l["data"].items()}})
    return pd.DataFrame(out).set_index("line").fillna("")
'''

nb = notebook(id="add-a-list", section="arvest", title="Add a list of records to Arvest",
    lead="A CSV table, one record of Arvest Learn's collections per line (PictorIA, FSA / OWI, Café Müller) and your own values in the other columns: each record becomes a document of your Arvest in its corpus's folder, the values its Data; a record already there gets its Data updated.",
    schema="upload", task="Add content", media="Any · Metadata", level="Beginner", minutes=10,
    needs="An Arvest account; a CSV list of records (or Arvest Learn's examples)",
    steps=["Your list", "Find its records", "Connect to Arvest", "See what will happen", "Into your Arvest", "Back in Arvest"])
setup(nb, imports=LIST_CODE.replace("@RAW@", RAW))
nb.step("Your list", f"""
A CSV table (from a spreadsheet: *Save as CSV*; commas or semicolons), one record per line:

| column | what it holds |
|---|---|
| `id` (or the first column) | the record's **identifier**, as its card on Arvest Learn shows it (`FRAN_IR_058572/d_1`, `2017877351`, `TelAviv1981`), or the name of one of its images as you saved it (`FRAN_0198_0002_L-medium.jpg`, `8a19084v.jpg`), or its page at the source; its call number or title also work when no other record has the same |
| `collection`, `corpus` (optional) | where to look (`pictoria`, `fsa`, `avignon`; a corpus's id or title): needed only when an identifier is shared |
| any other column | a **Data** value of that name: a number, a date (`1936-11-02`), text, or a list (`Paris \\| Lyon`); an empty cell leaves the value as it is |

`LIST` names your file (in Colab, upload it first in the *Files* panel, or set `LIST = None` to choose it), or one of Arvest Learn's examples, whose values come from the records' own descriptions: `example:fsa-photographers`, `example:fsa-saved-images`, `example:pictoria-cadastre`, `example:pictoria-inventaires`, `example:pictoria-photos`, `example:cafe-muller`, `example:mixed`. The same lists work on the [list page]({SITE}/import.html), which shows what will happen before adding.
""")
nb.code('''
LIST = "example:fsa-photographers"   # or "my_list.csv", or None (Colab's file picker)
header, rows = read_list(LIST)
print(f"{len(rows)} lines; columns: {', '.join(header)}")
pd.DataFrame(rows, columns=header).head(10)
''')
nb.step("Find its records", "Each line's record, in Arvest Learn's collections (their descriptions are read from its site: the PictorIA ones, larger, only when a line is not found elsewhere). A line whose identifier is shared by several records, or found nowhere, is left out.")
nb.code('''
lines, kinds = find_records(header, rows)
print("Data columns:", ", ".join(f"{k} ({v})" for k, v in kinds.items()) or "none")
found = [l for l in lines if l["record"] is not None]
print(f"👍 {len(found)} of {len(lines)} lines found")
staging(lines, kinds)[["identifier", "found", "record", "corpus"]]
''')
connect_step(nb)
nb.step("See what will happen", """
Nothing is sent yet: the table says what each line will do. A record already in your Arvest (added from Arvest Learn, by a list or from its collection page) has its **Data** updated, old → new values shown; the others are **added**, each to its corpus's folder, with its description, as the collection pages add them.

The Archives nationales ask programs not to fetch their images: a PictorIA record not yet in your Arvest is added here only from an image you saved from Arvest Learn (put the files in `SAVED`, or upload them when the cell asks), else from the [list page]({SITE}/import.html) in your browser. Records without an image online (films, some dossiers) cannot be added.
""".replace("{SITE}", SITE))
nb.code('''
SAVED = "my_images"   # images you saved from Arvest Learn (PictorIA): FRAN_0198_0002_L-medium.jpg…
if any(l["collection"] == "pictoria" for l in found):
    os.makedirs(SAVED, exist_ok=True)
    try:
        from google.colab import files
        print(f"Your saved PictorIA images, if any (Cancel if none):")
        for name, data in files.upload().items():
            open(os.path.join(SAVED, name), "wb").write(data)
    except ImportError:
        pass
saved = {file_key(f): os.path.join(SAVED, f) for f in (os.listdir(SAVED) if os.path.isdir(SAVED) else [])}
for l in found:
    l["saved"] = next((saved[file_key(m)] for m in l["record"].get("m") or [] if file_key(m) in saved), None)

mine = learn_documents(ar, wanted={l["page"]: l["record"]["t"] for l in found if l["page"]})
plan = staging(lines, kinds, ar, mine)
print(plan["will"].str.split(":").str[0].str.split(",").str[0].value_counts().to_string())
plan
''')
nb.step("Into your Arvest", "Now the lines are sent, one at a time: Data written into the documents already there, the others added. Run it again after changing the list: the documents are found again, never added twice.")
nb.code('''
done = []
for l in tqdm([l for l in found if not l["action"].startswith(("cannot", "add it from", "nothing"))], desc="Your Arvest"):
    doc = mine.get(l["page"])
    if doc is not None:
        doc.set_data(l["data"], types={k: kinds[k] for k in l["data"] if kinds[k] != "text"})
        if not doc._meta.get(PAGE_KEY):
            doc.mark(PAGE_KEY, l["page"])   # found faster next time
    else:
        doc = add_record(ar, l["config"], l["c"], l["record"], data=l["data"], mark=MARK, path=l.get("saved"),
                         types={k: kinds[k] for k in l["data"] if kinds[k] != "text"})
        if doc is None:
            print(f"⏭️ line {l['line']}: Arvest did not take it")
            continue
        mine[l["page"]] = doc
    done.append(doc)
print(f"👏 {len(done)} documents in your Arvest, with their Data")
''')
nb.step("Back in Arvest", "Your documents, in their corpora's folders: open one, its **Data** tab holds the list's values; on the Documents page, the values are columns and filters, and the graph view plots them.")
nb.code('''
show(done)
for folder in sorted({d.folder for d in done}):
    print("📁", folder)
print("Your documents:", ar._servers["viewer"] + "/documents")
''')
cleanup_step(nb)
next_md(nb, [("Edit titles, descriptions and data in a table", site_nb("edit-descriptions")), ("Build a project from your documents", site_nb("build-project"))])

# ================================================================== workflows

PIP_DVT = 'need(("dvt", "dvt==1.1.0"), ("cv2", "opencv-python"), ("sklearn", "scikit-learn"), ("matplotlib", "matplotlib"))'

PROJECTION = '''
from PIL import Image

def projection_image(points, thumbs, width=5000, height=5000, padding=120, size=160):
    """Places each thumbnail at its point (0-1, 0-1); returns the image and each one's box."""
    canvas = Image.new("RGB", (width, height), (251, 250, 247))
    boxes = []
    for (x, y), path in zip(points, thumbs):
        with Image.open(path) as im:
            im = im.convert("RGB")
            im.thumbnail((size, size))
            px = int(padding + x * (width - 2 * padding - im.width))
            py = int(padding + y * (height - 2 * padding - im.height))
            canvas.paste(im, (px, py))
            boxes.append({"x": px, "y": py, "w": im.width, "h": im.height})
    return canvas, boxes
'''

LIKENESS = r'''
import torch

def embed(embedder, path, size=384):
    """A vector for an image, from a copy at most `size` pixels on its longer side: the model needs
    no more, and a full-size frame (HD video) would take gigabytes of memory."""
    img = cv2.cvtColor(cv2.imread(path), cv2.COLOR_BGR2RGB)
    h, w = img.shape[:2]
    if max(h, w) > size:
        s = size / max(h, w)
        img = cv2.resize(img, (max(1, round(w * s)), max(1, round(h * s))), interpolation=cv2.INTER_AREA)
    with torch.no_grad():   # no training here: nothing to keep for it
        return embedder.run(img)["embedding"]

def all_alike(vectors):
    """True when there is nothing to lay out: fewer than 3 images, or all the same (t-SNE would crash)."""
    return len(vectors) < 3 or float(np.ptp(vectors, axis=0).max()) < 1e-6

def side_by_side(n):
    """Points on a grid (0-1), for images that are all alike."""
    side = max(1, int(np.ceil(n ** 0.5)))
    return np.array([[(i % side) / max(1, side - 1), (i // side) / max(1, side - 1)] for i in range(n)])

def likeness_values(x, y, g):
    """A point and its group as Data values: Arvest's graph view plots them (likeness x and y as its axes)."""
    return {"likeness x": round(float(x), 4), "likeness y": round(float(y), 4), "likeness group": f"group {int(g) + 1}"}

def likeness_project(ar, title, docs, points, groups, note="", spread=7000, size=360):
    """A project where each document sits at its point (0-1, as on the map), each group ringed in its colour."""
    ws = new_workspace("By likeness")
    items = [document_item(x * spread, y * spread, size, size, d.get_full_url()) for d, (x, y) in zip(docs, points)]
    ws["items"] = items + [note_item(0, -560, f"<h1>{title}</h1><p>{note}</p>", width=1400)]
    members = collections.defaultdict(list)
    for item, g in zip(items, groups):
        members[int(g)].append(item)
    ws["groups"] = [group(f"group {g + 1}", ms, g) for g, ms in sorted(members.items())]
    content = {"name": title, "description": note, "authors": [], "thumbnail_url": None,
               "workspaces": [ws], "current_workspace": 0, "documents": None}
    project = ar.create_project(title=title, description=note, user_workspace=content, metadata=MARK)
    print("👍 The project:", project.view_url())
    return project
'''

MAKE_TEXT = """
What to make in Arvest, any of the three (`MAKE`):

- `"data"`: each document gets its point and group as **Data** values (`likeness x`, `likeness y`, `likeness group`): on Arvest's Documents page, the **graph view** with `likeness x` and `likeness y` as its axes shows the map, with the documents themselves;
- `"project"`: a **project** where each document sits at its point, each group ringed in its colour, to move, annotate and compare them;
- `"map"`: one large **image** of the map, a document whose annotations open each image's own.
"""

nb = notebook(id="image-embeddings-projection", section="workflows", title="Lay out a collection of images by likeness",
    lead="Turn each image into a vector with a vision model (embeddings) and project them on a plane where similar images sit together; then, in Arvest, give each document its place as Data values (for the graph view), lay them out in a project, and/or draw the map as an image.",
    schema="embeddings", task="Compare & group", media="Images", level="Intermediate", minutes=25,
    needs="An Arvest account; images in your Arvest documents, or the example (FSA colour photographs)",
    steps=["Choose the images", "Compute their embeddings", "Project them in 2D, and group them", "Back in Arvest: Data values and a project", "The map as an image"],
    credits=["dvt", "efficientnet"])
setup(nb, pips=[PIP_DVT], imports=MANIFESTS + PROJECT + '''
import numpy as np, matplotlib.pyplot as plt, cv2
import dvt
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.manifold import TSNE
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
''' + LIKENESS + PROJECTION)
connect_step(nb)
nb.step("Choose the images", f"""
**Either** your image documents (for instance a folder you filled from Arvest Learn: their first image is used), **or** the example: 60 FSA colour photographs of the Library of Congress, free to use (for Data values and a project, they are added to your documents, as Arvest Learn's collection page adds them). Set `USE_EXAMPLE`, run the cell, and (for your own) choose them in the list.

Images from the Archives nationales cannot be downloaded by a program (their site asks so): for those, see the PictorIA notebooks.
""")
nb.code('''
USE_EXAMPLE = True

if not USE_EXAMPLE:
    examples(ar, "image")   # only if you have no image documents yet
picker = None if USE_EXAMPLE else pick_documents(ar, kind="image")
picker
''')
nb.code('''
if USE_EXAMPLE:
    records = learn_json("fsa/corpus/fsa-color.json")["records"][:60]
    corpus = [{"title": r["t"], "image": r["tn"], "record": r, "doc": None} for r in records]
else:
    corpus = [{"title": d.title, "doc": d} for d in picker.documents]

paths, kept = [], []
for c in tqdm(corpus, desc="Downloading"):
    try:
        paths.append(c["doc"].download_media() if c["doc"] else download(c["image"]))
        kept.append(c)
    except arvestapi.NotDownloadable as e:   # e.g. a library that asks programs not to download
        print("⏭️", c["title"], "·", e)
    time.sleep(0.4)   # gently: one image at a time
corpus = kept
print(f"🖼️ {len(paths)} images")
''')
nb.step("Compute their embeddings", "The Distant Viewing Toolkit's `AnnoEmbed` (Arnold & Tilton) gives each image a vector, with an EfficientNet model trained on ImageNet (downloaded the first time). Each image is read at most 384 pixels wide: the model needs no more, and memory stays low. The vectors are saved in `embeddings.npy`.")
nb.code('''
embedder = dvt.AnnoEmbed()
vectors = np.vstack([embed(embedder, path) for path in tqdm(paths, desc="Embedding")])
np.save("embeddings.npy", vectors)
vectors.shape
''')
nb.step("Project them, and group them", """
Hundreds of dimensions become two: standardise, reduce (`tsne` keeps neighbours together, `pca` keeps the broad directions), then scale to 0-1. K-means then makes `GROUPS` groups.
""")
nb.code('''
METHOD = "tsne"   # or "pca"
GROUPS = 4

if all_alike(vectors):
    print("These images are all alike (or fewer than 3): they are set side by side, in one group.")
    points, groups = side_by_side(len(vectors)), np.zeros(len(vectors), int)
else:
    standardized = StandardScaler().fit_transform(vectors)
    if METHOD == "tsne":
        reduced = TSNE(n_components=2, perplexity=min(30, len(vectors) - 1), learning_rate=200, max_iter=3000, random_state=0).fit_transform(standardized)
    else:
        reduced = PCA(n_components=2).fit_transform(standardized)
    points = MinMaxScaler((0, 1)).fit_transform(reduced)
    groups = KMeans(n_clusters=min(GROUPS, len(points)), random_state=0, n_init="auto").fit_predict(points)

plt.figure(figsize=(6, 6))
plt.scatter(points[:, 0], points[:, 1], c=groups, cmap="tab10")
plt.gca().invert_yaxis(); plt.axis("off"); plt.show()
''')
nb.step("Back in Arvest: Data values and a project", MAKE_TEXT)
nb.code('''
MAKE = ["data", "project", "map"]

if {"data", "project"} & set(MAKE):
    if USE_EXAMPLE:   # the photographs become documents of yours, as Arvest Learn's collection page adds them
        added = add_from_learn(ar, "fsa", "fsa-color", records=[c["record"] for c in corpus], mark=MARK)
        for c in corpus:
            c["doc"] = added.get(c["record"]["u"])
    placed = [(c["doc"], p, g) for c, p, g in zip(corpus, points, groups) if c["doc"]]
    if "data" in MAKE:
        for d, (x, y), g in tqdm(placed, desc="Data"):
            d.set_data(likeness_values(x, y, g), types={"likeness x": "number", "likeness y": "number"})
        print("👍 Data values: on Arvest's Documents page, open the graph view and choose likeness x and likeness y as its axes")
    if "project" in MAKE:
        likeness_project(ar, "Images by likeness", [d for d, _, _ in placed], [p for _, p, _ in placed], [g for _, _, g in placed],
                         note=f"{len(placed)} images laid out by their embeddings ({METHOD}), in {GROUPS} groups. Made with Distant Viewing Toolkit (Arnold & Tilton), EfficientNet (Tan & Le).")
''')
nb.step("The map as an image", """
With `"map"` in `MAKE`: each image is placed at its point on a large image (5000 × 5000), which becomes a document of your Arvest with an annotation on each image (its title and group, as tags). When an image is one of your documents, its annotation links to it: in Arvest, a click opens it.
""")
nb.code('''
if "map" in MAKE:
    picture, boxes = projection_image(points, paths)
    picture.save("projection.jpg", quality=88)
    display(picture.resize((800, 800)))
    notes = [annotation(f"<p><strong>{c['title']}</strong></p>", canvas=0, xywh=box, tags=[f"group {g + 1}"],
                        kind="link" if c["doc"] else "comment", link=c["doc"].get_full_url() if c["doc"] else None)
             for c, box, g in zip(corpus, boxes, groups)]
    document = save_result(ar, "projection.jpg", "Projection by likeness", notes,
                           description=f"{len(corpus)} images laid out by their embeddings ({METHOD}), {GROUPS} groups. Made with Distant Viewing Toolkit (Arnold & Tilton), EfficientNet (Tan & Le).")
''')
cleanup_step(nb)
next_md(nb, [("Group a video's frames", site_nb("video-frames-clustering")), ("PictorIA: group émigrés' documents that look alike", site_nb("pictoria-emigres-similar"))])

# ------------------------------------------------------------------
VIDEO_CHOICE = '''
video = picker.document
video_path = video.download_media()   # a video uploaded to Arvest is on PeerTube: this gets its file
print("🎞️", video.title, "→", video_path)
'''

nb = notebook(id="video-shot-decomposition", section="workflows", title="Cut a video into shots",
    lead="Find where the shots of a video change with a model, then make them timed annotations on the video in Arvest: a table of contents to jump from shot to shot.",
    schema="shots", task="Segment", media="Video", level="Intermediate", minutes=15,
    needs="An Arvest account (your video documents, uploaded to Arvest or linked from PeerTube, not YouTube; or Arvest Learn's examples)",
    steps=["Choose a video", "Detect its shots", "Annotate a copy of it with them", "Open it in Arvest"],
    credits=["dvt", "transnet"])
setup(nb, pips=[PIP_DVT], imports=MANIFESTS + "import dvt")
connect_step(nb)
pick_step(nb, "Choose a video", "One of your video documents. It is downloaded into this session to be analysed.", kind="video", multiple=False, what="video")
nb.code(VIDEO_CHOICE)
nb.step("Detect its shots", "The Distant Viewing Toolkit's `AnnoShotBreaks` (Arnold & Tilton) finds the cuts with the TransNet V2 model (Souček & Lokoč); frames become seconds with the video's frame rate.")
nb.code('''
breaks = dvt.AnnoShotBreaks().run(video_path)
fps = dvt.video_info(video_path)["fps"]
shots = [(start / fps, end / fps) for start, end in zip(breaks["scenes"]["start"], breaks["scenes"]["end"])]
print(f"👍 {len(shots)} shots")
for n, (a, b) in enumerate(shots[:10], 1):
    print(f"  shot {n}: {a:7.2f} – {b:7.2f} s")
''')
nb.step("Annotate a copy of the video", "Your document stays as it is: a copy gets one timed annotation per shot, marked as a program's results (Arvest shows them as proposals to check, keep or delete).")
nb.code('''
notes = [annotation(f"<p><strong>Shot {n}</strong></p>", canvas=0, t=(round(a, 3), round(b, 3)), kind="machine",
                    machine="Distant Viewing Toolkit (Arnold & Tilton), TransNet V2 (Souček & Lokoč)", tags=["shot"])
         for n, (a, b) in enumerate(shots, 1)]
document = video.copy(title=f"{video.title} (shots)", folder=RESULTS, data={"shots": len(shots)}, mark=MARK)
document.add_annotations(notes)
document.update_description(f"{len(shots)} shots found by an Arvest Learn notebook. Made with Distant Viewing Toolkit (Arnold & Tilton), TransNet V2 (Souček & Lokoč).")
''')
nb.step("Open it in Arvest", "Its annotations make a table of contents: a click on a shot jumps to it.")
nb.code('''
show(document)
''')
cleanup_step(nb)
next_md(nb, [("Transcribe its speech", site_nb("speech-recognition")), ("Group its frames", site_nb("video-frames-clustering"))])

# ------------------------------------------------------------------
nb = notebook(id="video-frames-clustering", section="workflows", title="Group the frames of videos",
    lead="Take a frame every few seconds from one or more videos, lay them out by likeness and group them: recurring settings, gestures and framings appear across recordings. In Arvest, the frames become documents with their place as Data values (for the graph view), laid out in a project, and/or drawn as one map.",
    schema="frames", task="Compare & group", media="Video", level="Advanced", minutes=30,
    needs="An Arvest account (your video documents, or Arvest Learn's examples)",
    steps=["Choose videos", "Take their frames", "Compute embeddings, project, group", "Back in Arvest: the frames as documents, and a project", "The map as an image"],
    credits=["dvt", "efficientnet"])
setup(nb, pips=[PIP_DVT], imports=MANIFESTS + PROJECT + '''
import numpy as np, matplotlib.pyplot as plt, cv2
import dvt
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.manifold import TSNE
from sklearn.cluster import KMeans
''' + LIKENESS + PROJECTION)
connect_step(nb)
pick_step(nb, "Choose videos", "Your video documents (several recordings of a same work make a good comparison).", kind="video", what="videos")
nb.code('''
videos = {}
for d in tqdm(picker.documents, desc="Downloading"):
    try:
        videos[d.title] = {"path": d.download_media(), "doc": d}
    except arvestapi.NotDownloadable as e:
        print("⏭️", d.title, "·", e)
print(f"🎞️ {len(videos)} videos")
''')
nb.step("Take their frames", "One frame every `EVERY` seconds, saved (at most 640 pixels wide) in `_frames/`.")
nb.code('''
EVERY = 2
os.makedirs("_frames", exist_ok=True)
frames = []
for title, v in videos.items():
    cap = cv2.VideoCapture(v["path"])
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    for f in range(0, total, max(1, int(fps * EVERY))):
        cap.set(cv2.CAP_PROP_POS_FRAMES, f)
        ok, frame = cap.read()
        if not ok:
            break
        h, w = frame.shape[:2]
        if w > 640:
            frame = cv2.resize(frame, (640, round(h * 640 / w)), interpolation=cv2.INTER_AREA)
        path = f"_frames/{slugify(title)}-{f:06d}.jpg"
        cv2.imwrite(path, frame)
        frames.append({"path": path, "video": title, "time": f / fps, "doc": v["doc"]})
    cap.release()
print(f"🏞️ {len(frames)} frames")
''')
nb.step("Embeddings, projection, groups", "Each frame becomes a vector (the Distant Viewing Toolkit's `AnnoEmbed`, from a copy at most 384 pixels wide: the memory stays low), then a point on a plane, then one of `GROUPS` groups.")
nb.code('''
GROUPS = 6
embedder = dvt.AnnoEmbed()
vectors = np.vstack([embed(embedder, fr["path"]) for fr in tqdm(frames, desc="Embedding")])
if all_alike(vectors):
    print("These frames are all alike (or fewer than 3): they are set side by side, in one group.")
    points, groups = side_by_side(len(vectors)), np.zeros(len(vectors), int)
else:
    reduced = TSNE(n_components=2, perplexity=min(30, len(vectors) - 1), learning_rate=200, max_iter=3000, random_state=0).fit_transform(StandardScaler().fit_transform(vectors))
    points = MinMaxScaler((0, 1)).fit_transform(reduced)
    groups = KMeans(n_clusters=min(GROUPS, len(points)), random_state=0, n_init="auto").fit_predict(points)
plt.figure(figsize=(6, 6)); plt.scatter(points[:, 0], points[:, 1], c=groups, cmap="tab10", s=8)
plt.gca().invert_yaxis(); plt.axis("off"); plt.show()
''')
nb.step("Back in Arvest: the frames as documents, and a project", MAKE_TEXT + """
For Data values and a project, each frame becomes a document of yours, in the folder `RESULTS/Frames`, with its video and time as Data values too.
""")
nb.code('''
MAKE = ["data", "project", "map"]

if {"data", "project"} & set(MAKE):
    FRAMES_FOLDER = RESULTS + "/Frames"
    frame_docs = []
    for fr, (x, y), g in tqdm(list(zip(frames, points, groups)), desc="Frames to Arvest"):
        values = {"video": fr["video"], "time": round(fr["time"], 1), **(likeness_values(x, y, g) if "data" in MAKE else {})}
        doc = ar.add_document(fr["path"], title=f"{fr['video']} · {fr['time']:.1f} s", folder=FRAMES_FOLDER, data=values, mark=MARK,
                              description=f"A frame of {fr['video']} at {fr['time']:.1f} s ({fr['doc'].get_full_url()}).")
        frame_docs.append(doc)
    print(f"👍 {sum(1 for d in frame_docs if d)} frames in your documents, folder {FRAMES_FOLDER}" +
          (": open the graph view with likeness x and likeness y as its axes" if "data" in MAKE else ""))
    if "project" in MAKE:
        kept = [(d, p, g) for d, p, g in zip(frame_docs, points, groups) if d]
        likeness_project(ar, "Frames by likeness", [d for d, _, _ in kept], [p for _, p, _ in kept], [g for _, _, g in kept], size=320,
                         note=f"{len(kept)} frames of {len(videos)} videos, one every {EVERY} s, in {GROUPS} groups. Made with Distant Viewing Toolkit (Arnold & Tilton), EfficientNet (Tan & Le).")
''')
nb.step("The map as an image", "With `\"map\"` in `MAKE`: one large image of all the frames at their points; each frame's annotation says its video and time, and links to the video's document.")
nb.code('''
if "map" in MAKE:
    picture, boxes = projection_image(points, [fr["path"] for fr in frames], width=6000, height=6000, size=200)
    picture.save("frames-projection.jpg", quality=88)
    display(picture.resize((800, 800)))
    notes = [annotation(f"<p><strong>{fr['video']}</strong><br>{fr['time']:.1f} s</p>", canvas=0, xywh=box, tags=[f"group {g + 1}"],
                        kind="link", link=fr["doc"].get_full_url())
             for fr, box, g in zip(frames, boxes, groups)]
    document = save_result(ar, "frames-projection.jpg", "Frames by likeness", notes,
                           description=f"{len(frames)} frames of {len(videos)} videos, one every {EVERY} s, in {GROUPS} groups. Made with Distant Viewing Toolkit (Arnold & Tilton), EfficientNet (Tan & Le).")
''')
cleanup_step(nb)
next_md(nb, [("Cut a video into shots", site_nb("video-shot-decomposition"))])

# ------------------------------------------------------------------
nb = notebook(id="speech-recognition", section="workflows", title="Transcribe what is said in a video",
    lead="Recognise the words spoken in a video or a sound with Vosk, a speech model that runs in the notebook, and put what is said, phrase by phrase, on the video's timeline in Arvest.",
    schema="speech", task="Transcribe", media="Video · Audio", level="Intermediate", minutes=20,
    needs="An Arvest account (your video or sound documents, or Arvest Learn's examples)",
    steps=["Choose the model of the language spoken", "Choose a video", "Prepare its sound", "Recognise the words", "Annotate a copy of the video with them"])
setup(nb, pips=['need(("vosk", "vosk"), ("librosa", "librosa"), ("scipy", "scipy"), ("cv2", "opencv-python"))',
                'import shutil\nif not shutil.which("ffmpeg"):   # Colab: install it; elsewhere: install ffmpeg yourself (macOS: brew install ffmpeg)\n    subprocess.run(["apt-get", "-qq", "install", "-y", "ffmpeg"], check=True)'],
      imports=MANIFESTS + '''
import zipfile, wave, numpy as np, librosa, vosk
from scipy.io import wavfile
from scipy.signal import wiener
''')
nb.step("Choose the model", "[Vosk's models](https://alphacephei.com/vosk/models), one per language: small ones are quick, large ones more accurate.")
nb.code('''
MODEL = "vosk-model-small-fr-0.22"   # English: "vosk-model-small-en-us-0.15"

if not os.path.isdir(f"models/{MODEL}"):
    zipfile.ZipFile(download(f"https://alphacephei.com/vosk/models/{MODEL}.zip", "models")).extractall("models")
model = vosk.Model(f"models/{MODEL}")
print("👍 Model ready")
''')
connect_step(nb)
pick_step(nb, "Choose a video", "One of your video or sound documents.", kind=["video", "audio"], multiple=False, what="video")
nb.code(VIDEO_CHOICE)
nb.step("Prepare its sound", "Vosk reads mono 16 kHz sound: ffmpeg extracts it, then a light noise reduction and a normalisation help it.")
nb.code('''
wav = os.path.splitext(video_path)[0] + ".wav"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", video_path, "-ar", "16000", "-ac", "1", wav], check=True)
audio, rate = librosa.load(wav, sr=16000)
audio = librosa.util.normalize(wiener(audio))
wavfile.write(wav, rate, np.int16(audio * 32767))
print(f"👍 {len(audio) / rate:.0f} s of sound")
''')
nb.step("Recognise the words", "The sound is read in chunks; each word comes with its start, end and confidence.")
nb.code('''
recognizer = vosk.KaldiRecognizer(model, 16000)
recognizer.SetWords(True)
words = []
with wave.open(wav, "rb") as wf:
    while True:
        data = wf.readframes(4000)
        if not data:
            break
        if recognizer.AcceptWaveform(data):
            words += json.loads(recognizer.Result()).get("result", [])
words += json.loads(recognizer.FinalResult()).get("result", [])
print(f"👍 {len(words)} words\\n")
print(" ".join(w["word"] for w in words)[:1500])
''')
nb.step("Group the words into phrases", "A word alone is too short to read on a timeline: words follow one another into a phrase until a silence longer than `PAUSE` seconds, or `LONGEST` seconds.")
nb.code('''
PAUSE, LONGEST = 0.6, 8
phrases = []
for w in words:
    last = phrases[-1] if phrases else None
    if last and w["start"] - last["end"] < PAUSE and w["end"] - last["start"] < LONGEST:
        last["words"].append(w); last["end"] = w["end"]
    else:
        phrases.append({"start": w["start"], "end": w["end"], "words": [w]})
for p in phrases:
    p["text"] = " ".join(w["word"] for w in p["words"])
    p["conf"] = sum(w["conf"] for w in p["words"]) / len(p["words"])
print(f"👍 {len(phrases)} phrases\\n")
for p in phrases[:8]:
    print(f"{p['start']:7.1f} s  {p['text']}")
''')
nb.step("Annotate a copy of the video", "One transcription per phrase, on a copy of your document, marked as a program's results with their confidence: in Arvest they scroll with the video, to check and correct.")
nb.code('''
notes = [annotation(p["text"], canvas=0, t=(round(p["start"], 2), round(p["end"], 2)), kind="machine", machine=f"Vosk ({MODEL})",
                    confidence=round(p["conf"], 2), language=MODEL.split("-")[3] if MODEL.count("-") >= 3 else None)
         for p in phrases]
document = video.copy(title=f"{video.title} (speech)", folder=RESULTS, data={"phrases": len(phrases)}, mark=MARK)
document.add_annotations(notes)
show(document)
''')
cleanup_step(nb)
next_md(nb, [("Cut a video into shots", site_nb("video-shot-decomposition"))])

# ------------------------------------------------------------------
nb = notebook(id="network-from-metadata", section="workflows", title="Draw a network from your documents",
    lead="Link your documents to their folders and to the people, places or subjects in their metadata, draw the network, and make it a project in Arvest: the documents themselves, placed by the network's layout, joined by links to notes for their folders and values.",
    schema="network", task="Network", media="Metadata", level="Intermediate", minutes=20,
    needs="An Arvest account (your documents, for instance a corpus added from Arvest Learn; or its examples)",
    steps=["Choose documents", "Build the network: documents, folders, metadata values", "Look at it", "Make it a project in Arvest"])
setup(nb, imports=MANIFESTS + PROJECT + '''
import networkx as nx, matplotlib.pyplot as plt
''')
connect_step(nb)
pick_step(nb, "Choose documents", "A folder is a good start (its documents share a corpus): choose it in the menu, then *Choose all shown*.")
nb.code('''
docs = picker.documents
contents = {d.id: d.get_content() for d in tqdm(docs, desc="Reading")}
''')
nb.step("Build the network", """
Nodes: the documents, their folders, and the values of one field (`FIELD`): one of their manifests' metadata (*Lieux*, *Personnes*, *Sujets* for Arvest Learn's corpora) or of their Arvest data. Edges: a document to its folder and to its values; a folder to the folder it is in.
""")
nb.code('''
FIELD = "Lieux"   # or Personnes, Sujets (Arvest Learn's corpora), places, people, subjects, year (Data)…

def field(doc, content, label):
    """The values of a field: the document's data in Arvest, else its manifest's metadata (values split on ;)."""
    value = doc.data.get(label)
    if value is None:
        for e in content.get("metadata", []):
            if iiif.label_of(e.get("label")) == label:
                value = iiif.label_of(e.get("value"))
                break
    if value is None:
        return []
    values = value if isinstance(value, list) else str(value).split(";")
    return [str(v).strip() for v in values if str(v).strip()]

if not any(field(d, contents[d.id], FIELD) for d in docs):   # none of them has it: the first field they share
    for other in ("Lieux", "places", "Personnes", "people", "Sujets", "subjects", "year"):
        if any(field(d, contents[d.id], other) for d in docs):
            print(f"No {FIELD} in these documents: using {other}")
            FIELD = other
            break

G = nx.Graph()
for d in docs:
    G.add_node(d.id, kind="document", label=d.title, manifest=d.get_full_url())
    folder = d.folder
    if folder:
        G.add_node(folder, kind="folder", label=folder.split("/")[-1])
        G.add_edge(d.id, folder)
        parent = folder.rsplit("/", 1)[0] if "/" in folder else None
        if parent:
            G.add_node(parent, kind="folder", label=parent.split("/")[-1])
            G.add_edge(folder, parent)
    for value in field(d, contents[d.id], FIELD):
        G.add_node(f"{FIELD}:{value}", kind="value", label=value)
        G.add_edge(d.id, f"{FIELD}:{value}")
print(G)
''')
nb.step("Look at it", "Try other layouts: `spring`, `kamada_kawai`, `circular`.")
nb.code('''
LAYOUT = "spring"
pos = {"spring": lambda g: nx.spring_layout(g, seed=1), "kamada_kawai": nx.kamada_kawai_layout, "circular": nx.circular_layout}[LAYOUT](G)
colours = {"document": "#add8e6", "folder": "#800080", "value": "#f2d8e8"}
plt.figure(figsize=(9, 9))
nx.draw(G, pos, node_color=[colours[G.nodes[n]["kind"]] for n in G], node_size=[180 if G.nodes[n]["kind"] != "document" else 60 for n in G],
        edge_color="#ccc", labels={n: G.nodes[n]["label"][:20] for n in G if G.nodes[n]["kind"] != "document"}, font_size=7)
plt.show()
''')
nb.step("Make it a project in Arvest", """
The network becomes a project: each document is placed where the layout put it, its folders and values are notes beside it (folders in purple, values in pink), and every edge is a link between them. In Arvest, move them, open the documents, follow the links; the groups (*Groups* tab) ring the folders and the values.
""")
nb.code('''
SPREAD = max(4000, int(700 * len(G) ** 0.5))   # the workspace's size: more room for larger networks
xs, ys = zip(*pos.values())
scale = lambda v, lo, hi: (v - lo) / ((hi - lo) or 1) * SPREAD
P = {n: (scale(pos[n][0], min(xs), max(xs)), scale(pos[n][1], min(ys), max(ys))) for n in G}

ws = new_workspace("Network")
items = {}
for n in G:
    x, y = P[n]
    kind, label = G.nodes[n]["kind"], G.nodes[n]["label"]
    if kind == "document":
        items[n] = document_item(x - 160, y - 160, 320, 320, G.nodes[n]["manifest"])
    else:
        items[n] = note_item(x - 130, y - 40, f"<h2>📁 {label}</h2>" if kind == "folder" else f"<p><strong>{label}</strong></p>",
                             width=260, font_size=24 if kind == "folder" else 18)
        items[n]["background_col"] = "rgb(230, 204, 230)" if kind == "folder" else "rgb(242, 216, 232)"
ws["items"] = list(items.values()) + [note_item(0, -600, f"<h1>Network of documents ({FIELD})</h1><p>{len(docs)} documents, their folders and their {FIELD}.</p>", width=1400)]
ws["edges"] = [link(items[a], items[b]) for a, b in G.edges]
folders = [items[n] for n in G if G.nodes[n]["kind"] == "folder"]
values = [items[n] for n in G if G.nodes[n]["kind"] == "value"]
ws["groups"] = [g for g in (group("Folders", folders, 0) if folders else None, group(FIELD, values, 6) if values else None) if g]

content = {"name": f"Network of documents ({FIELD})", "description": "", "authors": [], "thumbnail_url": None,
           "workspaces": [ws], "current_workspace": 0, "documents": None}
project = ar.create_project(title=f"Network of documents ({FIELD})", user_workspace=content, metadata=MARK,
                            description=f"{len(docs)} documents, their folders and their {FIELD}. Made by an Arvest Learn notebook.")
print(f"👍 {len(items)} objects, {len(ws['edges'])} links:", project.view_url())
''')
cleanup_step(nb)

# ================================================================== PictorIA

PICTORIA_DATA = f'''
import pandas as pd, unicodedata
pd.set_option("display.max_colwidth", 100)

# Arvest Learn's corpora (set LOCAL_DATA to a folder to work offline).
DATA = os.environ.get("LOCAL_DATA") or "{RAW}/data/collections/pictoria/"

def read_json(path):
    if DATA.startswith("http"):
        return requests.get(DATA + path, timeout=120).json()
    with open(os.path.join(DATA, path), encoding="utf-8") as f:
        return json.load(f)

def load(corpus_id):
    """A corpus as a table: one row per record, readable column names."""
    df = pd.DataFrame(read_json(f"corpus/{{corpus_id}}.json")["records"]).rename(columns={{
        "t": "title", "d": "date", "y": "years", "c": "cote", "p": "path", "n": "note", "g": "places",
        "h": "people", "s": "subjects", "m": "images", "a": "finding_aid", "i": "id"}})
    for col in ("title", "note", "cote", "date"):
        df[col] = df[col].fillna("") if col in df else ""
    for col in ("path", "images", "places", "people", "subjects"):
        df[col] = df[col].apply(lambda v: v if isinstance(v, list) else []) if col in df else [[] for _ in range(len(df))]
    for col in ("finding_aid", "id"):
        df[col] = df[col].fillna("").astype(str) if col in df else ""
    df["key"] = df["finding_aid"] + "/" + df["id"]   # a record's id is unique only within its finding aid
    return df

def fold(s):
    """Lower case, without accents: "Écurie" -> "ecurie"."""
    return "".join(ch for ch in unicodedata.normalize("NFD", str(s).lower()) if unicodedata.category(ch) != "Mn")
'''

PICTORIA_WRITE = '''
def record_id(content):
    """The Archives nationales record a document was made from, as "<finding aid>/<id>" (its homepage: …/UD/<aid>/<id>)."""
    for page in content.get("homepage", []):
        return "/".join(page.get("id", "").rstrip("/").split("/")[-2:])
    return None

def plain(values):
    """Data values as Arvest keeps them: numpy numbers become numbers, missing ones (NaN) are left out."""
    out = {}
    for k, v in values.items():
        v = v.item() if hasattr(v, "item") and not isinstance(v, (list, str)) else v
        if isinstance(v, float) and v != v:
            continue
        out[k] = int(v) if isinstance(v, float) and v.is_integer() and "année" in k.lower() else v
    return out

def image_names(content):
    """The file names (without -medium.jpg) of the images a document shows, page by page."""
    return [re.sub(r"-medium\\.jpg$", "", (b.get("id") or "").split("/")[-1]) for b in iiif.painted_all(content)]
'''

CHART = """
import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(9, 5.5))
{plot}
ax.set_title({title!r}); fig.tight_layout(); fig.savefig("result.png", dpi=150); plt.close(fig)
save_result(ar, "result.png", {title!r}, description={desc}, data={data})
"""


def chart(plot, title, desc, data):
    """A cell that draws a result as a chart and saves it as a document of the participant's Arvest."""
    return CHART.format(plot=plot.strip(), title=title, desc=desc, data=data)


UPLOAD_AN = '''
def my_images(folder):
    """The images you saved from Arvest Learn: a file picker in Colab, or a folder of them."""
    os.makedirs(folder, exist_ok=True)
    try:
        from google.colab import files
        for name, data in files.upload().items():
            open(os.path.join(folder, name), "wb").write(data)
    except ImportError:
        pass
    paths = sorted(os.path.join(folder, f) for f in os.listdir(folder) if f.lower().endswith((".jpg", ".jpeg", ".png")))
    print(f"🖼️ {len(paths)} images in {folder}/")
    return paths

def image_name(path):
    """FRAN_0528_0054_L-medium.jpg -> FRAN_0528_0054_L, as in the records' `images`."""
    return re.sub(r"-medium$", "", os.path.splitext(os.path.basename(path))[0])

def add_my_images(ar, paths, title_of, data_of):
    """The images you uploaded, as documents of your Arvest (in RESULTS) with what was found in their Data; again: their Data updated.
    Returns {path: document}."""
    have = {d.title: d for d in ar.get_documents(folder=RESULTS)}
    docs = {}
    for p in tqdm(paths, desc="Your Arvest"):
        title, data = title_of(p), plain(data_of(p))
        if title in have:
            have[title].set_data(data)
            docs[p] = have[title]
        else:
            d = ar.add_document(p, title=title, folder=RESULTS, data=data, mark=MARK, description="Uploaded from an Arvest Learn notebook.")
            if d:
                docs[p] = d
    if paths:
        print(f"👍 {len(docs)} of your images in your Arvest, folder {RESULTS}")
        show(list(docs.values()))
    return docs

def records_of(table):
    """{image name: row number} for a corpus table: which record each saved image belongs to."""
    return {name: i for i, names in table["images"].items() for name in names}
'''

AN_IMAGES_NOTE = """
**The images.** The Archives nationales' site asks programs not to download from it, so this notebook works on images **you** saved: on [Arvest Learn]({site}/collection.html?c=pictoria&corpus={corpus}), open a document, right-click its image › *Save image as…*, keep its file name (e.g. `FRAN_0528_0054_L-medium.jpg`). Twenty or so make a good start.
"""

HTR = '''
import unicodedata, difflib
from PIL import Image
from arvestapi.iiif import annotation

HTR_MODEL = "10.5281/zenodo.13788177"   # McCATMuS: handwriting, print and typescript, 16th-21st c., mostly French
_htr = {}

def read_image(path):
    """What Kraken reads in an image: its size and its lines [{"text", "box": {x, y, w, h}, "conf"}], in the image's pixels."""
    if not _htr:   # the first time: the models (the layout one comes with Kraken; the reading one from Zenodo)
        from htrmopo import get_model
        from kraken.tasks import SegmentationTaskModel, RecognitionTaskModel
        from kraken.configs import SegmentationInferenceConfig, RecognitionInferenceConfig
        folder = get_model(HTR_MODEL)
        _htr.update(seg=SegmentationTaskModel.load_model(), seg_cfg=SegmentationInferenceConfig(), rec_cfg=RecognitionInferenceConfig(),
                    rec=RecognitionTaskModel.load_model(next(p for p in folder.iterdir() if p.suffix == ".mlmodel")))
    im = Image.open(path).convert("RGB")
    lines = []
    for r in _htr["rec"].predict(im, _htr["seg"].predict(im, _htr["seg_cfg"]), _htr["rec_cfg"]):
        text = unicodedata.normalize("NFC", r.prediction).strip()
        if text and r.boundary:
            xs, ys = zip(*r.boundary)
            lines.append({"text": text, "box": {"x": int(min(xs)), "y": int(min(ys)), "w": int(max(xs) - min(xs)), "h": int(max(ys) - min(ys))},
                          "conf": round(sum(r.confidences) / len(r.confidences), 2) if r.confidences else None})
    return {"size": list(im.size), "lines": lines}

def read_all(paths, cache="readings.json"):
    """Reads each image once: the readings are kept in `cache`, run it again and nothing is read twice."""
    done = json.load(open(cache, encoding="utf-8")) if os.path.exists(cache) else {}
    for p in tqdm(paths, desc="Reading"):
        if image_name(p) not in done:
            done[image_name(p)] = read_image(p)
            json.dump(done, open(cache, "w", encoding="utf-8"), ensure_ascii=False)
    return {image_name(p): done[image_name(p)] for p in paths}

def similar(term, text):
    """How close `term` comes to a stretch of `text` (0-1), accents and case ignored: the reading makes small mistakes."""
    t, words = fold(term), fold(text).split()
    n, best = len(t.split()), 0.0
    for i in range(len(words)):
        for k in {max(1, n - 1), n, n + 1}:
            best = max(best, difflib.SequenceMatcher(None, t, " ".join(words[i:i + k])).ratio())
    return best

def find_terms(reading, terms, threshold=0.8):
    """Where each term is read: [{"term", "text" (the line), "box", "score"}]."""
    return [{"term": term, "text": line["text"], "box": line["box"], "score": round(sc, 2)}
            for line in reading["lines"] for term in terms if (sc := similar(term, line["text"])) >= threshold]

def annotate_found(doc, page, hits, size, machine):
    """Hits as annotations on a page of a document (boxes scaled from the image read to the page), once."""
    content = doc.get_content(refresh=True)
    canvas = iiif.pages(content)[page]
    sx, sy = (canvas.get("width") or size[0]) / size[0], (canvas.get("height") or size[1]) / size[1]
    there = json.dumps(iiif.annotations_of(content, page), ensure_ascii=False)
    notes = []
    for h in hits:
        text = f"<p><strong>{h['term']}</strong> · {h['text']}</p>"
        if text in there:
            continue
        b = h["box"]
        notes.append(annotation(text, canvas=canvas, xywh=(round(b["x"] * sx), round(b["y"] * sy), round(b["w"] * sx), round(b["h"] * sy)),
                                kind="machine", machine=machine, confidence=h["score"], tags=[h["term"]]))
    if notes:
        doc.add_annotations(notes, page=page)
    return len(notes)

MACHINE = "Kraken (Kiessling), McCATMuS (Chagué)"
'''

READ_NOTE = """
**Reading them.** [Kraken](https://kraken.re) (Kiessling) finds the lines of each image, then the **McCATMuS** model (Chagué, CC BY 4.0) reads them: it was trained on French handwriting, print and typescript from the 16th to the 21st century. Expect mistakes: what follows looks for words *close* to the ones searched, not identical. On Colab's CPU, a page takes from a few seconds to a minute (*Runtime › Change runtime type › GPU* goes faster); the readings are kept in `readings.json`, so nothing is read twice.
"""

KRAKEN_PIP = 'need(("kraken", "kraken"))   # handwriting recognition (and its htrmopo model downloader)'

CLIP = '''
import torch, open_clip
from PIL import Image
model, _, preprocess = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k")
tokenizer = open_clip.get_tokenizer("ViT-B-32")
model.eval()

def zero_shot(paths, prompts):
    """Each image's probability for each prompt (CLIP reads English best)."""
    with torch.no_grad():
        text = model.encode_text(tokenizer(prompts)); text /= text.norm(dim=-1, keepdim=True)
        rows = []
        for p in tqdm(paths, desc="Scoring"):
            img = model.encode_image(preprocess(Image.open(p).convert("RGB")).unsqueeze(0)); img /= img.norm(dim=-1, keepdim=True)
            rows.append((100 * img @ text.T).softmax(dim=-1)[0].tolist())
    return rows
'''


def pictoria(id, corpus, **kw):
    kw.setdefault("needs", "Nothing to start; an Arvest account for the last step")
    return notebook(id=f"pictoria-{id}", section="pictoria", collection="pictoria", corpus=corpus, **kw)


def pictoria_setup(nb, pips=(), extra=""):
    setup(nb, pips=['need(("pandas", "pandas"), ("matplotlib", "matplotlib"))', *pips], imports=PICTORIA_DATA + PICTORIA_WRITE + extra,
          note="The corpus comes from Arvest Learn (the Archives nationales' finding aids, Licence Ouverte 2.0).")


def pictoria_back(nb, folder_word, value_code, labels, text="", result="", types=None):
    """Writes a result into the Data of the corpus's documents in the participant's Arvest (`value_code` sets `values`).
    A chart `result` is made only when no document was updated; uploaded images only when no document shows them."""
    uploads = "add_my_images" in result
    names = ", ".join(f"*{l}*" for l in labels)
    graph = f" (for instance *{labels[1]}* against *{labels[2]}*)" if len(labels) > 2 else ""
    nb.md(f"""
## Back in Arvest

{dedent(text) or "The result goes into the documents of this corpus that you added to your Arvest from Arvest Learn (folder *PictorIA*), if any."} It goes into each document's **Data** ({names}): on Arvest's Documents page, filter and sort by them, or plot them in the graph view{graph}. {"Your images that are not among your documents yet become documents too, with what the model found in their Data." if uploads else "If none of your documents is from this corpus, the chart of the result is saved as a document instead."}
""")
    nb.code(f"""
ar = connect()
TYPES = {types or {}!r}
docs = [d for d in ar.get_documents(folder="PictorIA") if "{folder_word}" in d.folder]
print(f"{{len(docs)}} documents of this corpus in your Arvest")
done, matched = 0, set()
for d in tqdm(docs, desc="Updating"):
    content = d.get_content() or {{}}
{textwrap.indent(dedent(value_code), "    ")}
    values = {{k: v for k, v in plain(values).items() if v is not None and v != "" and v != []}}
    if values and d.set_data(values, types={{k: t for k, t in TYPES.items() if k in values}}):
        done += 1
        matched.update(image_names(content))
print(f"👍 {{done}} documents updated" + ("" if docs else " (add documents of this corpus from Arvest Learn's collection page to update them too)"))
""")
    if result and not uploads:
        result = "if not done:   # none of your documents is from this corpus: the chart, as a document of its own\n" + textwrap.indent(dedent(result).strip(), "    ") + "\n"
    if result:
        nb.code(result)
    cleanup_step(nb)


# ------------------------------------------------------------------ cadastre
nb = pictoria("cadastre-mentions", "cadastre", title="Plans cadastraux: find the mentions of a closed list",
    lead="The challenge: spot the mentions of a closed list (*fabrique, atelier, usine, boutique, porte cochère, magasin…*) on the plans of Paris (1809-1854). Search the descriptions first, then read the plans themselves with a handwriting model and compare: what the images show that the descriptions do not say.",
    schema="search", task="Search", media="Images · Text (descriptions)", level="Intermediate", minutes=25,
    needs="Plans saved from Arvest Learn (for the reading); an Arvest account for the last step",
    steps=["Load the corpus", "Search the closed list in the descriptions", "See where the mentions are", "Read plans you saved with a handwriting model",
           "Compare the images with the descriptions", "Add the mentions to your Arvest documents, where they are on the plan"],
    credits=["kraken", "mccatmus"])
pictoria_setup(nb, pips=[KRAKEN_PIP], extra=UPLOAD_AN + HTR)
nb.step("Load the corpus", "19 882 plans, each with its title, call number and place in the finding aid (its *article*).")
nb.code('''
cadastre = load("cadastre")
cadastre["article"] = cadastre["path"].map(lambda p: p[0] if p else "")
cadastre[["title", "cote", "article"]].head()
''')
nb.step("Search the closed list", "Words, accents ignored, at the start of a word (so *cour* finds *cours* but not *recours*). Change `TERMS` to your list.")
nb.code('''
TERMS = ["fabrique", "atelier", "usine", "boutique", "porte cochère", "magasin", "manufacture", "hangar", "écurie", "cour"]

text = (cadastre["title"] + " " + cadastre["note"]).map(fold)
for term in TERMS:
    cadastre[term] = text.str.contains(r"\\b" + re.escape(fold(term)), regex=True)
cadastre["mentions"] = cadastre[TERMS].apply(lambda row: ", ".join(t for t in TERMS if row[t]), axis=1)

print(cadastre[TERMS].sum().sort_values(ascending=False).to_string())
print(f"\\n{(cadastre['mentions'] == '').sum()} of {len(cadastre)} plans mention none of them.")
''')
nb.step("Where they are", "Mentions per article of the finding aid.")
nb.code('''
by_article = cadastre.groupby("article")[TERMS].sum()
by_article[by_article.sum(axis=1) > 0].sort_values("boutique", ascending=False).head(15)
''')
nb.step("The plans to read on the image", """
Plans whose description mentions nothing: an image model (text detection, then handwriting recognition, e.g. with eScriptorium/Kraken) has the most to add there. Each link opens the plan on the Archives nationales' site.
""")
nb.code('''
to_read = cadastre[cadastre["mentions"] == ""].copy()
to_read["notice"] = "https://www.siv.archives-nationales.culture.gouv.fr/siv/UD/" + to_read["finding_aid"] + "/" + to_read["id"]
to_read[["title", "cote", "notice"]].head(10)
''')
nb.step("Read plans you saved", AN_IMAGES_NOTE.format(site=SITE, corpus="cadastre") + "\nTake some plans whose descriptions mention the list, and some that do not (the table above): the comparison needs both." + READ_NOTE)
nb.code('paths = my_images("my_plans")')
nb.code('''
readings = read_all(paths)
for name, r in list(readings.items())[:2]:
    print(f"{name}: {len(r['lines'])} lines")
    print("  " + "\\n  ".join(l["text"] for l in r["lines"][:8]))
''')
nb.step("Compare the images with the descriptions", """
For each plan you read: the terms of `TERMS` in its description, those read on its image (a line *close* to the term, `THRESHOLD` from 0 to 1), both, or only one. *Only on the image* is what reading the plans adds; *only in the description* is what the reading missed (or what the description says without the plan showing it).
""")
nb.code('''
THRESHOLD = 0.8
record_of = records_of(cadastre)
rows = []
for name, reading in readings.items():
    hits = find_terms(reading, TERMS, THRESHOLD)
    read = sorted({h["term"] for h in hits})
    i = record_of.get(name)
    described = [t for t in TERMS if i is not None and cadastre.loc[i, t]]
    rows.append({"image": name, "plan": cadastre.loc[i, "title"] if i is not None else "(not in the corpus)",
                 "description": described, "image (read)": read, "both": [t for t in read if t in described],
                 "only on the image": [t for t in read if t not in described], "only in the description": [t for t in described if t not in read],
                 "hits": hits})
compare = pd.DataFrame(rows, columns=["image", "plan", "description", "image (read)", "both", "only on the image", "only in the description", "hits"]).set_index("image")
print(pd.DataFrame({col: [sum(t in v for v in compare[col]) for t in TERMS] for col in ["description", "image (read)", "both"]}, index=TERMS).to_string())
compare.drop(columns="hits")
''')
nb.code('''
for name, row in compare.iterrows():   # each mention read, with its line
    for h in row["hits"]:
        print(f"{name}  {h['term']:<14} {h['score']:.2f}  {h['text']}")
''')
pictoria_back(nb, "Plans cadastraux", '''
rid = record_id(content)
hit = cadastre[cadastre["key"] == rid]
values = {}
if len(hit):
    row = hit.iloc[0]
    values = {"Mentions (liste fermée)": [t for t in TERMS if row[t]], "Mentions (nombre)": int(row[TERMS].sum()),
              "Année": row["years"][0] if isinstance(row["years"], list) and row["years"] else None, "Article": row["article"]}
for page, name in enumerate(image_names(content)):   # a plan you read: what is on it, and where
    if name in compare.index:
        values["Mentions (lues sur le plan)"] = compare.loc[name, "image (read)"]
        values["Mentions (plan seulement)"] = compare.loc[name, "only on the image"]
        values["Mentions lues (nombre)"] = len(compare.loc[name, "image (read)"])
        annotate_found(d, page, compare.loc[name, "hits"], readings[name]["size"], MACHINE)
''', ["Mentions (liste fermée)", "Mentions (nombre)", "Mentions lues (nombre)", "Mentions (lues sur le plan)", "Mentions (plan seulement)", "Année", "Article"],
    text="The result goes into the documents of this corpus that you added to your Arvest from Arvest Learn (folder *PictorIA*), if any; on the plans you read, each mention found is an annotation where it is (a program's result, to check). Plans you read that are not among your documents become documents of their own, with the same.",
    types={"Mentions (liste fermée)": "list", "Mentions (nombre)": "number", "Année": "number", "Mentions (lues sur le plan)": "list",
           "Mentions (plan seulement)": "list", "Mentions lues (nombre)": "number"}, result='''
rest = [p for p in paths if image_name(p) not in matched]   # plans you read that are not among your documents
added = add_my_images(ar, rest, lambda p: compare.loc[image_name(p), "plan"] if image_name(p) in compare.index else image_name(p),
                      lambda p: {"Mentions (lues sur le plan)": compare.loc[image_name(p), "image (read)"],
                                 "Mentions (description)": compare.loc[image_name(p), "description"],
                                 "Mentions (plan seulement)": compare.loc[image_name(p), "only on the image"],
                                 "Mentions lues (nombre)": len(compare.loc[image_name(p), "image (read)"])})
for path, doc in added.items():
    annotate_found(doc, 0, compare.loc[image_name(path), "hits"], readings[image_name(path)]["size"], MACHINE)
if not done and not added:   # nothing of this corpus in your Arvest: the chart, as a document of its own
''' + textwrap.indent(chart(
    'cadastre[TERMS].sum().sort_values().plot.barh(ax=ax, color="#6d4bd8"); ax.set_xlabel("plans")',
    "Plans cadastraux de Paris: the closed list in the descriptions",
    'f"Plans whose descriptions mention each term of the closed list ({len(cadastre)} plans)."',
    '{t: int(cadastre[t].sum()) for t in TERMS}'), "    "))

# ------------------------------------------------------------------ inventaires
nb = pictoria("iad-people", "iad-1751", title="Inventaires après décès de 1751: the people in the descriptions",
    lead="The challenge: find the terms of the descriptions (*inventaire, prénom, nom, profession, « veuve »…*) on the images, and train a model to read inventories. The notes list each person involved: turned into a table, they are the words a reader expects on each first page. A handwriting model then reads first pages you saved, and the two are compared.",
    schema="extract", task="Extract", media="Images · Text (descriptions)", level="Intermediate", minutes=25,
    needs="First pages saved from Arvest Learn (for the reading); an Arvest account for the last step",
    steps=["Load the corpus", "Read the people out of the notes", "Civil status and professions", "The words to look for on each first page",
           "Read first pages you saved with a handwriting model", "Compare what is read with the notes", "Add the people and the words found to your Arvest documents"],
    credits=["kraken", "mccatmus"])
pictoria_setup(nb, pips=[KRAKEN_PIP], extra=UPLOAD_AN + HTR)
nb.step("Load the corpus", "2 162 inventories made in 1751, out of all the acts of 115 notaries.")
nb.code('''
iad = load("iad-1751")
print(iad.loc[0, "title"])
print(iad.loc[0, "note"][:600])
''')
nb.step("Read the people out of the notes", "Each *Intervenant* has a name, sometimes a civil status, a profession, relations: a regular expression reads them.")
nb.code('''
PERSON = re.compile(r"Intervenant (\\d+)[^:]*:\\s*Nom, qualité\\s*:\\s*(?P<name>[^.]+(?:\\.[^.]+)?)\\.\\s*"
                    r"(?:État civil\\s*:\\s*(?P<civil>[^.]+)\\.)?\\s*(?:Profession\\s*:\\s*(?P<profession>[^.]+)\\.)?\\s*"
                    r"(?:Relations\\s*:\\s*(?P<relations>[^.]+)\\.)?", re.I)
rows = []
for _, r in iad.iterrows():
    for m in PERSON.finditer(r["note"]):
        f = {k: (v or "").strip() for k, v in m.groupdict().items()}
        f["civil"] = f["civil"].split(" ")[0]   # "décédé", "mariée", "veuve"… (what follows is another note)
        rows.append({"record": r["key"], "cote": r["cote"], "date": r["date"], "n": int(m.group(1)), **f})
people = pd.DataFrame(rows)
print(f"{len(people)} people in {people['record'].nunique()} inventories")
people.head(8)
''')
nb.step("Civil status and professions")
nb.code('''
print(people["civil"].replace("", "(not given)").value_counts().head(8).to_string(), "\\n")
print(people["profession"].replace("", "(not given)").value_counts().head(15).to_string())
''')
nb.step("The words to look for", """
For each inventory, the names and words its first page should show: compare them with a transcription (e.g. from a handwriting model such as TrOCR or a Kraken model in eScriptorium) to measure how well it reads.
""")
nb.code('''
def expected_words(record):
    words = {"inventaire"}
    for name in people.loc[people["record"] == record, "name"]:
        words |= {w for w in re.findall(r"[A-ZÉÈ][\\wéèêàç'-]+", name) if w not in ("Mme", "Mlle", "M", "État")}
    if people.loc[people["record"] == record, "civil"].str.contains("veuv").any():
        words.add("veuve")
    return sorted(words)

sample = people["record"].iloc[0]
print(iad.set_index("key").loc[sample, "title"])
print(expected_words(sample))
''')
nb.step("Read first pages you saved", AN_IMAGES_NOTE.format(site=SITE, corpus="iad-1751") + "\nSave the **first page** of some inventories: the one that names the people." + READ_NOTE)
nb.code('paths = my_images("my_inventories")')
nb.code('''
readings = read_all(paths)
for name, r in list(readings.items())[:2]:
    print(f"{name}: {len(r['lines'])} lines")
    print("  " + "\\n  ".join(l["text"] for l in r["lines"][:8]))
''')
nb.step("Compare what is read with the notes", """
For each page you read: the words its notes make a reader expect (above), those found in the reading (a line *close* to the word, `THRESHOLD` from 0 to 1), and the share found. A high share: the model reads this hand well enough to find people; a low one: a page to transcribe by hand, and to train a model with (eScriptorium).
""")
nb.code('''
THRESHOLD = 0.8
record_of = records_of(iad)
rows = []
for name, reading in readings.items():
    i = record_of.get(name)
    expected = expected_words(iad.loc[i, "key"]) if i is not None else []
    hits = find_terms(reading, expected, THRESHOLD)
    found = sorted({h["term"] for h in hits})
    rows.append({"image": name, "inventory": iad.loc[i, "title"] if i is not None else "(not in the corpus)", "expected": expected,
                 "found": found, "missed": [w for w in expected if w not in found],
                 "share": round(len(found) / len(expected), 2) if expected else None, "hits": hits})
compare = pd.DataFrame(rows, columns=["image", "inventory", "expected", "found", "missed", "share", "hits"]).set_index("image")
if len(compare):
    print(f"On average, {compare['share'].mean():.0%} of the words of the notes are found on the page.")
compare.drop(columns="hits")
''')
pictoria_back(nb, "Inventaires", '''
rid = record_id(content)
sub = people[people["record"] == rid]
values = {"Personnes (notes)": [f"{p['name']} ({p['civil'] or '?'}{', ' + p['profession'] if p['profession'] else ''})" for _, p in sub.iterrows()],
          "Personnes (nombre)": len(sub), "Professions": sorted({x for x in sub["profession"] if x}),
          "États civils": sorted({x for x in sub["civil"] if x})} if len(sub) else {}
for page, name in enumerate(image_names(content)):   # a page you read: the words found, and where
    if name in compare.index:
        values["Mots retrouvés (page)"] = compare.loc[name, "found"]
        values["Mots retrouvés (part)"] = compare.loc[name, "share"]
        annotate_found(d, page, compare.loc[name, "hits"], readings[name]["size"], MACHINE)
''', ["Personnes (notes)", "Personnes (nombre)", "Mots retrouvés (part)", "Professions", "États civils", "Mots retrouvés (page)"],
    text="The result goes into the documents of this corpus that you added to your Arvest from Arvest Learn (folder *PictorIA*), if any; on the pages you read, each word found is an annotation where it is (a program's result, to check). Pages you read that are not among your documents become documents of their own, with the same.",
    types={"Personnes (notes)": "list", "Personnes (nombre)": "number", "Professions": "list", "États civils": "list",
           "Mots retrouvés (page)": "list", "Mots retrouvés (part)": "number"}, result='''
rest = [p for p in paths if image_name(p) not in matched]   # pages you read that are not among your documents
added = add_my_images(ar, rest, lambda p: compare.loc[image_name(p), "inventory"] if image_name(p) in compare.index else image_name(p),
                      lambda p: {"Mots attendus (notes)": compare.loc[image_name(p), "expected"], "Mots retrouvés (page)": compare.loc[image_name(p), "found"],
                                 "Mots retrouvés (part)": compare.loc[image_name(p), "share"]})
for path, doc in added.items():
    annotate_found(doc, 0, compare.loc[image_name(path), "hits"], readings[image_name(path)]["size"], MACHINE)
if not done and not added:   # nothing of this corpus in your Arvest: the chart, as a document of its own
''' + textwrap.indent(chart(
    'people["profession"].replace("", "(not given)").value_counts().head(15).sort_values().plot.barh(ax=ax, color="#6d4bd8"); ax.set_xlabel("people")',
    "Inventaires après décès, 1751: professions of the people involved",
    'f"{len(people)} people in {people[\'record\'].nunique()} inventories, read out of the notes."',
    '{"people": len(people), "inventories": int(people["record"].nunique())}'), "    "))

# ------------------------------------------------------------------ ecclésiastiques
nb = pictoria("ecclesiastiques-fields", "ecclesiastiques", title="Fichier des ecclésiastiques: what the inventory leaves out",
    lead="The challenge: find the fields filled in on the cards (date of birth, the *Renseignements* column) that the inventory leaves out, starting with the diocese of Périgueux. The notes are structured but never give a date of birth: a handwriting model reads cards you saved, and what they give is compared with the notes.",
    schema="compare", task="Extract", media="Images · Text (descriptions)", level="Intermediate", minutes=25,
    needs="Cards saved from Arvest Learn (for the reading); an Arvest account for the last step",
    steps=["Load the corpus (31 MB)", "Split the notes into fields", "The priests whose notes are thinnest", "Read cards you saved with a handwriting model",
           "What the cards add to the notes", "Add the fields found to your Arvest documents"],
    credits=["kraken", "mccatmus"])
pictoria_setup(nb, pips=[KRAKEN_PIP], extra=UPLOAD_AN + HTR)
nb.step("Load the corpus", "62 697 records (31 MB: a few seconds). The diocese of Périgueux has a thousand priests.")
nb.code('''
eccl = load("ecclesiastiques")
eccl["diocese"] = eccl["path"].map(lambda p: p[0] if p else "")
perigueux = eccl[eccl["diocese"].str.contains("Périgueux") & (eccl["note"] != "")].copy()
print(f"{len(perigueux)} priests of the diocese of Périgueux")
''')
nb.step("Split the notes into fields", "*Carrière*, *Type de renseignements*, *Observations*: which share of the priests has each.")
nb.code('''
FIELD = re.compile(r"(Carrière|Type de renseignements|Observations|Naissance|Né le)\\s*:\\s*")
def fields(note):
    parts = FIELD.split(note)
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}
split = perigueux["note"].map(fields).apply(pd.Series)
perigueux = perigueux.join(split)
print((split.notna().mean() * 100).round(1).astype(str).add(" %").to_string())
print("\\nNo date of birth in the inventory: that is on the cards.")
''')
nb.step("The thinnest notes", "No observations, a short career: their cards have the most to add. (The cards' images are filed by box: a priest's record shows the first image of his box; his card is a few images on.)")
nb.code('''
perigueux["note length"] = perigueux["note"].str.len()
thin = perigueux[perigueux["Observations"].isna()].sort_values("note length")
print(len(thin), "priests without observations")
thin[["title", "date", "cote", "Carrière"]].head(10)
''')
nb.step("Read cards you saved", AN_IMAGES_NOTE.format(site=SITE, corpus="ecclesiastiques") + "\nSave the cards of some priests of the diocese of Périgueux (those above have the most to add)." + READ_NOTE)
nb.code('paths = my_images("my_cards")')
nb.code('''
readings = read_all(paths)
for name, r in list(readings.items())[:2]:
    print(f"{name}: {len(r['lines'])} lines")
    print("  " + "\\n  ".join(l["text"] for l in r["lines"][:8]))
''')
nb.step("What the cards add", """
On each card read: a **date of birth** (a line with *né*, *née* or *naissance* and a year) and what follows the label **Renseignements**. Compared with the priest's notes: the date of birth is never there; the *Renseignements* are new when the notes have no *Observations*. Adjust `BIRTH` and `LABEL` to the cards you see.
""")
nb.code('''
MONTHS = "janvier|fevrier|mars|avril|mai|juin|juillet|aout|septembre|octobre|novembre|decembre"
BIRTH = re.compile(r"\\b(?:ne|nee|naissance)\\b\\D{0,40}?(1[789]\\d\\d)|\\b\\d{1,2}(?:er)?\\s+(?:" + MONTHS + r")\\s+(1[789]\\d\\d)")   # "né le …", or the first date written out
LABEL = "renseignements"

def card(reading):
    """The date of birth and the Renseignements read on a card, with their lines."""
    out = {"birth": None, "info": "", "hits": []}
    lines = reading["lines"]
    for n, line in enumerate(lines):
        m = BIRTH.search(fold(line["text"]))
        if m and out["birth"] is None:
            out["birth"] = int(m.group(1) or m.group(2))
            out["hits"].append({"term": "date de naissance", "text": line["text"], "box": line["box"], "score": line["conf"] or 1.0})
        words = line["text"].split()
        at = next((k for k, w in enumerate(words) if similar(LABEL, w) >= 0.8), None)
        if at is not None and not out["info"]:
            out["info"] = " ".join(words[at + 1:] + ([lines[n + 1]["text"]] if n + 1 < len(lines) else [])).strip(" :")
            out["hits"].append({"term": "renseignements", "text": line["text"], "box": line["box"], "score": line["conf"] or 1.0})
    return out

record_of = records_of(eccl)
rows = []
for name, reading in readings.items():
    i = record_of.get(name)
    notes = fields(eccl.loc[i, "note"]) if i is not None else {}
    c = card(reading)
    to_add = (["date de naissance"] if c["birth"] else []) + (["renseignements"] if c["info"] and "Observations" not in notes else [])
    rows.append({"image": name, "priest": eccl.loc[i, "title"] if i is not None else "(not in the corpus)", "born (card)": c["birth"],
                 "renseignements (card)": c["info"], "observations (notes)": notes.get("Observations", ""), "to add": to_add, "hits": c["hits"]})
compare = pd.DataFrame(rows, columns=["image", "priest", "born (card)", "renseignements (card)", "observations (notes)", "to add", "hits"]).set_index("image")
print(f"{compare['born (card)'].notna().sum()} of {len(compare)} cards give a year of birth the notes do not have.")
compare.drop(columns="hits")
''')
pictoria_back(nb, "ecclésiastiques", '''
rid = record_id(content)
hit = perigueux[perigueux["key"] == rid]
values = {}
if len(hit):
    row = hit.iloc[0]
    values = {"À compléter (fiche)": ["date de naissance"] + ([] if isinstance(row["Observations"], str) else ["renseignements"]),
              "Champs de la notice (nombre)": int(row[split.columns].notna().sum())}
for page, name in enumerate(image_names(content)):   # a card you read: what it adds, and where
    if name in compare.index:
        values["À compléter (fiche)"] = compare.loc[name, "to add"]
        values["Année de naissance (fiche)"] = compare.loc[name, "born (card)"]
        values["Renseignements (fiche)"] = compare.loc[name, "renseignements (card)"]
        annotate_found(d, page, compare.loc[name, "hits"], readings[name]["size"], MACHINE)
''', ["À compléter (fiche)", "Année de naissance (fiche)", "Champs de la notice (nombre)", "Renseignements (fiche)"],
    text="The result goes into the documents of this corpus that you added to your Arvest from Arvest Learn (folder *PictorIA*), if any; on the cards you read, what was found is an annotation where it is (a program's result, to check). Cards you read that are not among your documents become documents of their own, with the same.",
    types={"À compléter (fiche)": "list", "Champs de la notice (nombre)": "number", "Année de naissance (fiche)": "number"}, result='''
rest = [p for p in paths if image_name(p) not in matched]   # cards you read that are not among your documents
added = add_my_images(ar, rest, lambda p: compare.loc[image_name(p), "priest"] if image_name(p) in compare.index else image_name(p),
                      lambda p: {"À compléter (fiche)": compare.loc[image_name(p), "to add"], "Année de naissance (fiche)": compare.loc[image_name(p), "born (card)"],
                                 "Renseignements (fiche)": compare.loc[image_name(p), "renseignements (card)"]})
for path, doc in added.items():
    annotate_found(doc, 0, compare.loc[image_name(path), "hits"], readings[image_name(path)]["size"], MACHINE)
if not done and not added:   # nothing of this corpus in your Arvest: the chart, as a document of its own
''' + textwrap.indent(chart(
    '(split.notna().mean() * 100).sort_values().plot.barh(ax=ax, color="#6d4bd8"); ax.set_xlabel("% of the priests")',
    "Fichier des ecclésiastiques, Périgueux: what the notes give",
    'f"Share of the {len(perigueux)} priests of the diocese of Périgueux whose notes give each field; dates of birth are on the cards."',
    '{"priests": len(perigueux), "without observations": len(thin)}'), "    "))

# ------------------------------------------------------------------ photos idf
nb = pictoria("photos-objects", "photos-idf", title="Photographies de la région parisienne: objects from a closed list",
    lead="The challenge: better identify the objects visible in the photographs, from a closed list (*église, bâtiment, route, rivière, affiche, personne…*). A zero-shot model (CLIP) scores each photograph against the list, with no training; the titles, which often name what they show, check it.",
    schema="classify", task="Classify", media="Images", level="Intermediate", minutes=20,
    needs="Photographs saved from Arvest Learn; an Arvest account for the last step",
    steps=["Load the descriptions", "What the titles already name", "Upload your photographs", "Score them against the list", "Compare with the titles", "Add the labels to your Arvest documents"],
    credits=["openclip"])
pictoria_setup(nb, pips=['need(("open_clip", "open_clip_torch"), ("torch", "torch"))'], extra=UPLOAD_AN + CLIP)
nb.step("Load the descriptions")
nb.code('''
photos = load("photos-idf")
by_image = photos.explode("images").set_index("images")
photos[["title", "date", "cote"]].head()
''')
nb.step("What the titles name", "A rough ground truth: the labels the titles already use.")
nb.code('''
LABELS = {"église": "church", "bâtiment": "building", "route": "road", "rivière": "river", "pont": "bridge",
          "affiche": "poster", "personne": "person", "arbre": "tree", "place": "town square", "fontaine": "fountain"}
for fr in LABELS:
    photos[fr] = photos["title"].map(fold).str.contains(r"\\b" + fold(fr))
photos[list(LABELS)].sum().sort_values(ascending=False)
''')
nb.step("Upload your photographs", AN_IMAGES_NOTE.format(site=SITE, corpus="photos-idf"))
nb.code('paths = my_images("my_photos")')
nb.step("Score them", "Each photograph against each label: the best one is its label.")
nb.code('''
scores = pd.DataFrame(zero_shot(paths, [f"a black and white photograph of a {en}" for en in LABELS.values()]),
                      columns=list(LABELS), index=[image_name(p) for p in paths])
scores["best"] = scores.idxmax(axis=1)
scores["score"] = scores[list(LABELS)].max(axis=1).round(2)
scores[["best", "score"]]
''')
nb.step("Compare with the titles", "Does the model's label appear in the title? Where it does not, look: the model may be wrong, or the title silent.")
nb.code('''
scores["title"] = [by_image["title"].get(n, "") for n in scores.index]
scores["title agrees"] = [fold(b) in fold(t) for b, t in zip(scores["best"], scores["title"])]
print(f"Agreement with the titles: {scores['title agrees'].mean():.0%}")
scores[["best", "title", "title agrees"]]
''')
pictoria_back(nb, "Photographies de la région", '''
name = (image_names(content) or [""])[0]
values = {"Objet (CLIP, liste fermée)": scores.loc[name, "best"], "Objet (score)": round(float(scores.loc[name, "score"]), 3)} if name in scores.index else {}
''', ["Objet (CLIP, liste fermée)", "Objet (score)"], types={"Objet (score)": "number"}, result='''
add_my_images(ar, [p for p in paths if image_name(p) not in matched], lambda p: by_image["title"].get(image_name(p), image_name(p)) if isinstance(by_image["title"].get(image_name(p)), str) else image_name(p),
              lambda p: {"Objet (CLIP, liste fermée)": scores.loc[image_name(p), "best"], "Objet (score)": round(float(scores.loc[image_name(p), "score"]), 3)})
''')

# ------------------------------------------------------------------ lapie
nb = pictoria("lapie-places", "lapie", title="Photographies aériennes Lapie: types of places",
    lead="The challenge: recognise the type of place in each aerial photograph and index it with the Archives nationales' vocabulary of place types (Garance). The same zero-shot scoring, with a list of place types: replace the example list with the Garance terms you want.",
    schema="classify", task="Classify", media="Images", level="Intermediate", minutes=20,
    needs="Photographs saved from Arvest Learn; an Arvest account for the last step",
    steps=["Choose the place types", "Upload your photographs", "Score them", "Look at the uncertain ones", "Compare with the descriptions", "Add the types to your Arvest documents"],
    credits=["openclip"])
pictoria_setup(nb, pips=['need(("open_clip", "open_clip_torch"), ("torch", "torch"))'], extra=UPLOAD_AN + CLIP)
nb.step("The place types", "A Garance term, and what the model is asked (in English).")
nb.code('''
PLACE_TYPES = {
    "village": "an aerial photograph of a village", "ville": "an aerial photograph of a town",
    "église": "an aerial photograph of a church", "château": "an aerial photograph of a castle",
    "usine": "an aerial photograph of a factory", "ferme": "an aerial photograph of a farm",
    "port": "an aerial photograph of a harbour", "gare": "an aerial photograph of a railway station",
    "pont": "an aerial photograph of a bridge", "plage": "an aerial photograph of a beach",
}
lapie = load("lapie")
print(lapie["path"].map(lambda p: p[0]).value_counts().to_string())
''')
nb.step("Upload your photographs", AN_IMAGES_NOTE.format(site=SITE, corpus="lapie"))
nb.code('paths = my_images("my_lapie")')
nb.step("Score them")
nb.code('''
types = pd.DataFrame(zero_shot(paths, list(PLACE_TYPES.values())), columns=list(PLACE_TYPES), index=[image_name(p) for p in paths])
types["type"] = types.idxmax(axis=1)
types["score"] = types[list(PLACE_TYPES)].max(axis=1).round(2)
types["second"] = types[list(PLACE_TYPES)].apply(lambda r: r.sort_values().index[-2], axis=1)
types[["type", "score", "second"]]
''')
nb.step("The uncertain ones", "Below 0.5, the model hesitates: often two types are both right (a village with its church). Look at them first.")
nb.code('''
from PIL import Image
import matplotlib.pyplot as plt
unsure = types[types["score"] < 0.5].index[:8]
fig, axes = plt.subplots(1, max(1, len(unsure)), figsize=(3 * max(1, len(unsure)), 3), squeeze=False)
for ax, name in zip(axes[0], unsure):
    ax.imshow(Image.open(next(p for p in paths if image_name(p) == name))); ax.axis("off")
    ax.set_title(f"{types.loc[name, 'type']} / {types.loc[name, 'second']}", fontsize=8)
plt.show()
''')
nb.step("Compare with the descriptions", """
The descriptions give only the département and the view's number: the type of place is what the model adds. Per département, the types it sees (a coastal département should have ports and beaches; if not, look at the list of types or the prompts).
""")
nb.code('''
record_of = records_of(lapie)
types["département"] = [lapie.loc[record_of[n], "path"][0] if n in record_of and lapie.loc[record_of[n], "path"] else "?" for n in types.index]
types["description"] = [lapie.loc[record_of[n], "title"] if n in record_of else "" for n in types.index]
pd.crosstab(types["département"], types["type"])
''')
pictoria_back(nb, "Lapie", '''
name = (image_names(content) or [""])[0]
values = {"Type de lieu (CLIP)": types.loc[name, "type"], "Type de lieu (score)": round(float(types.loc[name, "score"]), 3),
          "Second type": types.loc[name, "second"]} if name in types.index else {}
''', ["Type de lieu (CLIP)", "Type de lieu (score)", "Second type"], types={"Type de lieu (score)": "number"}, result='''
add_my_images(ar, [p for p in paths if image_name(p) not in matched],
              lambda p: types.loc[image_name(p), "description"] or image_name(p),
              lambda p: {"Type de lieu (CLIP)": types.loc[image_name(p), "type"], "Type de lieu (score)": round(float(types.loc[image_name(p), "score"]), 3),
                         "Second type": types.loc[image_name(p), "second"], "Département": types.loc[image_name(p), "département"]})
''')

# ------------------------------------------------------------------ émigrés
nb = pictoria("emigres-similar", "emigres", title="Présumés émigrés: group documents that look alike",
    lead="The challenge: find the *typical* documents of the dossiers (illustrated revolutionary letterheads, safety cards, military certificates, even playing cards). Embed each image, then group those that look alike: the groups show what recurs, without saying what to look for.",
    schema="group", task="Compare & group", media="Images", level="Intermediate", minutes=20,
    needs="Images saved from Arvest Learn (pages of several dossiers); an Arvest account for the last step",
    steps=["Upload your images", "Embed them", "Group them", "Look at each group", "Compare with the dossiers", "Add the groups to your Arvest documents"],
    credits=["openclip"])
pictoria_setup(nb, pips=['need(("open_clip", "open_clip_torch"), ("torch", "torch"))'], extra=UPLOAD_AN + CLIP + '''
from sklearn.cluster import AgglomerativeClustering
import matplotlib.pyplot as plt
''')
nb.step("Upload your images", AN_IMAGES_NOTE.format(site=SITE, corpus="emigres") + "\nTurn a dossier's pages on Arvest Learn and save several: letterheads and printed forms are often a few pages in.")
nb.code('paths = my_images("my_emigres")')
nb.step("Embed them", "CLIP's image vectors: close vectors, similar pictures.")
nb.code('''
with torch.no_grad():
    vectors = torch.cat([model.encode_image(preprocess(Image.open(p).convert("RGB")).unsqueeze(0)) for p in tqdm(paths, desc="Embedding")])
    vectors = (vectors / vectors.norm(dim=-1, keepdim=True)).numpy()
vectors.shape
''')
nb.step("Group them", "`GROUPS` groups, by average likeness (cosine).")
nb.code('''
GROUPS = min(6, len(paths))
groups = AgglomerativeClustering(n_clusters=GROUPS, metric="cosine", linkage="average").fit_predict(vectors)
pd.Series(groups).value_counts().sort_index()
''')
nb.step("Look at each group", "Name the groups that make sense (letterheads, printed forms, cards…) in `NAMES`.")
nb.code('''
for g in range(GROUPS):
    members = [p for p, k in zip(paths, groups) if k == g][:8]
    fig, axes = plt.subplots(1, len(members), figsize=(2.2 * len(members), 2.8), squeeze=False)
    for ax, p in zip(axes[0], members):
        ax.imshow(Image.open(p)); ax.set_title(image_name(p)[-12:], fontsize=7); ax.axis("off")
    fig.suptitle(f"Group {g + 1}", x=0.02, ha="left"); plt.show()

NAMES = {}   # e.g. {1: "en-tête illustré", 3: "certificat imprimé"}
''')
nb.step("Compare with the dossiers", """
The descriptions say which dossier (and département) each page belongs to. A group spread over many dossiers is a **typical document** (a printed form, a letterhead in use everywhere); a group from one dossier is mostly that dossier's own pages.
""")
nb.code('''
emigres = load("emigres")
record_of = records_of(emigres)
pages = pd.DataFrame({"image": [image_name(p) for p in paths], "group": [NAMES.get(g + 1, f"groupe {g + 1}") for g in groups]})
pages["dossier"] = [emigres.loc[record_of[n], "title"] if n in record_of else "?" for n in pages["image"]]
pages["département"] = [(emigres.loc[record_of[n], "path"] or ["?"])[0] if n in record_of else "?" for n in pages["image"]]
pages.groupby("group").agg(pages=("image", "size"), dossiers=("dossier", "nunique"), départements=("département", "nunique")).sort_values("dossiers", ascending=False)
''')
pictoria_back(nb, "émigrés", '''
names = image_names(content)
values = {"Types de documents (similarité)": sorted({NAMES.get(groups[i] + 1, f"groupe {groups[i] + 1}") for i, p in enumerate(paths) if image_name(p) in names})}
''', ["Types de documents (similarité)"], "Each document of this corpus in your Arvest gets the groups of its pages that you uploaded.", result='''
group_of = dict(zip(paths, groups))
page_of = pages.set_index("image")
add_my_images(ar, [p for p in paths if image_name(p) not in matched], image_name,
              lambda p: {"Types de documents (similarité)": NAMES.get(group_of[p] + 1, f"groupe {group_of[p] + 1}"),
                         "Dossier": page_of.loc[image_name(p), "dossier"], "Département": page_of.loc[image_name(p), "département"]})
''')

# ------------------------------------------------------------------ films
nb = pictoria("films-descriptions", "films-agriculture", title="The films: what their descriptions say",
    lead="The challenge is moving images, but the films are not online: their finding aids describe them, and their files come from the Archives nationales. Meanwhile, the descriptions tell what to expect: dates, formats, frequent words.",
    schema="words", task="Explore", media="Text (descriptions)", level="Beginner", minutes=5,
    steps=["Load both corpora", "Their dates", "Their frequent words", "Save the result in your Arvest", "With the films' files: the video notebooks"])
setup(nb, pips=['need(("pandas", "pandas"), ("matplotlib", "matplotlib"))'], imports="import collections\n" + PICTORIA_DATA)
nb.step("Load both corpora", "The ministry of Agriculture's films (1930s) and the ministries of Équipement's (1974-2000).")
nb.code('''
films = pd.concat([load("films-agriculture").assign(corpus="Agriculture"), load("films-equipement").assign(corpus="Équipement")])
films.groupby("corpus").size()
''')
nb.step("Their dates", "The Agriculture films' descriptions have no dates: their years are in the titles of the series, when at all.")
nb.code('''
films["year"] = films["years"].map(lambda y: y[0] if isinstance(y, list) and y else None)
films.groupby("corpus")["year"].describe()[["count", "min", "max"]]
''')
nb.step("Their frequent words")
nb.code('''
STOP = {"partie", "blanc", "colore", "copie", "image", "conseiller", "conseillers", "autres", "france"}
for corpus, sub in films.groupby("corpus"):
    words = collections.Counter(w for t in sub["title"].map(fold) for w in re.findall(r"[a-z]{5,}", t) if w not in STOP)
    print(f"{corpus}: " + ", ".join(w for w, _ in words.most_common(20)))
''')
nb.step("Save the result in your Arvest", "The films' dates, as a chart, become a document of your Arvest (with their counts in its Data).")
nb.code("ar = connect()\n" + chart(
    'films.dropna(subset=["year"]).pivot_table(index="year", columns="corpus", values="title", aggfunc="count").fillna(0).plot.bar(ax=ax, stacked=True, width=0.9); ax.set_ylabel("films")',
    "The ministries' films by year",
    'f"{len(films)} films of the ministries of Agriculture and Équipement, by year where their descriptions give one."',
    '{k: int(v) for k, v in films.groupby("corpus").size().items()}'))
nb.md(f"""
## With the films' files

When the Archives nationales provide a film: upload it to your Arvest documents, then [cut it into shots]({site_nb("video-shot-decomposition")}), [transcribe its commentary]({site_nb("speech-recognition")}) or [group its frames]({site_nb("video-frames-clustering")}).
""")
cleanup_step(nb)

# ================================================================== FSA

nb = notebook(id="fsa-colour-palettes", section="fsa", collection="fsa", corpus="fsa-color",
    title="FSA colour photographs: palettes by year and place",
    lead="The FSA and OWI's colour transparencies (1939-1944) are among the first documentary colour photographs of the United States. Measure each one's palette, then compare palettes by year and by state.",
    schema="palette", task="Measure", media="Images", level="Beginner", minutes=15,
    needs="Nothing to start (the images are free to use); an Arvest account for the last step",
    steps=["Load the corpus", "Download the images (gently)", "Measure each palette", "Compare by year and by state", "Add them to your Arvest, with their palettes"])
setup(nb, pips=['need(("sklearn", "scikit-learn"), ("matplotlib", "matplotlib"))'], imports=f'''
import pandas as pd, numpy as np, matplotlib.pyplot as plt
from PIL import Image
from sklearn.cluster import KMeans
DATA = os.environ.get("LOCAL_DATA") or "{RAW}/data/collections/fsa/"
''' + PICTORIA_WRITE)
nb.step("Load the corpus", "The colour photographs saved on Arvest Learn so far, with title, date, place and photographer.")
nb.code('''
records = requests.get(DATA + "corpus/fsa-color.json", timeout=60).json()["records"] if DATA.startswith("http") else json.load(open(DATA + "corpus/fsa-color.json"))["records"]
fsa = pd.DataFrame(records).rename(columns={"t": "title", "d": "date", "y": "years", "p": "place", "h": "photographer", "tn": "image", "u": "page"})
fsa["year"] = fsa["years"].map(lambda y: y[0] if isinstance(y, list) else None)
fsa["state"] = fsa["place"].map(lambda p: p[0] if isinstance(p, list) and p else "")
fsa[["title", "date", "state", "photographer"]].head()
''')
nb.step("Download the images", "640-pixel copies from the Library of Congress, one at a time with a pause (its servers ask for at most 150 a minute).")
nb.code('''
N = 60
paths, rows = [], []   # each image's file, and its row in the table (a failed download is skipped)
for i, url in tqdm(list(fsa["image"][:N].items()), desc="Downloading"):
    try:
        paths.append(download(url))
        rows.append(i)
    except arvestapi.NotDownloadable as e:
        print("⏭️", e)
    time.sleep(0.5)
measured = fsa.loc[rows]
''')
nb.step("Measure each palette", "K-means on each image's pixels: its `K` main colours and their shares.")
nb.code('''
K = 5
def palette(path, k=K):
    px = np.asarray(Image.open(path).convert("RGB").resize((120, 120))).reshape(-1, 3)
    km = KMeans(n_clusters=k, n_init=3, random_state=0).fit(px)
    shares = np.bincount(km.labels_, minlength=k) / len(px)
    order = np.argsort(-shares)
    return km.cluster_centers_[order].astype(int), shares[order]

palettes = [palette(p) for p in tqdm(paths, desc="Palettes")]

fig, axes = plt.subplots(6, 2, figsize=(10, 9))
for ax_img, ax_pal, path, (colours, shares) in zip(axes[:, 0], axes[:, 1], paths, palettes):
    ax_img.imshow(Image.open(path)); ax_img.axis("off")
    ax_pal.barh([0], shares, left=np.concatenate([[0], np.cumsum(shares)[:-1]]), color=colours / 255); ax_pal.axis("off")
plt.show()
''')
nb.step("By year and by state", "The average share of warm colours (red over blue) per year and per state.")
nb.code('''
def warmth(colours, shares):
    return float(np.sum(shares * (colours[:, 0] - colours[:, 2])) / 255)
sub = measured.copy()
sub["warmth"] = [warmth(c, s) for c, s in palettes]
print(sub.groupby("year")["warmth"].mean().round(2).to_string(), "\\n")
print(sub.groupby("state")["warmth"].agg(["mean", "count"]).sort_values("count", ascending=False).head(10).round(2))
''')
nb.md("""
## Back in Arvest

The measured photographs become documents of your Arvest, as Arvest Learn's collection page adds them (folder *FSA-OWI/Colour photographs (1939–1944)*, with their description, their Library of Congress page and credit). Those you already added are not added twice. Each gets its palette in its **Data**: its main colours (as codes), their warmth, its year and state, which Arvest's Documents page can filter, sort and plot (graph view: warmth by year). Set `ADD_MISSING = False` to update only the photographs already in your Arvest.
""")
nb.code(f'''
ADD_MISSING = True
FOLDER = "FSA-OWI/Colour photographs (1939–1944)"

ar = connect()
docs = add_from_learn(ar, "fsa", "fsa-color", records=[records[i] for i in rows], add=ADD_MISSING, mark=MARK)

updated = 0
for (_, r), (colours, shares) in zip(measured.iterrows(), palettes):
    doc = docs.get(r["page"])
    if doc is None:
        continue
    data = {{"palette": ["#%02x%02x%02x" % tuple(c) for c in colours], "warmth": round(warmth(colours, shares), 3),
            "year": int(r["year"]) if r["year"] == r["year"] and r["year"] else None, "state": r["state"] or None}}
    if doc.set_data({{k: v for k, v in data.items() if v is not None}}):
        updated += 1
print(f"👍 {{updated}} photographs with their palette in your Arvest: Documents › {{FOLDER}}")
''')
cleanup_step(nb)

# ================================================================== write

SECTIONS = {
    "arvest": {"title": "Arvest basics", "about": "Connect, add content, build manifests: the steps every other notebook relies on."},
    "workflows": {"title": "Workflows", "about": "Machine-learning methods on your own documents, with their results back in Arvest as interactive documents."},
    "pictoria": {"title": "PictorIA exercises", "about": "One notebook per corpus of the PictorIA hackathon and per challenge (Archives nationales)."},
    "fsa": {"title": "FSA / OWI exercises", "about": "On the Library of Congress's FSA/OWI photographs, free to use."},
}


def main():
    entries = []
    for nb in NB:
        path = ROOT / nb.path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(nb.json(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        entries.append(nb.entry())
    missing = set(SECTIONS) - set(notebooks_fr.SECTIONS)
    if missing:
        sys.exit(f"No French for the sections {sorted(missing)} in tools/notebooks_fr.py")
    sections = {k: {**v, "fr": notebooks_fr.SECTIONS[k]} for k, v in SECTIONS.items()}
    (OUT / "catalogue.json").write_text(json.dumps({"sections": sections, "notebooks": entries}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(entries)} notebooks")


if __name__ == "__main__":
    sys.exit(main())
