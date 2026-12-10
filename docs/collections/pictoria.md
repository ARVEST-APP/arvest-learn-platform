# PictorIA (Archives nationales)

Eight corpora of the Archives nationales prepared for the PictorIA hackathon (16-18 December
2026, Paris): cadastre plans of Paris, émigrés' dossiers, the 1751 inventories after death,
the ecclesiastics' card index, photographs of the Paris region, Lapie's aerial photographs, and
two corpora of films (described, not online).

## Sources

The Archives nationales' finding aids (EAD XML, their open data on data.gouv.fr, Licence
Ouverte 2.0), downloaded **by hand** from the links in
[sources/pictoria/LINKS.md](../../sources/pictoria/LINKS.md) into
`sources/pictoria/downloaded_sources/` (not in git: about 375 MB). The site that shows their
images (the SIV) asks programs to stay away (`robots.txt`: `Disallow: /`): nothing here crawls
it, and the notebooks never download its images (participants save the ones they want).

## Build

`python3 -I tools/build_pictoria.py` writes one JSON per corpus, following each corpus's rules
in `data/collections/pictoria/corpora.json`:

- `keep`: the 1751 inventories only, out of all the acts of their 115 notaries;
- `pages`: dossiers that list only their first image (inventories: `…P001_L`, then `P002`…;
  émigrés: the numbers that follow, never past the next dossier's first image, `b`). Their next
  pages are asked for one at a time, when a reader turns to them or adds the dossier to Arvest
  (up to 60), and a missing one ends the dossier;
- `ranges`: Lapie's images, from the number ranges the Archives nationales gave (its finding
  aid covers other albums); its records have no notice of their own;
- `no_images`: the films, described but not online.

The Petit Parisien's finding aid covers the whole fonds, not the 400 negatives: left out for now.

## On the page

The ecclesiastics' corpus (31 MB) is loaded only when ticked. Images load from the Archives
nationales' site when shown, as on their own pages. A record added to Arvest keeps, in its IIIF
manifest, its call number, date, corpus, finding aid, classification, places, people, subjects,
note, a link to its page on the Archives nationales' site, and the attribution; it goes in the
folder `PictorIA/<corpus>`.

`collection.html?c=pictoria&corpus=photos-idf,lapie` opens with those corpora ticked.

## Notebooks

One per corpus and challenge, in `notebooks/pictoria/`: closed-list search (cadastre), the
people in the inventories, what the ecclesiastics' inventory leaves out, objects and place
types with CLIP (photographs, Lapie), grouping émigrés' documents by likeness, the films'
descriptions.
