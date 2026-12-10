# Arvest Learn

Open corpora and notebooks for workshops with [Arvest](https://arvest.app): browse a
collection, add the documents you need to your own Arvest account, then work on them with a
notebook in Google Colab. A static site (GitHub Pages); it changes nothing in Arvest.

- **Every page's top bar** connects to Arvest (`js/account.js`): the session stays in the
  tab, from page to page.
- **The home page** (`index.html`): two overviews, each opening its page:
  `collections.html` (the collections, `data/platform.json`) and `notebooks.html` (the
  notebooks, `notebooks/catalogue.json`, one tab per kind, narrowed by task). One script,
  `js/landing.js`, draws all three (`<body data-page>`).
- **A collection** (`collection.html?c=<id>`, `js/app.js`): its corpora, from
  `data/collections/<id>/corpora.json` (descriptions, rights, address templates, Arvest folder)
  and `corpus/<corpus>.json`, built from sources saved **by hand** in `sources/<id>/` (each
  `LINKS.md` says what to save). Build scripts never touch the network: the sources so far
  (Archives nationales, Library of Congress, Gallica) ask programs to stay away.

| collection | state |
|---|---|
| PictorIA (Archives nationales, hackathon of 16-18 December 2026) | 8 corpora built |
| FSA / OWI (Library of Congress) | 5 corpora built from saved search pages (`tools/build_fsa.py`): 478 photographs so far, free to use only |
| Festival d'Avignon | 2 corpora proposed: sources to choose (`sources/avignon/LINKS.md`) |

Unofficial: made with Arvest, not by the institutions whose documents it shows. Each corpus
says its source and its terms (*About this corpus*).

## PictorIA: how it works

- **The data** is the Archives nationales' finding aids (EAD XML), downloaded **by hand** from
  the links in [sources/pictoria/LINKS.md](sources/pictoria/LINKS.md) (their open data on data.gouv.fr, Licence
  Ouverte 2.0) into `sources/pictoria/downloaded_sources/` (not in git: 375 MB), and turned into one JSON
  per corpus by `tools/build_pictoria.py`, following each corpus's rules in
  `data/collections/pictoria/corpora.json`:
  - `keep`: the 1751 inventories only, out of all the acts of their 115 notaries;
  - `pages`: dossiers that link only their first image (inventories: `…P001_L`, then `P002`…;
    émigrés: the numbers that follow, never past the next dossier's first image, `b`). Their
    next pages are asked for one at a time, when a reader turns to them or adds the dossier to
    Arvest (up to 60), and a missing one ends the dossier;
  - `ranges`: Lapie's images, from the number ranges the Archives nationales gave (its finding
    aid covers other albums); its records have no notice of their own;
  - `no_images`: the films, described but not online;
  - the Petit Parisien's finding aid is the whole fonds, not the 400 negatives: left out. The SIV's
  robots.txt asks programs to stay away (`Disallow: /`): nothing here crawls it.
- **The page** (`collection.html`, `js/`, `css/`) loads the corpora ticked and searches them in the
  browser: words in any field (accents ignored, "quoted phrases"), the levels of each finding
  aid (département › commune, diocèse…), places, people, subjects, dates, images only. Images
  load from the Archives nationales' site when shown, as on their own pages.
- **Adding to Arvest**: *Connect to Arvest* logs in from the browser straight to the Arvest API
  (it accepts any site). The password goes only to Arvest; the session stays in the tab
  (sessionStorage) until it is closed or *Disconnect*. A record becomes an Arvest document with
  its images (at most 60) and, in its IIIF manifest, its call number, date, corpus, finding
  aid, classification, places, people, subjects, note, a link to its page on the Archives
  nationales' site and the attribution. It goes in the account's Documents folder
  `<collection folder>/<corpus>` (`PictorIA/…`; the document's own `metadata.folder`, as Arvest's Folders panel keeps
  it: no other service needed). Documents are made one at a time; a refused session
  is dropped at once and never retried (Arvest bans addresses that insist).
- Nothing is the browser's own: questions are Arvest's dialog (`js/dialog.js`, the same file as
  in Arvest's sibling tools), and the menus, tips, checkboxes and login card are drawn by the page.

## Use it on this computer

On Jacob's computer, Runner serves it (project *arvest-learn*, http://localhost:3030).

```bash
python3 -I tools/build_pictoria.py                     # sources/pictoria/**/*.xml -> data/collections/pictoria/corpus/ (30 s)
python3 -I tools/build_fsa.py                          # sources/fsa/downloaded_sources/*.json -> data/collections/fsa/corpus/
python3 -I tools/notebook_schemas.py                   # the notebooks' animated diagrams -> notebooks/schemas/
python3 -I tools/make_notebooks.py                     # the notebooks -> notebooks/<section>/*.ipynb + catalogue.json
python3 -I -m http.server 3030 --bind 127.0.0.1        # then http://localhost:3030/ (not the file itself:
                                                       # browsers load no modules from file://)
```

`collection.html?c=pictoria&corpus=photos-idf,lapie` ticks those corpora at first (else: those ticked last time, else all
but the ecclesiastics, 31 MB, loaded when ticked). `&arvest=local` works with the Arvest run on this computer
(localhost:3100) instead of arvest.app (only on a page served from localhost).

## Checks

```bash
node --test tests/                                     # search, filters, counts, sorting
python3 -I tests/test_build.py                         # reading EAD
node --experimental-websocket tests/browser/check.mjs  # the page in a headless Chrome, mocked
LOCAL_ACCOUNT=~/.config/arvest-local/test-account node --experimental-websocket tests/browser/check.mjs
                                                       # adding a record to the local Arvest, for real
```

The browser check's Chrome reaches nothing but this computer: Arvest and the Archives nationales
are answered by mocks (with `LOCAL_ACCOUNT`, the local Arvest answers; its server then reads the
one image added from the Archives nationales, as a visitor's browser would).

## Notebooks

Written in `tools/make_notebooks.py`, never edited in Colab: run it after a change. 18 notebooks,
in four sections (`notebooks/arvest/`, `workflows/`, `pictoria/`, `fsa/`), all in one layout:
an animated diagram (`notebooks/schemas/*.svg`, from `tools/notebook_schemas.py`, shown from
GitHub Pages since Colab won't show SVGs from raw.githubusercontent), what it does and needs,
Setup (folded: Colab shows only its title), numbered steps, Back in Arvest, Clean up.

- They use the **online Arvest**: `connect()` asks for the email and password when it runs
  (`input`, `getpass`; nothing stored). `ARVEST_API`, `ARVEST_EMAIL`… in the environment point
  them elsewhere, for tests.
- Users **choose** their own documents (`choose()`: numbers, ranges or title words), instead
  of fixed identifiers; what a notebook makes is marked (`identifier: arvest-learn:<id>`) so
  its Clean up step finds it, and removes it only with `REMOVE = True`.
- The basics and workflows recreate [ARVEST-APP/ml-notebooks](https://github.com/ARVEST-APP/ml-notebooks)
  (connect, upload, link media and manifests, build a manifest, embeddings map, shots, frames,
  speech, network). PictorIA: one notebook per corpus and challenge, on the corpora of this
  repository and on images participants save and upload themselves (`download()` refuses the
  AN's site). FSA: colour palettes, from tile.loc.gov (free images, one at a time).
- Checked here: every cell compiles; the PictorIA and FSA data cells run on the real corpora
  (`LOCAL_DATA=<data folder>`). Not yet run in Colab, nor against an Arvest account.

## Fonts

Arvest's fonts (Input Mono Narrow, Steinbeck) are not in git (`fonts/` is ignored): their licence
for another public site is not settled (see the licence documents of arvest-playground, `jf/`).
Without them the page falls back to a system monospace. Copy them from
`arvest-playground/static/fonts/` for a local look; decide before publishing whether they ship.

## Publishing

https://arvest-app.github.io/arvest-learn-platform/ (GitHub Pages; all paths are relative).
Every push to `main` runs `.github/workflows/pages.yml`, which commits the files the site serves
(the pages, `css/`, `js/`, `data/`, `notebooks/`; not the sources, tools, tests or notes) to the
`gh-pages` branch; Pages serves that branch (Settings › Pages › Deploy from a branch ›
`gh-pages`, `/ (root)`). The notebooks' Colab links read `main`; their diagrams come from Pages.

Arvest's fonts are not in git, so the published site uses a system monospace until their licence
is settled. Before a workshop: the page tried once on arvest.app with a test account, each
notebook run once in Colab.
