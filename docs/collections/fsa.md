# FSA / OWI (Library of Congress)

Photographs of the Farm Security Administration and the Office of War Information
(1935-1944), kept by the Library of Congress: the colour transparencies, and the work of
Dorothea Lange, Walker Evans, Russell Lee and Gordon Parks.

## Sources

Pages of the Library of Congress's search results as JSON (`?fo=json`), saved **by hand** from
a browser (its site answers scripts with a robot check) into
`sources/fsa/downloaded_sources/<corpus>.json` or `<corpus>/*.json`: see
[sources/fsa/LINKS.md](../../sources/fsa/LINKS.md). Saving more pages adds photographs: each
corpus says how many it has of how many.

## Build

`python3 -I tools/build_fsa.py` keeps only the items free to use: not restricted, rights
starting "No known restrictions", and not "copied from other sources". Images (640 px for the
grid, 1024 px for the card) load from `tile.loc.gov`, which also serves Arvest's server when a
photograph is added.

Terms: no known restrictions on publication (US government work). Credit: Library of
Congress, Prints & Photographs Division, FSA/OWI Collection.

## Notebooks

`notebooks/fsa/fsa-colour-palettes.ipynb`: the colour photographs' palettes by year and state.
