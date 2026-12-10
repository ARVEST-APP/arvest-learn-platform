# Notebooks

Written in `tools/make_notebooks.py` (never edited in Colab: run it after a change), in four
sections: `notebooks/arvest/` (the basics), `workflows/`, and one folder per collection.
Each notebook has the same layout: an animated diagram (`notebooks/schemas/*.svg`, from
`tools/notebook_schemas.py`; shown from the published site, as Colab shows no SVG from
GitHub's raw files), what it does and needs, a **Setup** cell (folded: Colab shows only its
title), numbered steps, *Back in Arvest*, *Clean up*.

- **Standalone**: they need only `arvestapi` (the Arvest API package) and public packages
  (scikit-learn, the Distant Viewing Toolkit, Vosk, open_clip…); the Setup cell installs those
  missing from the notebook's Python, and nothing when they are all there. IIIF manifests are built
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

`notebooks/admin/` is ignored by git: tools for whoever runs the workshops' accounts.
