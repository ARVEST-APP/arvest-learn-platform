# Festival d'Avignon: what to decide, then save by hand

Nothing here yet: each source has to be **public and reusable**, and chosen by hand.

## Programmes (BnF, Gallica)

The BnF's Maison Jean Vilar in Avignon keeps the Festival's programmes; whether Gallica holds
them digitised is to be checked. Gallica answers scripts with a robot check, so:

1. Search Gallica in a browser, e.g. https://gallica.bnf.fr/services/engine/search/sru?operation=searchRetrieve&query=(gallica%20all%20%22festival%20d%27avignon%22)
2. Keep only documents in the public domain or marked as freely reusable: Gallica allows free
   non-commercial reuse of public-domain documents, crediting "Source gallica.bnf.fr / BnF".
   Later programmes (photographs, texts still under copyright) are not reusable.
3. Save the result pages (or list the ark identifiers, `ark:/12148/…`) into
   `sources/avignon/downloaded_sources/programmes/`. Each document has a IIIF manifest, which
   Arvest can link to: `https://gallica.bnf.fr/iiif/ark:/12148/<id>/manifest.json`.

## Recordings (YouTube)

Arvest makes a video document from a YouTube link (and plays it with YouTube's player). Only
videos published by their rights holders: the Festival's own channel, its partners' (ARTCENA
films the Café des idées talks). Make a list, one per line, in
`sources/avignon/downloaded_sources/videos.txt`: `<YouTube address> | <title> | <year> | <channel>`.

## Not included

The edition posters on festival-avignon.com/archives: artworks under copyright, the site gives
no reuse licence.
