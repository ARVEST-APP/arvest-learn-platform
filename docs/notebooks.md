# Notebooks

Written in `tools/make_notebooks.py` (never edited in Colab: run it after a change), in four
sections: `notebooks/arvest/` (the basics), `workflows/`, and one folder per collection.
Each notebook has the same layout: an animated diagram (`notebooks/schemas/*.svg`, from
`tools/notebook_schemas.py`; shown from the published site, as Colab shows no SVG from
GitHub's raw files), what it does and needs, a **Setup** cell (folded: Colab shows only its
title), numbered steps, *Back in Arvest*, *Clean up*.

- **Standalone**: they install only `arvestapi` (the Arvest API package) and public packages
  (scikit-learn, the Distant Viewing Toolkit, Vosk, open_clip…). IIIF manifests are built
  as plain Python dictionaries by functions written in the Setup cell (`manifest_for`,
  `annotate`, `save_manifest`).
- **The online Arvest**: `connect()` asks for the email and password when it runs (nothing is
  stored). `ARVEST_API`, `ARVEST_RESOURCES`, `ARVEST_WORKSPACE`, `ARVEST_EMAIL` and
  `ARVEST_PASSWORD` in the environment point them elsewhere (a local Arvest, for tests).
- **Your own documents**: `choose()` lists them and takes numbers, ranges or words of a title.
- **Clean up**: what a notebook makes is marked (`identifier: arvest-learn:<notebook>`); its
  last step lists it, and removes it only with `REMOVE = True`.
- **Sources that refuse programs** are never downloaded from (`download()` refuses them):
  their images are saved by hand and uploaded.

`notebooks/admin/` is ignored by git: tools for whoever runs the workshops' accounts.
