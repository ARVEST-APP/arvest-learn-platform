# arvest-learn-platform: notes

A static site (GitHub Pages) for workshops with Arvest: a landing page (`index.html`,
`js/landing.js`, `data/platform.json`) listing **collections** and **notebooks**; each
collection is browsed in `collection.html?c=<id>` (`js/app.js`), from
`data/collections/<id>/corpora.json` + `corpus/*.json`, built from sources saved by hand in
`sources/<id>/` (gitignored downloads; `LINKS.md` says what to save).

Started 2026-12-10 as `pictoria-browser` for the PictorIA hackathon (Archives nationales,
16-18 Dec 2026), renamed arvest-learn-platform the same day. No GitHub remote yet: the target
is `ARVEST-APP/arvest-learn-platform` (the Colab links in platform.json and the notebook assume it).

## Rules

- **No scripted requests to a source that refuses robots**: the AN's SIV (robots.txt
  Disallow: /), the Library of Congress and Gallica (Cloudflare robot checks). Jacob saves
  sources by hand from a browser; the build scripts never touch the network. Images are shown
  from the sources' own sites, in visitors' browsers. Notebooks never download AN images either:
  participants save the images they want and upload them.
- Every corpus must be public and reusable: say its terms in `rights` (corpora.json).
- Tests never reach Arvest: `tests/browser/check.mjs` blocks every host but localhost and
  mocks the API; `LOCAL_ACCOUNT=… ` runs against the local Arvest only.
- Arvest's look, nothing browser-default (own dialogs `js/dialog.js`, own tips, menus).

## State (2026-12-10)

- PictorIA: built, 8 corpora (`tools/build_pictoria.py`). Petit Parisien and Sûreté await the AN.
- FSA / OWI: 5 corpora proposed, awaiting Jacob's saved LoC JSON pages (sources/fsa/LINKS.md);
  `tools/build_fsa.py` to write once the first files are here (check the real JSON first).
- Festival d'Avignon: 2 corpora proposed (Gallica programmes, YouTube recordings), sources to
  confirm (sources/avignon/LINKS.md). Arvest makes video documents from YouTube links
  (backend MediaInterceptor) and links online IIIF manifests (`/manifest/link`); the page only
  makes image documents so far.
- Notebooks: `notebooks/pictoria-exercises.ipynb` (data cells run on the real corpora; the
  CLIP and arvestapi cells not yet run in Colab); the landing also lists ARVEST-APP/ml-notebooks.

## Ideas for later

- **A notebook widget package** (its own repo): run in a cell, it shows a graphical view of
  the user's Arvest documents in the cell output, and lets them select some and get back a
  Python list to work on. (Jacob, 2026-12-10.) Likely ipywidgets/anywidget, built on arvestapi.
- Add documents as IIIF links (Gallica, LoC manifests) and as YouTube videos from the page.
- Films of the PictorIA corpus: video documents only if the AN provide files or public links.
