# FSA / OWI: what to save by hand

The Library of Congress answers scripts with a robot check, so its records are saved by hand,
from a browser, as for the Archives nationales. Its photographs are free to use: *no known
restrictions on publication* (US government work), credited "Library of Congress, Prints &
Photographs Division, FSA/OWI Collection".

Open each link, then **save the page** (⌘S, format "Page Source" / JSON) into
`sources/fsa/downloaded_sources/<corpus>/`, as `1.json`, `2.json`… Each page holds up to 100
records: change `sp=1` to `sp=2`, `sp=3`… until a page says `"next": null` in its `pagination`.
At most 20 pages a minute (the Library's limit): no hurry.

| corpus | first page |
|---|---|
| fsa-c | https://www.loc.gov/collections/fsa-owi-color-photographs/?fo=json&c=100&sp=1 |
| lange | https://www.loc.gov/collections/fsa-owi-black-and-white-negatives/?fa=contributor:lange,+dorothea&fo=json&c=100&sp=1 |
| evans | https://www.loc.gov/collections/fsa-owi-black-and-white-negatives/?fa=contributor:evans,+walker&fo=json&c=100&sp=1 |
| lee | https://www.loc.gov/collections/fsa-owi-black-and-white-negatives/?fa=contributor:lee,+russell&fo=json&c=100&sp=1 |
| parks | https://www.loc.gov/collections/fsa-owi-black-and-white-negatives/?fa=contributor:parks,+gordon&fo=json&c=100&sp=1 |

If a link answers no results, open the collection without `fo=json`, choose the photographer
under *Contributor*, then add `&fo=json&c=100&sp=1` to the address.

Russell Lee and Dorothea Lange made thousands of photographs each: the first pages (a few
hundred) are enough to start; the build takes what is there. Then `python3 -I tools/build_fsa.py`
makes `data/collections/fsa/corpus/`. Saved so far (2026-12-10): the first page of each, as
`<corpus>.json`; next pages go in `<corpus>/2.json`, `<corpus>/3.json`…
