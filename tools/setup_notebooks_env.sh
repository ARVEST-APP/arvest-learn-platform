#!/usr/bin/env bash
# A Python environment to run the notebooks outside Colab, in .venv/ at the repository's root,
# with Jupyter and a kernel named "Arvest Learn".
#
#   tools/setup_notebooks_env.sh            # create or update it (Python 3.10-3.12: PYTHON=python3.11 to choose)
#   .venv/bin/jupyter lab notebooks/        # then open a notebook; or pick the "Arvest Learn" kernel in VS Code
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHON="${PYTHON:-python3}"

version=$("$PYTHON" -c 'import sys; print(f"{sys.version_info[0]}.{sys.version_info[1]}")')
case "$version" in
  3.10|3.11|3.12) ;;
  *) echo "Python $version: torch and vosk want 3.10 to 3.12. Run with PYTHON=python3.11 (or 3.10, 3.12)." >&2; exit 1 ;;
esac

[ -d .venv ] || "$PYTHON" -m venv .venv
.venv/bin/python -m pip install -q --upgrade pip
.venv/bin/python -m pip install -q -r notebooks/requirements.txt
.venv/bin/python -m ipykernel install --user --name arvest-learn --display-name "Arvest Learn" > /dev/null

command -v ffmpeg > /dev/null || echo "Note: the speech notebook needs ffmpeg (macOS: brew install ffmpeg)."
echo "Ready: .venv/bin/jupyter lab notebooks/   (kernel: Arvest Learn)"
