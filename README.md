# Arvest Learn

Open corpora and notebooks for workshops with [Arvest](https://arvest.app): browse a
collection, add the documents you need to your own Arvest account, then work on them with a
notebook in Google Colab.

**https://arvest-app.github.io/arvest-learn-platform/**

Unofficial: made with Arvest, not by the institutions whose documents it shows. Every corpus
says where its documents come from and on which terms they may be used (its ⓘ card).

## What is here

- **Collections** (`collections.html`, then `collection.html?c=<id>`): corpora gathered for a
  workshop. Search and filter them in the browser, open a document, and add it, or a selection,
  to your Arvest account: each becomes an Arvest document with its images (or its video) and
  its description, in a folder per corpus. A card's ↓ button, or *Download images* for a
  selection, saves the images under their own names, read in the visitor's browser from the
  source's site (a site that does not allow it opens the image instead, or is left out of a
  selection). Each collection is described in
  [docs/collections/](docs/collections/).
- **Add a list** (`import.html`, from the Collections page): a CSV table of records, one per
  line (the identifier a record's card shows, a saved image's file name, or its page), with
  values of one's own in the other columns. The page finds each line's record, then shows
  what each will do in the account before anything is sent: add a document (in its corpus's
  folder, as the collection page adds it), update the Data of the one already there (old →
  new), nothing, or why not (not found, shared by several records, no image online). Values
  go into Arvest's Data typed (numbers, ISO dates, lists written `a | b`); an empty cell
  leaves a value as it is. Examples, their values taken from the records' own descriptions,
  are in `data/lists/` (`tools/make_lists.py`); the notebook *Add a list of records to
  Arvest* does the same from Python.
- **Notebooks** (`notebooks.html`): Python notebooks for Google Colab, nothing to install. The
  basics of the Arvest API, machine-learning workflows on your own documents, and exercises
  on the collections. They also run on your own computer (`tools/setup_notebooks_env.sh`).
  See [docs/notebooks.md](docs/notebooks.md).
- **Guides** (`guides.html`): two articles with diagrams that follow the text as you scroll
  (`guide-iiif.html`: IIIF and the manifest; `guide-ecosystem.html`: how Arvest's app, API and
  servers fit together), challenges and workflows to build projects from the collections
  (`data/guides/challenges.json`), a printable quick reference (`reference.html`) and the
  encyclopedia (`encyclopedia.html`), Arvest's own help with a search.
- **Your Arvest account**: *Connect to Arvest*, in every page's top bar, logs in from your
  browser straight to the Arvest API. The password goes only to Arvest; the session stays in
  the tab until it is closed or you disconnect. Documents are made one at a time.

## How it is made

A static site: plain HTML, CSS and JavaScript modules, no build step for the pages.

| | |
|---|---|
| `index.html`, `collections.html`, `notebooks.html`, `js/landing.js` | the home page and the two overview pages (`data/platform.json`, `notebooks/catalogue.json`) |
| `collection.html`, `js/app.js`, `js/catalogue.js` | a collection: search, filters, grid and list, adding to Arvest, downloading images |
| `js/records.js` | a record as an Arvest document (images, pages, folder, description): shared by the collection and list pages |
| `import.html`, `js/import.js`, `js/lists.js` | Add a list: reading the CSV, finding the records, the staging table, sending |
| `js/account.js`, `js/arvest.js` | the login card and the calls to the Arvest API |
| `js/dialog.js` | Arvest's own dialogs (the page never uses the browser's) |
| `guides.html`, `encyclopedia.html`, `js/guides.js` | the Guides hub (challenges from `data/guides/challenges.json`) and the encyclopedia (`data/guides/encyclopedia.json`) |
| `guide-*.html`, `reference.html`, `js/article.js` | the articles and the quick reference; `article.js` moves each diagram (`.scrolly`: steps with `data-step`, SVG parts with `data-from`, `data-to`, `data-hl`) |
| `js/i18n.js` | English and French: the EN \| FR switch, `t()` and its French dictionary, `loc()` for the data files |
| `data/collections/<id>/` | a collection: `corpora.json` (descriptions, rights, Arvest folder) and `corpus/*.json` |
| `sources/<id>/` | what each collection is built from (saved by hand: the build scripts never use the network) |
| `tools/` | build scripts (one per collection), the notebooks and their diagrams |
| `notebooks/` | the notebooks (generated: edit `tools/make_notebooks.py`) and their diagrams |

