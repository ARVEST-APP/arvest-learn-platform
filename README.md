# PictorIA · Archives nationales corpora, for Arvest

A small static page for the PictorIA hackathon at the Archives nationales (16-18 December 2026):
browse and search the corpora the Archives nationales prepared for it, then add documents to
your own [Arvest](https://arvest.app) account. It changes nothing in Arvest and asks nothing
of the Archives nationales' servers but the images people look at.

Unofficial: made with Arvest for the hackathon, not by the Archives nationales.

## How it works

- **The data** is the Archives nationales' finding aids (EAD XML), downloaded **by hand** from
  the links in [sources/LINKS.md](sources/LINKS.md) (their open data on data.gouv.fr, Licence
  Ouverte 2.0) into `sources/downloaded_sources/` (not in git: 375 MB), and turned into one JSON
  per corpus by `tools/build_data.py`, following each corpus's rules in `data/corpora.json`:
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
- **The page** (`index.html`, `js/`, `css/`) loads the corpora ticked and searches them in the
  browser: words in any field (accents ignored, "quoted phrases"), the levels of each finding
  aid (département › commune, diocèse…), places, people, subjects, dates, images only. Images
  load from the Archives nationales' site when shown, as on their own pages.
- **Adding to Arvest**: *Connect to Arvest* logs in from the browser straight to the Arvest API
  (it accepts any site). The password goes only to Arvest; the session stays in the tab
  (sessionStorage) until it is closed or *Disconnect*. A record becomes an Arvest document with
  its images (at most 60) and, in its IIIF manifest, its call number, date, corpus, finding
  aid, classification, places, people, subjects, note, a link to its page on the Archives
  nationales' site and the attribution. It goes in the account's Documents folder
  `PictorIA/<corpus>` (the document's own `metadata.folder`, as Arvest's Folders panel keeps
  it: no other service needed). Documents are made one at a time; a refused session
  is dropped at once and never retried (Arvest bans addresses that insist).
- Nothing is the browser's own: questions are Arvest's dialog (`js/dialog.js`, the same file as
  in Arvest's sibling tools), and the menus, tips, checkboxes and login card are drawn by the page.

## Use it on this computer

```bash
python3 -I tools/build_data.py                         # sources/**/*.xml -> data/corpus/ (30 s)
python3 -I -m http.server 3030 --bind 127.0.0.1        # then http://localhost:3030/ (not the file itself:
                                                       # browsers load no modules from file://)
```

`?corpus=photos-idf,lapie` ticks those corpora at first (else: those ticked last time, else all
but the ecclesiastics, 31 MB, loaded when ticked). `http://localhost:3030/?arvest=local` works with the Arvest run on this computer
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

## Fonts

Arvest's fonts (Input Mono Narrow, Steinbeck) are not in git (`fonts/` is ignored): their licence
for another public site is not settled (see the licence documents of arvest-playground, `jf/`).
Without them the page falls back to a system monospace. Copy them from
`arvest-playground/static/fonts/` for a local look; decide before publishing whether they ship.

## Publishing

GitHub Pages from the repository's root (all paths are relative). Before publishing: the
corpora built, the fonts decided, the page read once on arvest.app with a test account.
