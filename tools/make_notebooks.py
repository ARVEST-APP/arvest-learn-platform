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
WORKSPACE = "https://workspace.arvest.app/playground/documents"


def dedent(s):
    return textwrap.dedent(s).strip("\n")


class Notebook:
    def __init__(self, id, section, title, lead, schema, task, media, level, minutes, needs, steps,
                 collection=None, corpus=None, uses_arvest=True):
        self.id, self.section, self.title, self.lead, self.schema = id, section, title, lead, schema
        self.task, self.media, self.level, self.minutes, self.needs, self.steps = task, media, level, minutes, needs, steps
        self.collection, self.corpus, self.uses_arvest = collection, corpus, uses_arvest
        self.cells = []
        self.path = f"notebooks/{section}/{id}.ipynb"
        self._n = 0
        self.header()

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
        steps = "\n".join(f"{n}. {s}" for n, s in enumerate(self.steps, 1))
        self.md(f"""
<img src="{SITE}/notebooks/schemas/{self.schema}.svg" width="100%" alt="">

# {self.title}

{self.lead}

| | |
|---|---|
""" + "\n".join(f"| **{k}** | {v} |" for k, v in rows) + f"""

**What you will do**

{steps}

<sub>Part of [Arvest Learn]({SITE}/notebooks.html). Run the cells in order, top to bottom (▶ or Shift + Enter). <a href="{COLAB}/{self.path}">Open in Colab</a></sub>
""")

    def json(self):
        return {"cells": self.cells, "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"}, "colab": {"provenance": [], "toc_visible": True}},
            "nbformat": 4, "nbformat_minor": 5}

    def entry(self):
        return {"id": self.id, "section": self.section, "title": self.title, "about": self.lead.split("\n")[0],
                "schema": f"notebooks/schemas/{self.schema}.svg", "task": self.task, "media": self.media,
                "level": self.level, "minutes": self.minutes, "needs": self.needs, "steps": self.steps,
                "collection": self.collection, "corpus": self.corpus, "path": self.path,
                "colab": f"{COLAB}/{self.path}", "github": f"https://github.com/{REPO}/blob/main/{self.path}",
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

def helpers(tag):
    """The Arvest helpers every notebook that talks to Arvest defines in its setup."""
    return dedent(f'''
    # ---- Arvest helpers (the same in every Arvest Learn notebook) ----
    import os, re, json, getpass, time, requests
    import arvestapi
    from tqdm.auto import tqdm

    # The online Arvest. (To try a notebook against another Arvest, set these in the environment.)
    ARVEST = {{
        "api": os.environ.get("ARVEST_API", "https://api.arvest.app"),
        "resources": os.environ.get("ARVEST_RESOURCES", "https://resource.arvest.app"),
        "workspace": os.environ.get("ARVEST_WORKSPACE", "https://workspace.arvest.app"),
    }}
    NOTEBOOK_TAG = "arvest-learn:{tag}"   # marks what this notebook makes, for its clean-up step

    def connect():
        """Logs in to Arvest: your email, then your password (typed hidden, kept only while the notebook runs)."""
        email = os.environ.get("ARVEST_EMAIL") or input("Arvest email: ").strip()
        password = os.environ.get("ARVEST_PASSWORD") or getpass.getpass("Arvest password: ")
        ar = arvestapi.Arvest(email, password, arvest_prefix=ARVEST["api"])
        if not getattr(ar, "profile", None):
            raise SystemExit("Arvest did not accept this email and password: run the cell again.")
        print(f"👍 Connected to Arvest as {{ar.profile.name}}")
        return ar

    def _here(item):
        item._arvest_resource_prefix = ARVEST["resources"]
        item._arvest_workspace_prefix = ARVEST["workspace"]
        return item

    def folder_of(item):
        """The item's folder in your Arvest documents ("PictorIA/Plans cadastraux…"), or ""."""
        return ((getattr(item, "metadata", None) or {{}}).get("folder") or "") if isinstance(getattr(item, "metadata", None), dict) else ""

    def my_manifests(ar, folder=None):
        """Your documents (IIIF manifests); with `folder`, only those in it or in its subfolders."""
        items = [_here(m) for m in ar.get_manifests()]
        return [m for m in items if folder_of(m).startswith(folder)] if folder else items

    def my_media(ar):
        """Your media (images, videos, sounds uploaded or linked)."""
        return [_here(m) for m in ar.get_medias()]

    def choose(items, label=lambda x: x.title, what="documents", answer=None):
        """Numbers the items and asks which to use: "1,3,5-8", "all", or words of their titles."""
        if not items:
            print(f"No {{what}} found.")
            return []
        for n, it in enumerate(items, 1):
            print(f"{{n:>4}}  {{label(it)}}")
        if answer is None:
            answer = input(f"\\nWhich {{what}}? (1,3,5-8 · all · or words of a title) ").strip()
        if answer.lower() in ("", "all", "*"):
            picked = list(items)
        elif re.fullmatch(r"[\\d,\\s-]+", answer):
            chosen = set()
            for part in answer.split(","):
                a, _, b = part.strip().partition("-")
                if a:
                    chosen.update(range(int(a), int(b or a) + 1))
            picked = [items[i - 1] for i in sorted(chosen) if 0 < i <= len(items)]
        else:
            words = answer.lower().split()
            picked = [it for it in items if all(w in label(it).lower() for w in words)]
        print(f"\\n✔ {{len(picked)}} {{what}} chosen")
        return picked

    def upload_manifest(ar, path):
        """Uploads a manifest file to your documents; Arvest then gives it its own address (its id)."""
        manifest = ar.add_manifest(path=path)
        if manifest is None:
            raise RuntimeError(f"Arvest did not take {{path}}")
        _here(manifest).update_id(manifest.get_full_url())
        return manifest

    def tag(item, title=None, description=None):
        """Titles what this notebook made and marks it, so the clean-up step finds it again."""
        if title:
            item.update_title(title[:250])
        if description:
            item.update_description(description[:250])
        meta = item.get_metadata() or {{}}
        meta["identifier"], meta["creator"] = NOTEBOOK_TAG, "Arvest Learn notebook"
        item.update_metadata(meta)
        return _here(item)

    def clean_up(ar, really=False):
        """Lists what this notebook made in your Arvest; with really=True, removes it."""
        mine = [m for m in my_manifests(ar) + my_media(ar) if (m.get_metadata() or {{}}).get("identifier") == NOTEBOOK_TAG]
        for m in mine:
            print(" ·", m.title)
        if really:
            for m in mine:
                m.remove()
        print(f"{{len(mine)}} items {{'removed' if really else 'made by this notebook (set REMOVE = True to remove them)'}}")

    # Sites that ask programs not to download from them: their files are uploaded by hand instead.
    NO_ROBOTS = ("siv.archives-nationales.culture.gouv.fr",)

    def download(url, folder="_downloads", name=None):
        """Downloads a file once (later calls reuse it); returns its path."""
        if any(host in url for host in NO_ROBOTS):
            raise ValueError(f"{{url}}: this site asks programs not to download from it. Save the file by hand and upload it.")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, name or (re.sub(r"[^\\w.-]", "_", url.split("?")[0].split("#")[0].rstrip("/").split("/")[-1]) or "file"))
        if not os.path.exists(path):
            with requests.get(url, stream=True, timeout=120, headers={{"User-Agent": "Arvest Learn notebook"}}) as r:
                r.raise_for_status()
                with open(path, "wb") as f:
                    for chunk in r.iter_content(1 << 16):
                        f.write(chunk)
        return path

    def slugify(s):
        return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")[:80] or "item"

    def painted(manifest_json):
        """What the first canvas shows: its media's {{"id", "type", "format", "width", "height", "duration"}}."""
        try:
            return manifest_json["items"][0]["items"][0]["items"][0]["body"]
        except (KeyError, IndexError, TypeError):
            return {{}}
    ''')


# What a notebook needs: need() installs only what is missing, into the notebook's own Python
# (Colab, or a local environment: tools/setup_notebooks_env.sh).
NEED = '''
import importlib.util, subprocess, sys
def need(*packages):
    """Installs the packages (module, pip name) this Python does not have yet."""
    missing = [spec for module, spec in packages if importlib.util.find_spec(module) is None]
    if missing:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", *missing], check=True)
'''
PIP_ARVEST = 'need(("arvestapi", "git+https://github.com/ARVEST-APP/arvest-api.git"), ("tqdm", "tqdm"), ("requests", "requests"))'
PIP_PREZI = 'need(("iiif_prezi3", "iiif-prezi3"), ("PIL", "pillow"))'

# IIIF manifests as plain dictionaries: what Arvest reads, with nothing else to install.
MANIFESTS = '''
# ---- IIIF manifests, as plain dictionaries ----
import mimetypes
PLACEHOLDER = "https://placeholder.org"   # Arvest gives a manifest its real address when it is uploaded (upload_manifest)

def file_info(path):
    """A media file's IIIF type, format, size (and a video's duration)."""
    mime = mimetypes.guess_type(path)[0] or ""
    if mime.startswith("image"):
        from PIL import Image
        with Image.open(path) as im:
            return {"type": "Image", "format": mime, "width": im.width, "height": im.height}
    if mime.startswith("video"):
        import cv2
        cap = cv2.VideoCapture(path)
        fps = cap.get(cv2.CAP_PROP_FPS) or 25
        info = {"type": "Video", "format": mime, "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)), "duration": round(cap.get(cv2.CAP_PROP_FRAME_COUNT) / fps, 3)}
        cap.release()
        return info
    raise ValueError(f"{path}: not an image or a video")

def manifest_for(media_item, path, label=None):
    """A manifest showing one of your Arvest media (`path`: the file, downloaded or uploaded, to measure it)."""
    label = label or media_item.title
    info = file_info(path)
    canvas_id = f"{PLACEHOLDER}/canvas/1"
    canvas = {"id": canvas_id, "type": "Canvas", "label": {"none": [label]},
              **{k: info[k] for k in ("width", "height", "duration") if k in info},
              "items": [{"id": f"{canvas_id}/page/1", "type": "AnnotationPage", "items": [{
                  "id": f"{canvas_id}/page/1/1", "type": "Annotation", "motivation": "painting", "target": canvas_id,
                  "body": {"id": media_item.get_full_url(), **info}}]}]}
    manifest = {"@context": "http://iiif.io/api/presentation/3/context.json", "id": f"{PLACEHOLDER}/manifest.json",
                "type": "Manifest", "label": {"none": [label]}, "items": [canvas]}
    if getattr(media_item, "thumbnail_url", None):
        manifest["thumbnail"] = canvas["thumbnail"] = [{"id": media_item.thumbnail_url, "type": "Image", "format": "image/webp"}]
    return manifest

def annotate(manifest, html, xywh=None, t=None, link=None, motivation="commenting"):
    """Adds a text annotation to the first canvas: on a region (xywh: {"x","y","w","h"}), a moment
    (t: (start, end) in seconds), or both. `link`: a document's address; in Arvest, the annotation opens it."""
    canvas = manifest["items"][0]
    page = canvas.setdefault("annotations", [{"id": f"{canvas['id']}/annotations/1", "type": "AnnotationPage", "items": []}])[0]
    n = len(page["items"]) + 1
    where = ([f"xywh={xywh['x']},{xywh['y']},{xywh['w']},{xywh['h']}"] if xywh else []) + ([f"t={t[0]},{t[1]}"] if t else [])
    page["items"].append({
        "id": f"{canvas['id']}/annotation/{n}" + (f"#{link}" if link else ""),   # Arvest's convention for a linked document
        "type": "Annotation", "motivation": motivation,
        "target": canvas["id"] + ("#" + "&".join(where) if where else ""),
        "body": {"type": "TextualBody", "format": "text/html", "value": html}})
    return manifest

def save_manifest(manifest, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    return path
'''


def setup(nb, pips=(), imports="", note=""):
    nb.md(f"## Setup\n\nRun this cell first: it installs what the notebook needs and defines a few helpers (its code is folded: double-click it to see it). {note}".strip())
    lines = ['print("Installing what is missing…")', dedent(NEED), PIP_ARVEST if nb.uses_arvest else "", *pips, "", helpers(nb.id) if nb.uses_arvest else "", dedent(imports), 'print("👍 Ready")']
    nb.code("\n".join(l for l in lines if l is not None), title="⚙️ Setup: run me first")


def connect_step(nb, text=""):
    nb.step("Connect to Arvest", text or "Your Arvest account on arvest.app: the cell asks for your email, then your password (hidden). Nothing is saved in the notebook.")
    nb.code("ar = connect()")


def cleanup_step(nb, also_local="_downloads"):
    nb.md(f"""
## Clean up

What this notebook made in your Arvest is marked, so it can be found again: the cell lists it, and removes it when you set `REMOVE = True`. ⚠️ There is no going back.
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
    lead="Log in to your Arvest account from Python, list your documents and media, see the folders you keep them in, and read a document's IIIF manifest: the first steps of every other notebook.",
    schema="account", task="Get started", media="Any", level="Beginner", minutes=10,
    needs="An Arvest account ([arvest.app](https://arvest.app))",
    steps=["Connect to Arvest", "List your documents and their folders", "List your media", "Read a document's manifest", "Open it in Arvest"])
setup(nb, imports="import collections")
connect_step(nb)
nb.step("Your documents and their folders", """
A *document* in Arvest is a IIIF manifest: a small JSON file that brings together media (images, a video, a sound), their metadata and annotations. Here are yours, counted by folder (documents added from Arvest Learn go into a folder per corpus).
""")
nb.code('''
docs = my_manifests(ar)
print(f"{len(docs)} documents\\n")
by_folder = collections.Counter(folder_of(d) or "(no folder)" for d in docs)
for folder, n in sorted(by_folder.items()):
    print(f"{n:>5}  {folder}")
''')
nb.step("Your media", "Media are the files themselves (uploaded, or linked from the web), from which documents are made.")
nb.code('''
media = my_media(ar)
print(f"{len(media)} media")
for m in media[:20]:
    print(" ·", m.title, "→", m.get_full_url())
''')
nb.step("Read a document", "Choose one: the cell prints its title, its metadata and what its first page shows. `get_content()` returns the manifest as a Python dict.")
nb.code('''
doc = choose(docs, what="document")[0]
content = doc.get_content()
print("\\nTitle:", content.get("label"))
for entry in content.get("metadata", []):
    label = next(iter(entry["label"].values()))[0]
    value = next(iter(entry["value"].values()))[0]
    print(f"  {label}: {value[:120]}")
print("\\nIts first page shows:", painted(content).get("id"))
''')
nb.step("Open it in Arvest", "Each document has a direct address for viewing; your documents are all in your workspace.")
nb.code(f'''
print("This document:", doc.get_preview_url())
print("Your documents:", "{WORKSPACE}")
''')
next_md(nb, [("Upload media from your computer", site_nb("upload-media")), ("Link to online media", site_nb("link-online-media"))])

# ------------------------------------------------------------------
nb = notebook(id="upload-media", section="arvest", title="Upload media from your computer",
    lead="Send a batch of image files to your Arvest media, give each a title and a description, and set their metadata.",
    schema="upload", task="Add content", media="Images", level="Beginner", minutes=10,
    needs="An Arvest account, a few image files",
    steps=["Choose the files to upload", "Connect to Arvest", "Upload them", "Set their metadata"])
setup(nb)
nb.step("Choose your files", "The cell opens a file picker: choose images (JPEG, PNG, WebP) from your computer. They are copied into this session, in `my_files/`.")
nb.code('''
FOLDER = "my_files"
os.makedirs(FOLDER, exist_ok=True)
try:
    from google.colab import files
    for name, data in files.upload().items():
        open(os.path.join(FOLDER, name), "wb").write(data)
except ImportError:
    print(f"Not in Colab: put your files in {FOLDER}/")

ACCEPTED = (".jpg", ".jpeg", ".png", ".webp")
paths = sorted(os.path.join(FOLDER, f) for f in os.listdir(FOLDER) if f.lower().endswith(ACCEPTED))
print(f"🔍 {len(paths)} images ready to upload")
''')
connect_step(nb)
nb.step("Upload them", "`add_media(path=…)` sends a file to your Arvest media and returns it; `tag()` gives it a title and description, and marks it as made by this notebook.")
nb.code('''
uploaded = []
for path in tqdm(paths, desc="Uploading"):
    media_item = ar.add_media(path=path)
    tag(media_item, title=os.path.basename(path), description="Uploaded from a notebook (Arvest Learn).")
    uploaded.append(media_item)

print(f"👏 {len(uploaded)} media in Arvest:")
for m in uploaded:
    print(" ·", m.get_full_url())
''')
nb.step("Set their metadata", """
Media have metadata fields (Dublin Core: creator, date, subject, rights…). `get_metadata()` returns them as a dict, `update_metadata()` saves it. Change the values below to yours.
""")
nb.code('''
for media_item in tqdm(uploaded, desc="Metadata"):
    meta = media_item.get_metadata()
    meta["subject"] = "workshop"
    meta["rights"] = "© the photographer"
    media_item.update_metadata(meta)
print(f"👍 Done: see them in your media, {ARVEST['workspace']}")
''')
cleanup_step(nb, "my_files")
next_md(nb, [("Create a IIIF manifest from your images", site_nb("create-image-manifest"))])

# ------------------------------------------------------------------
nb = notebook(id="link-online-media", section="arvest", title="Link to media that are online",
    lead="Add images, videos (YouTube, PeerTube) and sounds that are already on the web to your Arvest media, without downloading them.",
    schema="link-media", task="Add content", media="Images · Video", level="Beginner", minutes=5,
    needs="An Arvest account, addresses of online media you may use",
    steps=["List the addresses", "Connect to Arvest", "Link them", "Set their metadata"])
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
nb.step("Link them", "`add_media(path=<address>)` with an address instead of a file links the media: Arvest keeps the address and makes a thumbnail.")
nb.code('''
linked = []
for url in tqdm(ONLINE_MEDIA, desc="Linking"):
    media_item = ar.add_media(path=url)
    tag(media_item, title=url.split("/")[-1], description=f"Linked from {url}")
    linked.append(media_item)
print(f"👏 {len(linked)} media linked")
''')
nb.step("Set their metadata", "As for uploaded media: here, the source.")
nb.code('''
for media_item, url in zip(linked, ONLINE_MEDIA):
    meta = media_item.get_metadata()
    meta["source"] = url
    meta["rights"] = "Library of Congress: no known restrictions on publication"
    media_item.update_metadata(meta)
print("👍 Done")
''')
cleanup_step(nb)
next_md(nb, [("Link to online IIIF manifests", site_nb("link-online-manifests"))])

# ------------------------------------------------------------------
nb = notebook(id="link-online-manifests", section="arvest", title="Add IIIF manifests from libraries and museums",
    lead="Many libraries, archives and museums publish their documents as IIIF manifests. Add some to your Arvest documents, then organise them with metadata.",
    schema="link-manifest", task="Add content", media="IIIF manifests", level="Beginner", minutes=5,
    needs="An Arvest account, addresses of IIIF manifests",
    steps=["List the manifests", "Connect to Arvest", "Add them", "Set their metadata"])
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
nb.step("Add them", "`add_manifest(path=<address>)` links a manifest: it stays where it is published, and opens in Arvest.")
nb.code('''
added = []
for url in tqdm(ONLINE_MANIFESTS, desc="Adding"):
    manifest = ar.add_manifest(path=url)
    label = (requests.get(url, timeout=60).json().get("label") or url)
    label = next(iter(label.values()))[0] if isinstance(label, dict) else (label[0] if isinstance(label, list) else label)
    tag(manifest, title=str(label), description=f"Linked from {url}")
    added.append(manifest)
print(f"👏 {len(added)} manifests added")
for m in added:
    print(" ·", m.title, "→", m.get_preview_url())
''')
nb.step("Set their metadata", "This is the Arvest item's metadata (to find and sort your documents), not the manifest's own, which stays as its library made it.")
nb.code('''
for manifest in added:
    meta = manifest.get_metadata()
    meta["subject"] = "manuscripts"
    manifest.update_metadata(meta)
print("👍 Done")
''')
cleanup_step(nb)
next_md(nb, [("Draw a network from your documents", site_nb("network-from-metadata"))])

# ------------------------------------------------------------------
nb = notebook(id="create-image-manifest", section="arvest", title="Create a IIIF manifest from an image",
    lead="Build a IIIF manifest step by step around images of your Arvest media, with the iiif-prezi3 package, then upload it and open it in Arvest. At the end, the one-line version.",
    schema="manifest", task="Add content", media="Images · IIIF manifests", level="Intermediate", minutes=20,
    needs="An Arvest account with a few images in its media",
    steps=["Connect and choose images", "Read their size", "Build the manifest: canvas, annotation page, painting annotation, thumbnail", "Upload and open it", "The quick version"])
setup(nb, pips=[PIP_PREZI], imports=MANIFESTS + '''
import iiif_prezi3, shutil
from PIL import Image
mimetypes.add_type("image/webp", ".webp")
''')
connect_step(nb)
nb.step("Choose images", "Your image media: choose a few (their numbers, or words of their titles).")
nb.code('''
images = [m for m in my_media(ar) if (mimetypes.guess_type(m.get_full_url())[0] or "").startswith("image")]
chosen = choose(images, what="images")
''')
nb.step("Read their size", "A IIIF canvas needs the image's width and height: the cell downloads each image into this session to measure it.")
nb.code('''
info = {}
for m in tqdm(chosen, desc="Measuring"):
    path = download(m.get_full_url())
    with Image.open(path) as im:
        info[m.id] = {"width": im.width, "height": im.height, "url": m.get_full_url(),
                      "format": mimetypes.guess_type(path)[0] or "image/jpeg"}
info
''')
nb.step("Build the manifests", """
A manifest holds **canvases** (pages); a canvas holds an **annotation page**, whose **painting annotation** puts the image on it:

```
Manifest ─ Canvas ─ AnnotationPage ─ Annotation (motivation: painting) ─ body: the image
```

The addresses (`id`) are placeholders: once the manifest is uploaded, `upload_manifest()` gives it its real address in Arvest.
""")
nb.code('''
manifests = {}
for m in chosen:
    i = info[m.id]
    manifest = iiif_prezi3.Manifest(id=f"https://placeholder.org/{slugify(m.title)}.json", label={"en": [m.title]})
    canvas = iiif_prezi3.Canvas(id="https://placeholder.org/canvas/1", label={"en": [m.title]}, width=i["width"], height=i["height"])
    page = iiif_prezi3.AnnotationPage(id="https://placeholder.org/canvas/1/page/1")
    page.items.append(iiif_prezi3.Annotation(
        id="https://placeholder.org/canvas/1/page/1/1", motivation="painting",
        target="https://placeholder.org/canvas/1",
        body={"id": i["url"], "type": "Image", "format": i["format"], "width": i["width"], "height": i["height"]}))
    canvas.items.append(page)
    manifest.items.append(canvas)
    if m.thumbnail_url:
        manifest.thumbnail = [{"id": m.thumbnail_url, "type": "Image", "format": "image/webp"}]
    manifests[m.id] = manifest
print(manifests[chosen[0].id].json(indent=2)[:1500])
''')
nb.step("Upload and open them", "Each manifest is saved as a JSON file, then `upload_manifest()` (in the Setup cell) sends it with `add_manifest(path=<file>)` and gives it its address with `update_id()`.")
nb.code('''
os.makedirs("_downloads", exist_ok=True)
made = []
for m in tqdm(chosen, desc="Uploading"):
    path = os.path.join("_downloads", f"{slugify(m.title)}-manifest.json")
    with open(path, "w") as f:
        f.write(manifests[m.id].json(indent=2))
    added = upload_manifest(ar, path)
    tag(added, title=f"{m.title} (manifest)", description="Made step by step in a notebook (Arvest Learn).")
    if m.thumbnail_url:
        added.update_thumbnail_url(m.thumbnail_url)
    made.append(added)
for added in made:
    print(" ·", added.get_preview_url())
''')
nb.step("The quick version", "The notebook's own `manifest_for()` (in the Setup cell) does all of the above in one call, with plain Python dictionaries.")
nb.code('''
for m in tqdm(chosen, desc="Quick version"):
    manifest = manifest_for(m, download(m.get_full_url()))
    path = save_manifest(manifest, os.path.join("_downloads", f"{slugify(m.title)}-quick.json"))
    added = tag(upload_manifest(ar, path), title=f"{m.title} (quick manifest)")
    print(" ·", added.get_preview_url())
''')
cleanup_step(nb)
next_md(nb, [("Lay images out by similarity", site_nb("image-embeddings-projection"))])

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

nb = notebook(id="image-embeddings-projection", section="workflows", title="Lay out a collection of images by likeness",
    lead="Turn each image into a vector with a vision model (embeddings), project them on a plane where similar images sit together, and make it an interactive document in Arvest, where each image links to its own.",
    schema="embeddings", task="Compare & group", media="Images", level="Intermediate", minutes=25,
    needs="An Arvest account; images in your Arvest documents, or the example (FSA colour photographs)",
    steps=["Choose the images", "Compute their embeddings", "Project them in 2D, and group them", "Draw the map", "Make it a document in Arvest"])
setup(nb, pips=[PIP_DVT], imports=MANIFESTS + '''
import numpy as np, matplotlib.pyplot as plt, cv2
import dvt
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.manifold import TSNE
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
''' + PROJECTION)
connect_step(nb)
nb.step("Choose the images", f"""
**Either** documents of your Arvest (for instance a folder you filled from Arvest Learn: their first image is used), **or** the example: 60 FSA colour photographs of the Library of Congress, free to use. Set `USE_EXAMPLE`.

Images from the Archives nationales cannot be downloaded by a program (their site asks so): for those, see the PictorIA notebooks.
""")
nb.code(f'''
USE_EXAMPLE = True

if USE_EXAMPLE:
    records = requests.get("{RAW}/data/collections/fsa/corpus/fsa-color.json", timeout=60).json()["records"][:60]
    corpus = [{{"title": r["t"], "image": r["tn"], "manifest": None}} for r in records]
else:
    docs = choose(my_manifests(ar), label=lambda d: f"{{folder_of(d)}} · {{d.title}}")
    corpus = [{{"title": d.title, "image": painted(d.get_content()).get("id"), "manifest": d.get_full_url()}} for d in docs]
    corpus = [c for c in corpus if c["image"] and not any(h in c["image"] for h in NO_ROBOTS)]

paths = []
for c in tqdm(corpus, desc="Downloading"):
    paths.append(download(c["image"]))
    time.sleep(0.4)   # gently: one image at a time
print(f"🖼️ {{len(paths)}} images")
''')
nb.step("Compute their embeddings", "The Distant Viewing Toolkit's `AnnoEmbed` gives each image a vector (its model is downloaded the first time). They are saved in `embeddings.npy`, not to compute them twice.")
nb.code('''
embedder = dvt.AnnoEmbed()
vectors = []
for path in tqdm(paths, desc="Embedding"):
    img = cv2.cvtColor(cv2.imread(path), cv2.COLOR_BGR2RGB)
    vectors.append(embedder.run(img)["embedding"])
vectors = np.vstack(vectors)
np.save("embeddings.npy", vectors)
vectors.shape
''')
nb.step("Project them, and group them", """
Hundreds of dimensions become two: standardise, reduce (`tsne` keeps neighbours together, `pca` keeps the broad directions), then scale to 0-1. K-means then makes `GROUPS` groups.
""")
nb.code('''
METHOD = "tsne"   # or "pca"
GROUPS = 4

standardized = StandardScaler().fit_transform(vectors)
if METHOD == "tsne":
    reduced = TSNE(n_components=2, perplexity=min(30, len(vectors) - 1), learning_rate=200, max_iter=3000, random_state=0).fit_transform(standardized)
else:
    reduced = PCA(n_components=2).fit_transform(standardized)
points = MinMaxScaler((0, 1)).fit_transform(reduced)
groups = KMeans(n_clusters=GROUPS, random_state=0, n_init="auto").fit_predict(points)

plt.figure(figsize=(6, 6))
plt.scatter(points[:, 0], points[:, 1], c=groups, cmap="tab10")
plt.gca().invert_yaxis(); plt.axis("off"); plt.show()
''')
nb.step("Draw the map", "Each image is placed at its point, on a large image (5000 × 5000).")
nb.code('''
picture, boxes = projection_image(points, paths)
picture.save("projection.jpg", quality=88)
picture.resize((800, 800))
''')
nb.step("Make it a document in Arvest", """
The map goes to your media; a manifest is made around it, with an annotation on each image. When an image is one of your documents, its annotation links to it: in Arvest, a click on the image opens it.
""")
nb.code('''
picture_media = tag(ar.add_media(path="projection.jpg"), title="Projection by likeness", description="Images laid out by their embeddings (Arvest Learn).")
manifest = manifest_for(picture_media, "projection.jpg")
for c, box, g in zip(corpus, boxes, groups):
    annotate(manifest, f"<p><strong>{c['title']}</strong><br>group {g + 1}</p>", xywh=box, link=c["manifest"])
save_manifest(manifest, "projection-manifest.json")
document = tag(upload_manifest(ar, "projection-manifest.json"), title="Projection by likeness")
print("👍 Open it:", document.get_preview_url())
''')
cleanup_step(nb)
next_md(nb, [("Group a video's frames", site_nb("video-frames-clustering")), ("PictorIA: group émigrés' documents that look alike", site_nb("pictoria-emigres-similar"))])

# ------------------------------------------------------------------
VIDEO_CHOICE = '''
def is_video(m):
    url = m.get_full_url() or ""
    return url.lower().endswith((".mp4", ".mov", ".webm", ".m4v", ".mkv")) or "video" in (getattr(m, "media_types", "") or "")

videos = [m for m in my_media(ar) if is_video(m)]
video = choose(videos, what="video")[0]
video_path = download(video.get_full_url())
print("🎞️", video_path)
'''

nb = notebook(id="video-shot-decomposition", section="workflows", title="Cut a video into shots",
    lead="Find where the shots of a video change with a model, then make them timed annotations on the video in Arvest: a table of contents to jump from shot to shot.",
    schema="shots", task="Segment", media="Video", level="Intermediate", minutes=15,
    needs="An Arvest account with a video uploaded to its media (a file, not a YouTube link: YouTube's terms forbid downloading)",
    steps=["Choose a video", "Detect its shots", "Annotate the video with them", "Open it in Arvest"])
setup(nb, pips=[PIP_DVT], imports=MANIFESTS + "import dvt")
connect_step(nb)
nb.step("Choose a video", "Your video media. It is downloaded into this session to be analysed.")
nb.code(VIDEO_CHOICE)
nb.step("Detect its shots", "The Distant Viewing Toolkit's `AnnoShotBreaks` finds the cuts; frames become seconds with the video's frame rate.")
nb.code('''
breaks = dvt.AnnoShotBreaks().run(video_path)
fps = dvt.video_info(video_path)["fps"]
shots = [(start / fps, end / fps) for start, end in zip(breaks["scenes"]["start"], breaks["scenes"]["end"])]
print(f"👍 {len(shots)} shots")
for n, (a, b) in enumerate(shots[:10], 1):
    print(f"  shot {n}: {a:7.2f} – {b:7.2f} s")
''')
nb.step("Annotate the video", "A manifest around the video, with one timed annotation per shot.")
nb.code('''
manifest = manifest_for(video, video_path)
for n, (a, b) in enumerate(shots, 1):
    annotate(manifest, f"<p><strong>Shot {n}</strong><br><em>{a:.2f} – {b:.2f} s</em></p>", t=(round(a, 3), round(b, 3)))
path = save_manifest(manifest, f"_downloads/{slugify(video.title)}-shots.json")
''')
nb.step("Open it in Arvest")
nb.code('''
document = tag(upload_manifest(ar, path), title=f"{video.title} (shots)", description="Shots found by a model (Arvest Learn).")
if video.thumbnail_url:
    document.update_thumbnail_url(video.thumbnail_url)
print("👍 Open it:", document.get_preview_url())
''')
cleanup_step(nb)
next_md(nb, [("Transcribe its speech", site_nb("speech-recognition")), ("Group its frames", site_nb("video-frames-clustering"))])

# ------------------------------------------------------------------
nb = notebook(id="video-frames-clustering", section="workflows", title="Group the frames of videos",
    lead="Take a frame every few seconds from one or more videos, lay them out by likeness and group them: recurring settings, gestures and framings appear across recordings. Each frame links back to its video in Arvest.",
    schema="frames", task="Compare & group", media="Video", level="Advanced", minutes=30,
    needs="An Arvest account with video documents whose video is a file (uploaded to Arvest, or a direct link)",
    steps=["Choose videos", "Take their frames", "Compute embeddings, project, group", "Draw the map", "Make it a document in Arvest"])
setup(nb, pips=[PIP_DVT], imports=MANIFESTS + '''
import numpy as np, matplotlib.pyplot as plt, cv2
import dvt
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.manifold import TSNE
from sklearn.cluster import KMeans
''' + PROJECTION)
connect_step(nb)
nb.step("Choose videos", "Your documents that show a video (several recordings of a same work make a good comparison).")
nb.code('''
docs = [d for d in my_manifests(ar) if painted(d.get_content()).get("type") == "Video"]
chosen = choose(docs, what="video documents")
videos = {}
for d in tqdm(chosen, desc="Downloading"):
    url = painted(d.get_content())["id"]
    videos[d.title] = {"path": download(url), "manifest": d.get_full_url()}
''')
nb.step("Take their frames", "One frame every `EVERY` seconds, saved in `_frames/`.")
nb.code('''
EVERY = 2
os.makedirs("_frames", exist_ok=True)
frames = []
for title, v in videos.items():
    cap = cv2.VideoCapture(v["path"])
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    for f in range(0, total, int(fps * EVERY)):
        cap.set(cv2.CAP_PROP_POS_FRAMES, f)
        ok, frame = cap.read()
        if not ok:
            break
        path = f"_frames/{slugify(title)}-{f:06d}.jpg"
        cv2.imwrite(path, frame)
        frames.append({"path": path, "video": title, "time": f / fps, "manifest": v["manifest"]})
    cap.release()
print(f"🏞️ {len(frames)} frames")
''')
nb.step("Embeddings, projection, groups")
nb.code('''
GROUPS = 6
embedder = dvt.AnnoEmbed()
vectors = np.vstack([embedder.run(cv2.cvtColor(cv2.imread(fr["path"]), cv2.COLOR_BGR2RGB))["embedding"] for fr in tqdm(frames, desc="Embedding")])
reduced = TSNE(n_components=2, perplexity=min(50, len(vectors) - 1), learning_rate=200, max_iter=3000, random_state=0).fit_transform(StandardScaler().fit_transform(vectors))
points = MinMaxScaler((0, 1)).fit_transform(reduced)
groups = KMeans(n_clusters=GROUPS, random_state=0, n_init="auto").fit_predict(points)
plt.figure(figsize=(6, 6)); plt.scatter(points[:, 0], points[:, 1], c=groups, cmap="tab10", s=8)
plt.gca().invert_yaxis(); plt.axis("off"); plt.show()
''')
nb.step("Draw the map")
nb.code('''
picture, boxes = projection_image(points, [fr["path"] for fr in frames], width=6000, height=6000, size=200)
picture.save("frames-projection.jpg", quality=88)
picture.resize((800, 800))
''')
nb.step("Make it a document in Arvest", "Each frame's annotation says its video and time, and links to the video's document.")
nb.code('''
picture_media = tag(ar.add_media(path="frames-projection.jpg"), title="Frames by likeness")
manifest = manifest_for(picture_media, "frames-projection.jpg")
for fr, box, g in zip(frames, boxes, groups):
    annotate(manifest, f"<p><strong>{fr['video']}</strong><br>{fr['time']:.1f} s · group {g + 1}</p>", xywh=box, link=fr["manifest"])
save_manifest(manifest, "frames-manifest.json")
document = tag(upload_manifest(ar, "frames-manifest.json"), title="Frames by likeness")
print("👍 Open it:", document.get_preview_url())
''')
cleanup_step(nb)
next_md(nb, [("Cut a video into shots", site_nb("video-shot-decomposition"))])

# ------------------------------------------------------------------
nb = notebook(id="speech-recognition", section="workflows", title="Transcribe what is said in a video",
    lead="Recognise the words spoken in a video or a sound with Vosk, a speech model that runs in the notebook, and put each word on the video's timeline in Arvest.",
    schema="speech", task="Transcribe", media="Video · Audio", level="Intermediate", minutes=20,
    needs="An Arvest account with a video or a sound uploaded to its media",
    steps=["Choose the model of the language spoken", "Choose a video", "Prepare its sound", "Recognise the words", "Annotate the video with them"])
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
nb.step("Choose a video", "")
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
nb.step("Annotate the video", "One timed annotation per word: in Arvest, they scroll with the video.")
nb.code('''
manifest = manifest_for(video, video_path)
for w in words:
    annotate(manifest, f"<p><strong>{w['word']}</strong><br>confidence {w['conf']:.2f}</p>", t=(round(w["start"], 2), round(w["end"], 2)))
path = save_manifest(manifest, f"_downloads/{slugify(video.title)}-speech.json")
document = tag(upload_manifest(ar, path), title=f"{video.title} (speech)", description="Words recognised by Vosk (Arvest Learn).")
print("👍 Open it:", document.get_preview_url())
''')
cleanup_step(nb)
next_md(nb, [("Cut a video into shots", site_nb("video-shot-decomposition"))])

# ------------------------------------------------------------------
nb = notebook(id="network-from-metadata", section="workflows", title="Draw a network from your documents",
    lead="Link your documents to their folders and to the people, places or subjects in their metadata, draw the network, and make it an interactive document in Arvest where each node opens its document.",
    schema="network", task="Network", media="Metadata", level="Intermediate", minutes=20,
    needs="An Arvest account with documents (for instance a corpus added from Arvest Learn: their manifests carry Lieux, Personnes, Sujets…)",
    steps=["Choose documents", "Build the network: documents, folders, metadata values", "Look at it", "Make it a document in Arvest"])
setup(nb, imports=MANIFESTS + '''
import networkx as nx, matplotlib.pyplot as plt
from PIL import Image, ImageDraw
''')
connect_step(nb)
nb.step("Choose documents", "A folder is a good start (its documents share a corpus).")
nb.code('''
docs = choose(my_manifests(ar), label=lambda d: f"{folder_of(d) or '-'} · {d.title}")
contents = {d.id: d.get_content() for d in tqdm(docs, desc="Reading")}
''')
nb.step("Build the network", """
Nodes: the documents, their folders, and the values of one metadata field of their manifests (`FIELD`: *Lieux*, *Personnes*, *Sujets* for Arvest Learn's corpora). Edges: a document to its folder and to its values; a folder to the folder it is in.
""")
nb.code('''
FIELD = "Lieux"

def field(content, label):
    for e in content.get("metadata", []):
        if label in sum(e.get("label", {}).values(), []):
            return [v.strip() for v in sum(e.get("value", {}).values(), [])[0].split(";") if v.strip()]
    return []

G = nx.Graph()
for d in docs:
    G.add_node(d.id, kind="document", label=d.title, manifest=d.get_full_url())
    folder = folder_of(d)
    if folder:
        G.add_node(folder, kind="folder", label=folder.split("/")[-1])
        G.add_edge(d.id, folder)
        parent = folder.rsplit("/", 1)[0] if "/" in folder else None
        if parent:
            G.add_node(parent, kind="folder", label=parent.split("/")[-1])
            G.add_edge(folder, parent)
    for value in field(contents[d.id], FIELD):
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
nb.step("Make it a document in Arvest", "The network is drawn large; each document's node gets an annotation that opens it.")
nb.code('''
W = H = 4000
xs, ys = zip(*pos.values())
scale = lambda v, lo, hi: 150 + (v - lo) / ((hi - lo) or 1) * (W - 300)
P = {n: (scale(pos[n][0], min(xs), max(xs)), scale(pos[n][1], min(ys), max(ys))) for n in G}
img = Image.new("RGB", (W, H), (251, 250, 247))
draw = ImageDraw.Draw(img)
for a, b in G.edges:
    draw.line([P[a], P[b]], fill=(200, 196, 188), width=4)
boxes = {}
for n in G:
    r = 18 if G.nodes[n]["kind"] == "document" else 34
    x, y = P[n]
    fill = {"document": (173, 216, 230), "folder": (128, 0, 128), "value": (242, 216, 232)}[G.nodes[n]["kind"]]
    draw.ellipse([x - r, y - r, x + r, y + r], fill=fill, outline=(17, 17, 17), width=3)
    if G.nodes[n]["kind"] != "document":
        draw.text((x + r + 6, y - 8), G.nodes[n]["label"][:40], fill=(17, 17, 17))
    boxes[n] = {"x": int(x - r), "y": int(y - r), "w": 2 * r, "h": 2 * r}
img.save("network.png")

picture = tag(ar.add_media(path="network.png"), title="Network of documents")
manifest = manifest_for(picture, "network.png")
for n in G:
    if G.nodes[n]["kind"] == "document":
        annotate(manifest, f"<p><strong>{G.nodes[n]['label']}</strong></p>", xywh=boxes[n], link=G.nodes[n]["manifest"])
save_manifest(manifest, "network-manifest.json")
document = tag(upload_manifest(ar, "network-manifest.json"), title="Network of documents")
print("👍 Open it:", document.get_preview_url())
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
    return df

def fold(s):
    """Lower case, without accents: "Écurie" -> "ecurie"."""
    return "".join(ch for ch in unicodedata.normalize("NFD", str(s).lower()) if unicodedata.category(ch) != "Mn")
'''

PICTORIA_WRITE = '''
def record_id(content):
    """The Archives nationales record a document was made from (its homepage: …/UD/<aid>/<id>)."""
    for page in content.get("homepage", []):
        return page.get("id", "").rstrip("/").split("/")[-1]
    return None

def set_metadata(manifest, label, value):
    """Adds (or replaces) one label/value in the document's IIIF metadata: Arvest shows it beside the document."""
    content = manifest.get_content()
    entries = [e for e in content.get("metadata", []) if label not in sum(e.get("label", {}).values(), [])]
    entries.append({"label": {"fr": [label]}, "value": {"fr": [value]}})
    content["metadata"] = entries
    return manifest.update_content(content) is not None
'''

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
'''

AN_IMAGES_NOTE = """
**The images.** The Archives nationales' site asks programs not to download from it, so this notebook works on images **you** saved: on [Arvest Learn]({site}/collection.html?c=pictoria&corpus={corpus}), open a document, right-click its image › *Save image as…*, keep its file name (e.g. `FRAN_0528_0054_L-medium.jpg`). Twenty or so make a good start.
"""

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


def pictoria_back(nb, folder_word, value_code, label, text=""):
    nb.md(f"""
## Back in Arvest

{dedent(text) or "Add the result to the documents of this corpus that you added to your Arvest from Arvest Learn: it shows in each one's information, beside the document."}
""")
    nb.code(f'''
ar = connect()
docs = [d for d in my_manifests(ar, "PictorIA/") if "{folder_word}" in folder_of(d)]
print(f"{{len(docs)}} documents of this corpus in your Arvest")
done = 0
for d in tqdm(docs, desc="Updating"):
    content = d.get_content()
{textwrap.indent(dedent(value_code), "    ")}
    if value and set_metadata(d, "{label}", value):
        done += 1
print(f"👍 {{done}} documents updated: open them in Arvest, {WORKSPACE}")
''')


# ------------------------------------------------------------------ cadastre
nb = pictoria("cadastre-mentions", "cadastre", title="Plans cadastraux: find the mentions of a closed list",
    lead="The challenge: spot the mentions of a closed list (*fabrique, atelier, usine, boutique, porte cochère, magasin…*) on the plans of Paris (1809-1854). Before reading the plans, see which of these words their descriptions carry, and where.",
    schema="search", task="Search", media="Text (descriptions)", level="Beginner", minutes=10,
    steps=["Load the corpus", "Search the closed list in the descriptions", "See where the mentions are", "List the plans to read on the image", "Add the mentions to your Arvest documents"])
pictoria_setup(nb)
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
pictoria_back(nb, "Plans cadastraux", '''
rid = record_id(content)
hit = cadastre[cadastre["id"] == rid]
value = hit["mentions"].iloc[0] if len(hit) else ""
''', "Mentions (liste fermée)")

# ------------------------------------------------------------------ inventaires
nb = pictoria("iad-people", "iad-1751", title="Inventaires après décès de 1751: the people in the descriptions",
    lead="The challenge: find the terms of the descriptions (*inventaire, prénom, nom, profession, « veuve »…*) on the images, and train a model to read inventories. Here, the first step: the notes list each person involved; turned into a table, they are the words a reader expects on each first page.",
    schema="extract", task="Extract", media="Text (descriptions)", level="Beginner", minutes=15,
    steps=["Load the corpus", "Read the people out of the notes", "Civil status and professions", "The words to look for on each first page", "Add the people to your Arvest documents"])
pictoria_setup(nb)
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
        rows.append({"record": r["id"], "cote": r["cote"], "date": r["date"], "n": int(m.group(1)), **f})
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
print(iad.set_index("id").loc[sample, "title"])
print(expected_words(sample))
''')
pictoria_back(nb, "Inventaires", '''
rid = record_id(content)
sub = people[people["record"] == rid]
value = " ; ".join(f"{p['name']} ({p['civil'] or '?'}{', ' + p['profession'] if p['profession'] else ''})" for _, p in sub.iterrows())
''', "Personnes (notes)")

# ------------------------------------------------------------------ ecclésiastiques
nb = pictoria("ecclesiastiques-fields", "ecclesiastiques", title="Fichier des ecclésiastiques: what the inventory leaves out",
    lead="The challenge: find the fields filled in on the cards (date of birth, the *Renseignements* column) that the inventory leaves out, starting with the diocese of Périgueux. The notes are structured but never give a date of birth: list, for each priest, what is there and what the card has to add.",
    schema="compare", task="Extract", media="Text (descriptions)", level="Beginner", minutes=10,
    steps=["Load the corpus (31 MB)", "Split the notes into fields", "The priests whose notes are thinnest", "Mark the fields to read in your Arvest documents"])
pictoria_setup(nb)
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
pictoria_back(nb, "ecclésiastiques", '''
rid = record_id(content)
hit = perigueux[perigueux["id"] == rid]
value = ("À lire sur la fiche : date de naissance" + ("" if len(hit) and isinstance(hit["Observations"].iloc[0], str) else ", renseignements")) if len(hit) else ""
''', "À compléter (fiche)")

# ------------------------------------------------------------------ photos idf
nb = pictoria("photos-objects", "photos-idf", title="Photographies de la région parisienne: objects from a closed list",
    lead="The challenge: better identify the objects visible in the photographs, from a closed list (*église, bâtiment, route, rivière, affiche, personne…*). A zero-shot model (CLIP) scores each photograph against the list, with no training; the titles, which often name what they show, check it.",
    schema="classify", task="Classify", media="Images", level="Intermediate", minutes=20,
    needs="Photographs saved from Arvest Learn; an Arvest account for the last step",
    steps=["Load the descriptions", "What the titles already name", "Upload your photographs", "Score them against the list", "Compare with the titles", "Add the labels to your Arvest documents"])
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
name = re.sub(r"-medium\\.jpg$", "", (painted(content).get("id") or "").split("/")[-1])
value = f"{scores.loc[name, 'best']} ({scores.loc[name, 'score']:.2f})" if name in scores.index else ""
''', "Objet (CLIP, liste fermée)")

# ------------------------------------------------------------------ lapie
nb = pictoria("lapie-places", "lapie", title="Photographies aériennes Lapie: types of places",
    lead="The challenge: recognise the type of place in each aerial photograph and index it with the Archives nationales' vocabulary of place types (Garance). The same zero-shot scoring, with a list of place types: replace the example list with the Garance terms you want.",
    schema="classify", task="Classify", media="Images", level="Intermediate", minutes=20,
    needs="Photographs saved from Arvest Learn; an Arvest account for the last step",
    steps=["Choose the place types", "Upload your photographs", "Score them", "Look at the uncertain ones", "Add the types to your Arvest documents"])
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
pictoria_back(nb, "Lapie", '''
name = re.sub(r"-medium\\.jpg$", "", (painted(content).get("id") or "").split("/")[-1])
value = f"{types.loc[name, 'type']} ({types.loc[name, 'score']:.2f})" if name in types.index else ""
''', "Type de lieu (CLIP)")

# ------------------------------------------------------------------ émigrés
nb = pictoria("emigres-similar", "emigres", title="Présumés émigrés: group documents that look alike",
    lead="The challenge: find the *typical* documents of the dossiers (illustrated revolutionary letterheads, safety cards, military certificates, even playing cards). Embed each image, then group those that look alike: the groups show what recurs, without saying what to look for.",
    schema="group", task="Compare & group", media="Images", level="Intermediate", minutes=20,
    needs="Images saved from Arvest Learn (pages of several dossiers); an Arvest account for the last step",
    steps=["Upload your images", "Embed them", "Group them", "Look at each group", "Add the groups to your Arvest documents"])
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
pictoria_back(nb, "émigrés", '''
names = [re.sub(r"-medium\\.jpg$", "", (c["items"][0]["items"][0].get("body") or {}).get("id", "").split("/")[-1]) for c in content.get("items", []) if c.get("items")]
found = sorted({NAMES.get(groups[i] + 1, f"groupe {groups[i] + 1}") for i, p in enumerate(paths) if image_name(p) in names})
value = ", ".join(found)
''', "Types de documents (similarité)", "Each document of this corpus in your Arvest gets the groups of its pages that you uploaded.")

# ------------------------------------------------------------------ films
nb = pictoria("films-descriptions", "films-agriculture", title="The films: what their descriptions say",
    lead="The challenge is moving images, but the films are not online: their finding aids describe them, and their files come from the Archives nationales. Meanwhile, the descriptions tell what to expect: dates, formats, frequent words.",
    schema="words", task="Explore", media="Text (descriptions)", level="Beginner", minutes=5, needs="Nothing",
    steps=["Load both corpora", "Their dates", "Their frequent words", "With the films' files: the video notebooks"])
nb.uses_arvest = False
setup(nb, pips=['need(("pandas", "pandas"), ("requests", "requests"))'], imports="import os, re, json, requests, collections\n" + PICTORIA_DATA)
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
nb.md(f"""
## With the films' files

When the Archives nationales provide a film: upload it to your Arvest media, then [cut it into shots]({site_nb("video-shot-decomposition")}), [transcribe its commentary]({site_nb("speech-recognition")}) or [group its frames]({site_nb("video-frames-clustering")}).
""")

# ================================================================== FSA

nb = notebook(id="fsa-colour-palettes", section="fsa", collection="fsa", corpus="fsa-color",
    title="FSA colour photographs: palettes by year and place",
    lead="The FSA and OWI's colour transparencies (1939-1944) are among the first documentary colour photographs of the United States. Measure each one's palette, then compare palettes by year and by state.",
    schema="palette", task="Measure", media="Images", level="Beginner", minutes=15,
    needs="Nothing to start (the images are free to use); an Arvest account for the last step",
    steps=["Load the corpus", "Download the images (gently)", "Measure each palette", "Compare by year and by state", "Add the palettes to your Arvest documents"])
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
paths = []
for url in tqdm(fsa["image"][:N], desc="Downloading"):
    paths.append(download(url))
    time.sleep(0.5)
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
sub = fsa.iloc[:len(palettes)].copy()
sub["warmth"] = [warmth(c, s) for c, s in palettes]
print(sub.groupby("year")["warmth"].mean().round(2).to_string(), "\\n")
print(sub.groupby("state")["warmth"].agg(["mean", "count"]).sort_values("count", ascending=False).head(10).round(2))
''')
nb.md("""
## Back in Arvest

The palettes of the photographs you added to your Arvest from Arvest Learn (folder *FSA-OWI*) go into their information, as colour codes.
""")
nb.code(f'''
ar = connect()
hexes = {{u: " ".join("#%02x%02x%02x" % tuple(c) for c in colours) for u, (colours, _) in zip(fsa["page"], palettes)}}
done = 0
for d in tqdm(my_manifests(ar, "FSA-OWI/"), desc="Updating"):
    content = d.get_content()
    page = next((h.get("id") for h in content.get("homepage", [])), None)
    if page in hexes and set_metadata(d, "Palette", hexes[page]):
        done += 1
print(f"👍 {{done}} documents updated: {WORKSPACE}")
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