### Run it locally

```bash
python3 -I -m http.server 3030 --bind 127.0.0.1    # then http://localhost:3030/
```

Browsers load no JavaScript modules from `file://`: serve the folder. A page served from
localhost can work with an Arvest run locally (`?arvest=local`: API on localhost:3100).

### Build

```bash
python3 -I tools/build_pictoria.py       # see docs/collections/pictoria.md
python3 -I tools/build_fsa.py            # see docs/collections/fsa.md
python3 -I tools/build_avignon.py        # see docs/collections/avignon.md
python3 -I tools/notebook_schemas.py     # the notebooks' animated diagrams
python3 -I tools/make_notebooks.py       # the notebooks and notebooks/catalogue.json
python3 -I tools/make_lists.py           # the example lists (data/lists/), after rebuilding a collection
```

### Checks

```bash
node --test tests/                                     # search, filters, counts, sorting; reading lists
python3 -I tests/test_build.py                         # reading the sources
node --experimental-websocket tests/browser/check.mjs  # the pages in a headless Chrome
.venv/bin/python tests/notebooks_local.py              # the notebooks, against a local Arvest (docs/notebooks.md)
```

The browser check's Chrome reaches nothing outside the machine: Arvest and the sources' sites
are answered by mocks. `LOCAL_ACCOUNT=<file with "mail:" and "password:">` runs the adding of a
document against an Arvest run locally instead.

## Publishing

Every push to `main` runs `.github/workflows/pages.yml`, which commits the files the site serves
(the pages, `css/`, `js/`, `data/`, `notebooks/`) to the `gh-pages` branch, served by GitHub
Pages. The notebooks' *Open in Colab* links read `main`; their diagrams come from the site.

Arvest's fonts (Input Mono Narrow, Steinbeck) are not in the repository: their licence for
another site is not settled. Without them the site uses a system monospace; a `fonts/` folder,
if present, is published with it.

## Languages

The site is in English and French: the visitor's browser chooses, the EN | FR switch in the top
bar changes it (and it is remembered), and `?lang=fr` or `?lang=en` in a link sets it. Text in
the pages and scripts goes through `t("English")`, with its French in `js/i18n.js`; text in the
data files has a `fr` block; the notebook catalogue's French is in `tools/notebooks_fr.py`
(`make_notebooks.py` stops if a notebook has none). The notebooks themselves, and the records'
descriptions, stay in their own language. The browser check opens every page in French and
fails on anything left untranslated.

## The encyclopedia

`data/guides/encyclopedia.json` is built from the help of the Arvest playground
(`src/lib/assets/*_encyclopedia.json`, made there by `tools/encyclopedia`), kept to what a
public Arvest has: entries about features that are off in public builds, or served by the
playground server, are left out (or keep only their note). Its French is in
`sources/guides/encyclopedia.fr.json`.

```bash
python3 tools/build_encyclopedia.py --refresh ../arvest-playground   # copy the help, note its commit
python3 tools/build_encyclopedia.py --missing /tmp/missing.json      # rebuild; list texts with no French
```

Translate what `--missing` lists into `encyclopedia.fr.json` and build again. Interface labels
(Save, Document info…) stay in English in the French, as on Arvest's screens.

## Adding a collection

1. `sources/<id>/`: what it is made from, and a `LINKS.md` saying where it comes from and what
   to save. Only public documents whose terms allow their use; never a script against a site
   that asks programs to stay away.
2. `tools/build_<id>.py`: writes `data/collections/<id>/corpus/<corpus>.json` (records with
   short keys: `i` id, `t` title, `d` date, `y` years, `p` levels, `g` places, `h` people,
   `s` subjects, `n` note, `m` images, `tn` thumbnail, `u` page, `v` video) and `index.json`.
3. `data/collections/<id>/corpora.json`: the collection's name, Arvest folder, credit, and each
   corpus's description, levels, suggested exercise and `rights`.
   Each object whose text is in English carries its French in a `fr` block with the same field
   names (`{"title": …, "about": …, "fr": {"title": …, "about": …}}`). A French `source` keeps
   its article ("des Archives nationales"): it follows "sur le site". The Arvest folder is never
   translated, so documents land in the same folder in either language.
4. An entry in `data/platform.json`, and a page in `docs/collections/`.
