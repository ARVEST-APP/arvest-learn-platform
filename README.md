# Arvest Learn

Open corpora and notebooks for workshops with [Arvest](https://arvest.app): browse a
collection, add the documents you need to your own Arvest account, then work on them with a
notebook in Google Colab. A static site (GitHub Pages); it changes nothing in Arvest.

- **The landing page** (`index.html`, `js/landing.js`, `data/platform.json`): the collections,
  and the notebooks with an *Open in Colab* button (this repository's `notebooks/`, and
  [ARVEST-APP/ml-notebooks](https://github.com/ARVEST-APP/ml-notebooks)).
- **A collection** (`collection.html?c=<id>`, `js/app.js`): its corpora, from
  `data/collections/<id>/corpora.json` (descriptions, rights, address templates, Arvest folder)
  and `corpus/<corpus>.json`, built from sources saved **by hand** in `sources/<id>/` (each
  `LINKS.md` says what to save). Build scripts never touch the network: the sources so far
  (Archives nationales, Library of Congress, Gallica) ask programs to stay away.

| collection | state |
|---|---|
| PictorIA (Archives nationales, hackathon of 16-18 December 2026) | 8 corpora built |
| FSA / OWI (Library of Congress) | 5 corpora proposed: sources to save (`sources/fsa/LINKS.md`) |
| Festival d'Avignon | 2 corpora proposed: sources to choose (`sources/avignon/LINKS.md`) |

Unofficial: made with Arvest, not by the institutions whose documents it shows. Each corpus
says its source and its terms (*About this corpus*).

## PictorIA: how it works

## How it works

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

```bash
python3 -I tools/build_pictoria.py                     # sources/pictoria/**/*.xml -> data/collections/pictoria/corpus/ (30 s)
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

`notebooks/pictoria-exercises.ipynb`: one approach to each PictorIA corpus's challenge
(closed-list search, people in the inventories, what the ecclesiastics' inventory leaves out,
zero-shot labels with CLIP, grouping by similarity), then results written back to the Arvest
documents. It loads the corpora from this repository and works on images participants save and
upload themselves. Its Colab link assumes the repository is `ARVEST-APP/arvest-learn-platform`.

## Fonts

Arvest's fonts (Input Mono Narrow, Steinbeck) are not in git (`fonts/` is ignored): their licence
for another public site is not settled (see the licence documents of arvest-playground, `jf/`).
Without them the page falls back to a system monospace. Copy them from
`arvest-playground/static/fonts/` for a local look; decide before publishing whether they ship.

## Publishing

GitHub Pages from the repository's root (all paths are relative), as
`ARVEST-APP/arvest-learn-platform`. Before publishing: the fonts decided, the page read once on
arvest.app with a test account, the notebook run once in Colab.
