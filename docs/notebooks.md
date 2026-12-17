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
- **Data before new documents** (Jacob's rule, 12-11): when a result can be values on documents
  the account already holds, it goes into their Data, typed so the graph view can plot them
  (numbers, lists, years: `set_data(…, types=…)`, numpy values made plain with `plain()`), rather
  than into a new document. Layouts and networks become **projects** with the documents
  themselves (`likeness_project()`, the network notebook); the likeness notebooks write `likeness
  x`, `likeness y`, `likeness group` (`MAKE` chooses Data, project and/or the map image). A new
  document is a fallback: when none of the corpus's documents is in the account, or for images
  the participant uploaded that no document shows yet.
  The FSA notebook first adds the photographs it measured that are not in the account yet, as
  the collection page adds them (same folder, description, homepage and credit; found again by
  their Library of Congress page, so never twice).
- **Always a result in Arvest**: every notebook ends with something of its own in the account
  (a document, a copy, a project), whatever the account holds. A notebook that needs documents
  of a kind the account lacks adds Arvest Learn's examples first (`examples()`: FSA photographs;
  Café Müller excerpts on PeerTube), as the collection pages add them (`add_from_learn()`:
  same folder, metadata, homepage and credit; never twice). The PictorIA notebooks update the
  documents added from the collection pages (`pictoria_back()`: Data, and machine annotations
  where something was read); only when none was updated do they save a chart, and the
  participant's uploaded images become documents only when no document shows them. AN images are
  never added by a program.
- **Found again**: a document made from a collection's record keeps the record's page in its
  own metadata (`arvest_learn_page`, written by the site and by `add_record()`), so a list or
  an example adds it once and updates its Data after. Documents made before that key are
  found by their manifest's homepage (`learn_documents()`: read only for those titled like a
  wanted record). *Add a list of records* reads a CSV the way the site's list page does
  (`LIST_CODE` mirrors `js/lists.js`: change both), stages what each line will do, then sends.
  PictorIA records not yet in the account are added only from images the participant saved.
- **Reading images** (PictorIA plans, inventories, cards): Kraken with the McCATMuS model
  (`HTR` block: `read_all()` keeps readings in `readings.json`; `find_terms()` matches words
  approximately; `annotate_found()` places them on the document's page, scaled). Each notebook
  compares what is read with the records' descriptions (`records_of()`: saved image name →
  record). Kraken installs in the Setup cell (`KRAKEN_PIP`); it pins torch ≤ 2.14 and
  scikit-learn 1.7, so it is not in `notebooks/requirements.txt`.
- **Memory**: images are embedded from copies at most 384 px wide under `torch.no_grad()`
  (`embed()`; a full HD frame took ~7 GB in dvt), video frames saved at most 640 px wide.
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
EfficientNet for embeddings); Kraken (Kiessling) with McCATMuS (Chagué) where images are read;
OpenCLIP where CLIP scores or embeds images.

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
media. The PictorIA reading notebooks run with a stand-in reading (`NO_KRAKEN`, fixed lines) on
images named after real records: Kraken would change torch and scikit-learn in `.venv`, so the real
reading is tried in a separate venv (`pip install kraken`; it reads a page in seconds on a CPU, and
a script that used it may hang at exit, which a Colab kernel never does). A few notebooks first run
on the empty account (examples path, PictorIA's chart fallback). Every notebook must end with
something it made in Arvest, which its clean-up removes, except those whose result is Data on
documents already there (`DATA_ONLY`, checked by reading that Data).

`notebooks/admin/` is ignored by git: tools for whoever runs the workshops' accounts.
