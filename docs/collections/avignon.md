# Festival d'Avignon: Pina Bausch, Café Müller

Pina Bausch's *Café Müller* (1978), played at the Festival d'Avignon in 1995 among many tours:

- **Two scenes across productions**: seven short excerpts of the same two scenes (A: Pina
  Bausch's own role; B: the falls), from 1985 to 2024, on Arvest's PeerTube.
- **Recordings published by the theatres**: videos on the YouTube channels of the Liceu
  (Barcelona), the Théâtre de la Ville and La Villette (Paris). Uploads by anyone else are left
  out: their uploaders are not the rights holders.
- **Programmes, 1980-2023**: eight tour programmes (184 pages), Avignon 1995 among them.

## Sources and terms

Kept by hand in [sources/avignon/cafe-muller.json](../../sources/avignon/cafe-muller.json),
each address checked to resolve. The excerpts and the programme scans were prepared by Rennes 2
University for the Arvest workshops ([ARVEST-APP/arvest-workshops](https://github.com/ARVEST-APP/arvest-workshops)),
and are shared as their workshop manifests state: CC BY-NC-ND 4.0, credit Rennes 2 University.
The choreography and performances remain © Pina Bausch Foundation / Tanztheater Wuppertal. The
YouTube recordings are played through YouTube's player, under YouTube's terms (no download).

## Build

```bash
python3 -I tools/build_avignon.py --programmes <folder>   # once: the scans, as JPEGs, into data/collections/avignon/media/ (needs Pillow)
python3 -I tools/build_avignon.py                         # the corpora
```

`<folder>` holds `<programme>/<programme>_page_N.png` (as `resources/imgs/programmes` in
arvest-workshops). The site serves the JPEGs (1600 px at most); Arvest's server reads them from
the published site when a programme is added, so adding programmes works from the published
site, not from a local copy.

## On the page

A video record becomes a video document in Arvest: Arvest's server reads the video's size and
length from YouTube or PeerTube and plays it from there. Documents go in the folder
`Café Müller/<corpus>`.

The video notebooks (shots, frames) need a video file: they work on the excerpts uploaded to
an Arvest account, never on YouTube videos.
