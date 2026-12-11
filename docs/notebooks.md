# Notebooks

Written in `tools/make_notebooks.py` (never edited in Colab: run it after a change), in four
sections: `notebooks/arvest/` (the basics), `workflows/`, and one folder per collection.
Each notebook has the same layout: an animated diagram (`notebooks/schemas/*.svg`, from
`tools/notebook_schemas.py`; shown from the published site, as Colab shows no SVG from
GitHub's raw files), what it does and needs, a **Setup** cell (folded: Colab shows only its
title), numbered steps, *Back in Arvest*, *Clean up*.

- **Standalone**: they need only `arvestapi` (the Arvest API package, 0.2 or later) and public
  packages (scikit-learn, the Distant Viewing Toolkit, Vosk, open_clip…); the Setup cell
  installs those missing from the notebook's Python (or older), and nothing when they are all
  there. Manifests and annotations come from `arvestapi.iiif`, written as Arvest writes them
  (W3C annotations; a program's results marked as proposals to check, with their confidence).
- **The online Arvest**: `connect()` asks for the email and password when it runs (nothing is
  stored). `ARVEST_SERVER=local` (or `ARVEST_API`, `ARVEST_RESOURCES`, `ARVEST_VIEWER`) and
  `ARVEST_EMAIL` / `ARVEST_PASSWORD` in the environment point them elsewhere (a local Arvest).
- **Documents, not media**: Arvest's Documents page shows documents only, so everything a
  notebook adds is a document (`add_document`, `upload_document`, `link_document`), in a folder
  of its own (`Arvest Learn/<notebook>`). Values written back to your documents go into their
  **Data** (`set_data`: filters, sorting, the graph view), which works on linked documents too.
  The FSA notebook first adds the photographs it measured that are not in the account yet, as
  the collection page adds them (same folder, description, homepage and credit; found again by
  their Library of Congress page, so never twice).
- **Always a result in Arvest**: every notebook ends with something of its own in the account
  (a document, a copy, a project), whatever the account holds. A notebook that needs documents
  of a kind the account lacks adds Arvest Learn's examples first (`examples()`: FSA photographs;
  Café Müller excerpts on PeerTube), as the collection pages add them (`add_from_learn()`:
  same folder, metadata, homepage and credit; never twice). The PictorIA notebooks update the
  documents added from the collection pages and also save a result of their own: a chart for the
  text corpora, the participant's uploaded images (with what the model found) for the image ones.
  AN images are never added by a program.
- **Choosing documents**: `pick_documents()` (`arvestapi.widgets`) shows a list with thumbnails,
  a folder menu, kinds and a search; the next cell reads `picker.documents`. Without widgets it
  asks in words (numbers, ranges, words of a title); `ARVEST_PICK` answers for unattended runs.
- **Videos**: a video uploaded to Arvest is on PeerTube (unlisted); `doc.download_media()` gets
  its file, not its page. YouTube is never downloaded (its terms). Annotations go on a copy of
  the chosen document (`copy()`), never on the participant's own.
- **Clean up**: what a notebook makes is marked in its metadata (`arvest_learn:
  arvest-learn:<notebook>`, the document and the file behind it); its last step lists it, and
  removes it only with `REMOVE = True`.
- **Sources that refuse programs** are never downloaded from (`download()` refuses them):
  their images are saved by hand and uploaded.

## Credits

A notebook that relies on someone's tool or model says so: `credits=[…]` in
`tools/make_notebooks.py`, keys of `CREDITS` (name, authors, licence, what to cite). The generator
adds a *Built with* row to the notebook's header and a *Credits* section before its clean-up, and
the catalogue gives them to its card on the site; the documents it saves in Arvest name them in
their description (and a program's annotations in their `creator`). The Distant Viewing Toolkit
(Arnold & Tilton) is credited with the model each notebook uses through it (TransNet V2 for shots,
EfficientNet for embeddings).

General diagrams (notebook schemas, the guides') name no collection: their examples stay generic.

## Running them on your own computer

```bash
tools/setup_notebooks_env.sh             # once: .venv/ with every package (notebooks/requirements.txt) and Jupyter
.venv/bin/jupyter lab notebooks/         # then open a notebook (in VS Code: pick the "Arvest Learn" kernel)
```

It needs Python 3.10 to 3.12 (`PYTHON=python3.11 tools/setup_notebooks_env.sh` to choose one)
and, for the speech notebook, the `ffmpeg` program (macOS: `brew install ffmpeg`). Where a
notebook would open Colab's file picker, it reads the files you put in the folder it names
instead (e.g. `my_files/`, next to the notebook). The Distant Viewing Toolkit is pinned to 1.1.0:
version 2 needs Python 3.13 (Colab runs 3.12) and changed its functions.

### Checking them

`.venv/bin/python tests/notebooks_local.py [notebook-id …]` runs the notebooks' cells against an
Arvest run locally (API on localhost:3100) and a mock PeerTube (from arvest-api, cloned next to
this repository): every connection to another host is refused. It adds a few documents first
(photos, a PeerTube video, a PictorIA record), picks with `ARVEST_PICK`, checks each result in
Arvest, runs each notebook's clean-up and removes what is left. It installs nothing and needs
the models already downloaded (dvt, CLIP); the speech notebook runs with fixed words in place
of Vosk, and the examples and the FSA notebook use a copy of the collections' data with the mock's
media. A few notebooks first run on the empty account (examples path). Every notebook must end with
something it made in Arvest, which its clean-up removes.

`notebooks/admin/` is ignored by git: tools for whoever runs the workshops' accounts.
