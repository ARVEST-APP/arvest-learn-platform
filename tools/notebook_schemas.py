"""The notebooks' animated diagrams: one SVG per kind of process, in notebooks/schemas/.

    python3 -I tools/notebook_schemas.py

Arvest's look (ink, purple #800080, light blue #add8e6, paper), 12 s loops in CSS. Each
element's own style is its final state and the animation brings it there, so with motion
turned off (prefers-reduced-motion) a diagram shows its outcome.
"""
import pathlib
import sys

OUT = pathlib.Path(__file__).resolve().parent.parent / "notebooks" / "schemas"
INK, PURPLE, BLUE, PAPER, MUTED, LINE = "#111", "#800080", "#add8e6", "#fbfaf7", "#bdb7ab", "#e4dfd5"
W, H, LOOP = 480, 200, 12


def svg(name, label, body, css=""):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{label}">
<style>
text{{font:11px "Input Mono Narrow",ui-monospace,Menlo,monospace;fill:{INK}}}
.t{{font-size:10px;fill:#555}} .h{{font:italic 15px Georgia,serif;fill:{INK}}}
.a{{animation-duration:{LOOP}s;animation-iteration-count:infinite;animation-timing-function:cubic-bezier(.45,0,.25,1);transform-box:fill-box;transform-origin:center}}
{css}
@media (prefers-reduced-motion:reduce){{.a{{animation:none!important}}}}
</style>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="10" fill="{PAPER}" stroke="{INK}" stroke-width="1.5"/>
{body}
</svg>
'''


def appear(name, start, end=92, dy=6):
    """Hidden until `start`% of the loop, there until `end`%."""
    return (f"@keyframes {name}{{0%,{start}%{{opacity:0;transform:translateY({dy}px)}}"
            f"{start + 6}%,{end}%{{opacity:1;transform:none}}100%{{opacity:0}}}}"
            f".{name}{{animation-name:{name}}}")


def doc(x, y, w=34, h=44, cls="", fill="#fff", lines=3):
    ls = "".join(f'<line x1="{x+6}" y1="{y+12+i*8}" x2="{x+w-6-(i%2)*8}" y2="{y+12+i*8}" stroke="{MUTED}" stroke-width="2"/>' for i in range(lines))
    return f'<g class="{cls}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="{fill}" stroke="{INK}" stroke-width="1.2"/>{ls}</g>'


def picture(x, y, w=44, h=34, cls="", sky=BLUE):
    return (f'<g class="{cls}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="{sky}" stroke="{INK}" stroke-width="1.2"/>'
            f'<path d="M{x+3} {y+h-3} L{x+w*.38} {y+h*.42} L{x+w*.6} {y+h*.7} L{x+w*.75} {y+h*.55} L{x+w-3} {y+h-3}Z" fill="#fff" stroke="{INK}" stroke-width="1"/>'
            f'<circle cx="{x+w*.78}" cy="{y+h*.28}" r="{h*.1}" fill="#fff"/></g>')


def arrow(x1, y, x2, cls=""):
    return (f'<g class="{cls}"><line x1="{x1}" y1="{y}" x2="{x2-6}" y2="{y}" stroke="{INK}" stroke-width="1.3" stroke-dasharray="3 3"/>'
            f'<path d="M{x2-7} {y-4} L{x2} {y} L{x2-7} {y+4}" fill="none" stroke="{INK}" stroke-width="1.3"/></g>')


def arvest_box(x, y, w=130, h=150, title="Arvest"):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#fff" stroke="{INK}" stroke-width="1.5"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="22" rx="8" fill="{PURPLE}"/><rect x="{x}" y="{y+12}" width="{w}" height="10" fill="{PURPLE}"/>'
            f'<text x="{x+10}" y="{y+15}" style="fill:#fff;font-weight:600">{title}</text>')


S = {}
COLS = (270, 360, 416)   # the extract diagram's table columns


def label(x, y, t):
    return f'<text class="t" x="{x}" y="{y}">{t}</text>' if t else ""


def highlight(i, w):
    return f'<rect class="a hl{i}" x="{32+w[0]*6.6-2}" y="{42+i*24}" width="{w[1]*6.6+4}" height="14" rx="2" fill="{PURPLE}" fill-opacity=".22"/>'

# ---------------------------------------------------------------- Arvest basics
S["account"] = ("Connect to Arvest and list your documents", lambda: svg("account", "Connect to Arvest and list your documents",
    f'<text class="h" x="24" y="34">your notebook</text>'
    f'<rect x="24" y="48" width="150" height="104" rx="6" fill="#1d1d1d"/>'
    f'<text x="36" y="72" style="fill:{BLUE}">ar = Arvest(…)</text><text x="36" y="92" style="fill:#ddd">ar.get_manifests()</text>'
    f'<text x="36" y="112" style="fill:#ddd" class="a p1">→ 24 documents</text>'
    + arrow(184, 100, 288, "a p0")
    + arvest_box(296, 30, 162, 140, "arvest.app")
    + "".join(f'<g class="a r{i}"><rect x="306" y="{62+i*24}" width="142" height="18" rx="3" fill="{["#fff", "#f5eef5"][i == 1]}" stroke="{MUTED}"/>'
              f'<text x="312" y="{75+i*24}">{t}</text></g>' for i, t in enumerate(["▸ Research/Photographs", "▸ Research/Interviews", "▸ Workshop/Rehearsals", "▸ my-video.mp4"])),
    appear("p0", 8) + appear("p1", 16) + "".join(appear(f"r{i}", 24 + i * 8) for i in range(4))))

S["upload"] = ("Upload files from your computer to Arvest", lambda: svg("upload", "Upload files from your computer to Arvest",
    '<text class="h" x="24" y="34">your files</text>'
    + "".join(picture(24 + (i % 2) * 54, 52 + (i // 2) * 44, cls=f"a f{i}") for i in range(4))
    + arrow(140, 100, 300)
    + arvest_box(310, 30, 146, 140, "Arvest · media")
    + "".join(picture(322 + (i % 3) * 42, 64 + (i // 3) * 40, 36, 30, f"a g{i}") for i in range(4)),
    "".join(f"@keyframes f{i}{{0%,{10+i*12}%{{transform:none;opacity:1}}{20+i*12}%{{transform:translate({300-(i%2)*54}px,{(i//2)*0}px) scale(.5);opacity:0}}100%{{opacity:0}}}}.f{i}{{animation-name:f{i}}}" for i in range(4))
    + "".join(appear(f"g{i}", 18 + i * 12) for i in range(4))))

S["link-media"] = ("Link images and videos that are online", lambda: svg("link-media", "Link images and videos that are online",
    '<text class="h" x="24" y="34">online media</text>'
    + "".join(f'<g class="a u{i}"><rect x="24" y="{52+i*28}" width="190" height="20" rx="10" fill="#fff" stroke="{INK}"/>'
              f'<text x="36" y="{66+i*28}">{t}</text></g>' for i, t in enumerate(["https://tile.loc.gov/…v.jpg", "https://youtu.be/…", "https://…/photo.png", "https://peertube…/w/…"]))
    + arrow(224, 100, 300)
    + arvest_box(310, 30, 146, 140, "Arvest · media")
    + "".join(picture(322 + (i % 3) * 42, 64 + (i // 3) * 40, 36, 30, f"a g{i}") for i in range(4)),
    "".join(appear(f"u{i}", 4 + i * 6) for i in range(4)) + "".join(appear(f"g{i}", 34 + i * 10) for i in range(4))))

S["link-manifest"] = ("Add IIIF manifests from libraries and museums", lambda: svg("link-manifest", "Add IIIF manifests from libraries and museums",
    '<text class="h" x="24" y="34">IIIF manifests</text>'
    + "".join(f'<g class="a m{i}"><rect x="{24+i*12}" y="{52+i*12}" width="120" height="70" rx="4" fill="#fff" stroke="{INK}"/>'
              + (f'<text x="{32+i*12}" y="{68+i*12}" style="fill:{PURPLE};font-weight:600">IIIF</text><text class="t" x="{32+i*12}" y="{84+i*12}">Harvard, Bodleian…</text>' if i == 2 else "")
              + '</g>' for i in range(3))
    + arrow(190, 100, 300, "a ar")
    + arvest_box(310, 30, 146, 140, "Arvest · manifests")
    + "".join(doc(322 + i * 42, 66, 34, 44, f"a d{i}") for i in range(3))
    + f'<text class="t a d3" x="322" y="134">+ title, metadata</text>',
    "".join(appear(f"m{i}", 4 + i * 8) for i in range(3)) + appear("ar", 30) + "".join(appear(f"d{i}", 38 + i * 8) for i in range(4))))

S["manifest"] = ("Build a IIIF manifest around an image", lambda: svg("manifest", "Build a IIIF manifest around an image",
    picture(24, 74, 70, 54)
    + arrow(102, 100, 140)
    + f'<g class="a l0"><rect x="148" y="24" width="300" height="152" rx="6" fill="#fff" stroke="{INK}" stroke-width="1.5"/><text x="158" y="40" style="fill:{PURPLE};font-weight:600">Manifest</text><text class="t" x="250" y="40">label, metadata, thumbnail</text></g>'
    + f'<g class="a l1"><rect x="164" y="50" width="268" height="112" rx="5" fill="#f6f9fb" stroke="{INK}"/><text x="174" y="66">Canvas</text><text class="t" x="230" y="66">width × height</text></g>'
    + f'<g class="a l2"><rect x="180" y="76" width="236" height="74" rx="4" fill="#fff" stroke="{MUTED}"/><text x="190" y="92">AnnotationPage › Annotation</text><text class="t" x="190" y="106">motivation: painting</text></g>'
    + picture(330, 98, 64, 46, "a l3"),
    appear("l0", 6) + appear("l1", 18) + appear("l2", 30) + appear("l3", 42)))

# ---------------------------------------------------------------- workflows
S["embeddings"] = ("Embed images and lay them out by similarity", lambda: svg("embeddings", "Embed images and lay them out by similarity",
    '<text class="h" x="24" y="30">images</text><text class="h" x="300" y="30">a map of likeness</text>'
    + f'<rect x="290" y="40" width="166" height="140" rx="6" fill="#fff" stroke="{INK}"/>'
    + "".join(picture(24 + (i % 4) * 40, 44 + (i // 4) * 34, 32, 26, f"a e{i}", [BLUE, "#f2d8e8", "#d9ecd0"][[0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 1, 2][i]]) for i in range(12))
    + "".join(f'<circle class="a c{i}" cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{PURPLE}" stroke-dasharray="4 3"/>' for i, (cx, cy, r) in enumerate([(330, 80, 28), (410, 90, 26), (370, 150, 26)])),
    "".join((lambda i, tx, ty: f"@keyframes e{i}{{0%,{8+i}%{{transform:none}}{34+i}%,90%{{transform:translate({tx}px,{ty}px) scale(.62)}}100%{{transform:none}}}}.e{i}{{animation-name:e{i}}}")
            (i, [(330, 80), (410, 90), (370, 150)][[0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 1, 2][i]][0] - (24 + (i % 4) * 40) - 16 + ((i * 7) % 20) - 10,
             [(330, 80), (410, 90), (370, 150)][[0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 1, 2][i]][1] - (44 + (i // 4) * 34) - 13 + ((i * 5) % 16) - 8) for i in range(12))
    + "".join(appear(f"c{i}", 50 + i * 6, dy=0) for i in range(3))))

S["shots"] = ("Cut a video into shots", lambda: svg("shots", "Cut a video into shots",
    '<text class="h" x="24" y="34">a video</text>'
    + f'<rect x="24" y="48" width="432" height="56" fill="#1d1d1d" rx="4"/>'
    + "".join(f'<rect x="{30+i*35}" y="54" width="29" height="44" rx="2" fill="{[BLUE, BLUE, BLUE, "#f2d8e8", "#f2d8e8", "#d9ecd0", "#d9ecd0", "#d9ecd0", "#d9ecd0", "#f7e7c6", "#f7e7c6", "#f7e7c6"][i]}"/>' for i in range(12))
    + "".join(f'<line class="a k{i}" x1="{x}" y1="42" x2="{x}" y2="110" stroke="{PURPLE}" stroke-width="2.5"/>' for i, x in enumerate([132, 202, 342]))
    + "".join(f'<g class="a s{i}"><rect x="{x}" y="128" width="{w}" height="22" rx="3" fill="#fff" stroke="{INK}"/><text x="{x+6}" y="143">Shot {i+1}</text></g>' for i, (x, w) in enumerate([(26, 102), (136, 62), (206, 132), (346, 108)]))
    + f'<text class="t a s4" x="26" y="172">timed annotations in Arvest: 0.00 – 4.20 s …</text>',
    "".join(appear(f"k{i}", 10 + i * 10, dy=0) for i in range(3)) + "".join(appear(f"s{i}", 44 + i * 6) for i in range(5))))

S["frames"] = ("Sample a video's frames and group them", lambda: svg("frames", "Sample a video's frames and group them",
    f'<rect x="24" y="30" width="432" height="40" fill="#1d1d1d" rx="4"/>'
    + "".join(f'<rect x="{30+i*35}" y="35" width="29" height="30" rx="2" fill="{[BLUE, "#f2d8e8", "#d9ecd0"][i%3]}"/>' for i in range(12))
    + "".join(f'<rect class="a fr{i}" x="{30+i*35}" y="35" width="29" height="30" rx="2" fill="{[BLUE, "#f2d8e8", "#d9ecd0"][i%3]}" stroke="{INK}"/>' for i in range(0, 12, 2))
    + "".join(f'<rect class="a gb{i}" x="{40+i*146}" y="104" width="120" height="70" rx="6" fill="none" stroke="{PURPLE}" stroke-dasharray="4 3"/>' for i in range(3)),
    "".join((lambda i: f"@keyframes fr{i}{{0%,{6+i*2}%{{transform:none}}{30+i*2}%,90%{{transform:translate({40+(i//2%3)*146+12+(i//6)*48-(30+i*35)}px,{88}px)}}100%{{transform:none}}}}.fr{i}{{animation-name:fr{i}}}")(i) for i in range(0, 12, 2))
    + "".join(appear(f"gb{i}", 44 + i * 4, dy=0) for i in range(3))))

S["speech"] = ("Transcribe what is said", lambda: svg("speech", "Transcribe what is said",
    '<text class="h" x="24" y="34">sound</text>'
    + "".join(f'<rect class="a w{i%6}" x="{24+i*8}" y="{80-hh}" width="5" height="{hh*2}" rx="2" fill="{BLUE}" stroke="{INK}" stroke-width=".6"/>'
              for i, hh in enumerate([4, 10, 18, 26, 14, 8, 20, 30, 22, 10, 4, 6, 16, 28, 20, 12, 6, 4, 12, 24, 30, 18, 8, 4, 10, 20, 26, 14, 6, 4, 8, 16, 22, 26, 14, 8, 4, 6, 12, 18, 22, 16, 10, 6, 4, 8, 12, 6, 4, 3, 6, 10, 14, 8]))
    + "".join(f'<g class="a wd{i}"><rect x="{x}" y="124" width="{len(t)*7+14}" height="22" rx="11" fill="#fff" stroke="{INK}"/><text x="{x+7}" y="139">{t}</text></g>'
              for i, (x, t) in enumerate([(24, "le"), (60, "festival"), (148, "ouvre"), (210, "ce"), (246, "soir")]))
    + '<text class="t a wd5" x="24" y="172">each word, timed, as an annotation on the video</text>',
    "".join(f"@keyframes w{i}{{0%,100%{{transform:scaleY(1)}}50%{{transform:scaleY({.4+i*.12})}}}}.w{i}{{animation:w{i} 1.{i+2}s ease-in-out infinite}}" for i in range(6))
    + "".join(appear(f"wd{i}", 16 + i * 9) for i in range(6))))

S["network"] = ("Draw a network from your documents' metadata", lambda: svg("network", "Draw a network from your documents' metadata",
    "".join(f'<line class="a e{i}" x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="{MUTED}" stroke-width="2" stroke-dasharray="200" />'
            for i, (a, b) in enumerate([((120, 100), (60, 50)), ((120, 100), (60, 150)), ((120, 100), (200, 60)), ((200, 60), (300, 50)), ((200, 60), (290, 120)),
                                        ((290, 120), (380, 90)), ((290, 120), (370, 160)), ((380, 90), (430, 50)), ((120, 100), (200, 150)), ((200, 150), (290, 120))]))
    + "".join(f'<g class="a n{i}"><circle cx="{x}" cy="{y}" r="{r}" fill="{f}" stroke="{INK}" stroke-width="1.2"/>{label(x + r + 4, y + 4, t)}</g>'
              for i, (x, y, r, f, t) in enumerate([(120, 100, 14, PURPLE, ""), (60, 50, 8, BLUE, "doc"), (60, 150, 8, BLUE, "doc"), (200, 60, 11, "#fff", ""), (300, 50, 8, BLUE, ""),
                                                   (290, 120, 13, PURPLE, ""), (380, 90, 8, BLUE, ""), (370, 160, 8, BLUE, ""), (430, 50, 8, BLUE, ""), (200, 150, 8, BLUE, "")]))
    + '<text class="h" x="24" y="186">folders, people, places → links</text>',
    "".join(appear(f"n{i}", 4 + i * 4, dy=0) for i in range(10))
    + "".join(f"@keyframes e{i}{{0%,{20+i*4}%{{stroke-dashoffset:200}}{32+i*4}%,92%{{stroke-dashoffset:0}}100%{{stroke-dashoffset:200}}}}.e{i}{{animation-name:e{i}}}" for i in range(10))))

# ---------------------------------------------------------------- exercises
S["search"] = ("Find the words of a closed list in the descriptions", lambda: svg("search", "Find the words of a closed list in the descriptions",
    '<text class="h" x="24" y="30">descriptions</text>'
    + "".join(f'<g><rect x="24" y="{40+i*24}" width="230" height="18" rx="3" fill="#fff" stroke="{LINE}"/><text x="32" y="{53+i*24}">{t}</text>'
              + (highlight(i, w) if w else "") + "</g>"
              for i, (t, w) in enumerate([("Rue Saint-Denis, boutique", (19, 8)), ("Maison et cour, écurie", (10, 4)), ("Terrain, hangar", (9, 6)),
                                          ("Rue du Temple, n° 12", None), ("Atelier de menuiserie", (0, 7)), ("Boutique et magasin", (0, 8))]))
    + arrow(266, 100, 300)
    + "".join(f'<g class="a b{i}"><text x="312" y="{56+i*26}">{t}</text><rect x="380" y="{46+i*26}" width="{n}" height="12" rx="2" fill="{PURPLE}"/></g>'
              for i, (t, n) in enumerate([("cour", 72), ("boutique", 66), ("écurie", 30), ("magasin", 12), ("atelier", 6)])),
    "".join(appear(f"hl{i}", 6 + i * 5, dy=0) for i in range(6)) + "".join(
        f"@keyframes b{i}{{0%,{40+i*5}%{{opacity:0;transform:scaleX(.1)}}{50+i*5}%,92%{{opacity:1;transform:none}}100%{{opacity:0}}}}.b{i}{{animation-name:b{i};transform-origin:left center}}" for i in range(5))))

S["extract"] = ("Turn the notes into a table of people", lambda: svg("extract", "Turn the notes into a table of people",
    f'<rect x="24" y="30" width="190" height="140" rx="4" fill="#fff" stroke="{INK}"/>'
    + "".join(f'<text x="34" y="{50+i*16}" class="t">{t}</text>' for i, t in enumerate(["Intervenant 1, en première", "partie : Nom, qualité : Nivet,", "Thérèse Cécile. État civil :", "mariée. Relations : épouse de", "l'intervenant 2. Intervenant 2…", "Nom, qualité : Nozières,", "Antoine. Profession : …"]))
    + "".join(f'<rect class="a x{i}" x="{x}" y="{y}" width="{w}" height="13" rx="2" fill="{PURPLE}" fill-opacity=".2"/>' for i, (x, y, w) in enumerate([(150, 55, 60), (34, 71, 106), (100, 87, 40), (34, 135, 106)]))
    + arrow(222, 100, 256)
    + f'<rect x="262" y="40" width="196" height="120" rx="4" fill="#fff" stroke="{INK}"/>'
    + "".join(f'<text x="{x}" y="58" style="font-weight:600">{t}</text>' for x, t in zip(COLS, ["name", "status", "role"]))
    + f'<line x1="262" y1="64" x2="458" y2="64" stroke="{INK}"/>'
    + "".join(f'<g class="a rw{i}">' + "".join(f'<text x="{x}" y="{82+i*20}">{t}</text>' for x, t in zip(COLS, row)) + "</g>"
              for i, row in enumerate([("Nivet T.C.", "mariée", "épouse"), ("Nozières A.", "–", "mari"), ("Danton P.", "décédé", "–"), ("Legros L.", "veuf", "–")])),
    "".join(appear(f"x{i}", 6 + i * 8, dy=0) for i in range(4)) + "".join(appear(f"rw{i}", 42 + i * 8) for i in range(4))))

S["compare"] = ("Compare what the card says with what the inventory gives", lambda: svg("compare", "Compare what the card says with what the inventory gives",
    '<text class="h" x="24" y="28">the card</text><text class="h" x="262" y="28">the inventory</text>'
    + f'<rect x="24" y="38" width="200" height="140" rx="4" fill="#fdf8ec" stroke="{INK}"/>'
    + "".join(f'<text x="34" y="{58+i*22}">{t}</text>' for i, t in enumerate(["Nom : ABDON", "Né le : 3 mai 1849", "Carrière : aumônier", "Renseignements : …", "Observations : 1901"]))
    + f'<rect x="262" y="38" width="196" height="140" rx="4" fill="#fff" stroke="{INK}"/>'
    + "".join(f'<g class="a iv{i}"><text x="272" y="{58+i*22}" style="fill:{INK if ok else PURPLE};{"" if ok else "font-weight:600"}">{t}</text></g>'
              for i, (t, ok) in enumerate([("✓ ABDON", True), ("✗ no birth date", False), ("✓ aumônier", True), ("✗ not given", False), ("✓ 1901", True)])),
    "".join(appear(f"iv{i}", 10 + i * 9) for i in range(5))))

S["classify"] = ("Score photographs against a list of labels (zero-shot)", lambda: svg("classify", "Score photographs against a list of labels",
    picture(24, 40, 150, 110)
    + '<text class="t" x="24" y="176">no training: a model that reads text and images (CLIP)</text>'
    + arrow(182, 95, 214)
    + "".join(f'<g><text x="224" y="{50+i*20}">{t}</text><rect class="a bb{i}" x="300" y="{40+i*20}" width="{n}" height="12" rx="2" fill="{PURPLE if i == 0 else BLUE}" stroke="{INK}" stroke-width=".6"/></g>'
              for i, (t, n) in enumerate([("église", 130), ("bâtiment", 70), ("route", 36), ("rivière", 14), ("personne", 8), ("affiche", 4)]))
    + f'<text class="a ok" x="436" y="50" style="fill:{PURPLE};font-weight:600">✓</text>',
    "".join(f"@keyframes bb{i}{{0%,{14+i*3}%{{transform:scaleX(.05)}}{40+i*3}%,92%{{transform:none}}100%{{transform:scaleX(.05)}}}}.bb{i}{{animation-name:bb{i};transform-origin:left center}}" for i in range(6))
    + appear("ok", 56, dy=0)))

S["group"] = ("Group documents that look alike", lambda: svg("group", "Group documents that look alike",
    "".join((doc if i % 2 else (lambda x, y, w, h, cls: picture(x, y, w, h, cls, "#f2d8e8")))(x, y, 30, 38, f"a g{i}") for i, (x, y) in enumerate([(40, 40), (120, 120), (200, 50), (280, 130), (360, 40), (150, 80), (330, 90), (60, 130), (410, 120)]))
    + "".join(f'<rect class="a gr{i}" x="{24+i*148}" y="30" width="136" height="150" rx="8" fill="none" stroke="{PURPLE}" stroke-dasharray="5 4"/>' for i in range(3))
    + "".join(f'<text class="t a gr{i}" x="{34+i*148}" y="174">group {i+1}</text>' for i in range(3)),
    "".join((lambda i, x, y, tx, ty: f"@keyframes g{i}{{0%,10%{{transform:none}}{36+i*2}%,90%{{transform:translate({tx-x}px,{ty-y}px)}}100%{{transform:none}}}}.g{i}{{animation-name:g{i}}}")
            (i, x, y, 40 + (i % 3) * 148 + (i // 3) * 34, 50 + (i // 3) * 40 if False else 60 + (i // 3) * 36)
            for i, (x, y) in enumerate([(40, 40), (120, 120), (200, 50), (280, 130), (360, 40), (150, 80), (330, 90), (60, 130), (410, 120)]))
    + "".join(appear(f"gr{i}", 50 + i * 4, dy=0) for i in range(3))))

S["palette"] = ("Measure the colours of photographs", lambda: svg("palette", "Measure the colours of photographs",
    f'<g><rect x="24" y="36" width="150" height="110" rx="3" fill="#c98b4a" stroke="{INK}"/><rect x="24" y="36" width="150" height="46" fill="#8fb4cf"/>'
    f'<path d="M24 146 L70 96 L110 120 L174 82 L174 146Z" fill="#6b7d3a"/><rect x="96" y="100" width="34" height="30" fill="#b23a2e"/></g>'
    + arrow(182, 90, 214)
    + "".join(f'<rect class="a sw{i}" x="{226+i*46}" y="46" width="40" height="40" rx="4" fill="{c}" stroke="{INK}"/>' for i, c in enumerate(["#8fb4cf", "#c98b4a", "#6b7d3a", "#b23a2e", "#e9dfc9"]))
    + "".join(f'<rect class="a st{i}" x="{226+sum([92,70,40,22,6][:i])}" y="110" width="{w}" height="22" fill="{c}"/>' for i, (w, c) in enumerate(zip([92, 70, 40, 22, 6], ["#8fb4cf", "#c98b4a", "#6b7d3a", "#b23a2e", "#e9dfc9"])))
    + '<text class="t" x="226" y="152">a palette per photograph,</text><text class="t" x="226" y="166">then by year and place</text>',
    "".join(appear(f"sw{i}", 10 + i * 6) for i in range(5)) + "".join(appear(f"st{i}", 46 + i * 4, dy=0) for i in range(5))))

S["words"] = ("What the descriptions say: dates and frequent words", lambda: svg("words", "What the descriptions say",
    '<text class="h" x="24" y="30">titles</text>'
    + "".join(f'<text class="t" x="24" y="{50+i*16}">{t}</text>' for i, t in enumerate(["Abeille et le miel (l'), muet…", "Acier (l'), muet, noir et blanc.", "Agronomie au Maroc (partie 1)…", "Habitat et architecture, 1985", "Jardins du paroxysme (les)…", "Ville nouvelle, Cergy, 1978", "Routes de France, 1974…"]))
    + arrow(232, 100, 262)
    + "".join(f'<text class="a ww{i}" x="{x}" y="{y}" style="font-size:{s}px;fill:{[INK, PURPLE][i % 2]}">{t}</text>'
              for i, (x, y, s, t) in enumerate([(276, 70, 22, "ville"), (360, 60, 14, "muet"), (300, 104, 17, "architecture"), (280, 136, 13, "habitat"), (370, 136, 15, "routes"), (400, 166, 12, "jardins"), (282, 166, 12, "agriculture")])),
    "".join(appear(f"ww{i}", 12 + i * 7) for i in range(7))))


S["describe"] = ("Your documents as a table: change titles, descriptions and data, then write them back", lambda: svg("describe", "Your documents as a table: change titles, descriptions and data, then write them back",
    '<text class="h" x="24" y="34">a table of your documents</text>'
    + f'<rect x="24" y="46" width="250" height="128" rx="4" fill="#fff" stroke="{INK}" stroke-width="1.2"/>'
    + "".join(f'<text x="{x}" y="62" style="font-weight:600">{t}</text>' for x, t in [(32, "title"), (128, "data: year"), (204, "place")])
    + f'<line x1="24" y1="68" x2="274" y2="68" stroke="{INK}"/>'
    + "".join(f'<line x1="24" y1="{90+i*24}" x2="274" y2="{90+i*24}" stroke="{LINE}"/>' for i in range(3))
    + "".join(f'<text x="32" y="{83+i*24}">{t}</text>' for i, t in enumerate(["Interview 1", "Rehearsal 2", "Programme", "Street map"]))
    + "".join(f'<text x="128" y="{83+i*24}" class="a o{i}">{t}</text>' for i, t in enumerate(["", "", "", ""]))
    + "".join(f'<g class="a c{i}"><rect x="122" y="{71+i*24}" width="70" height="18" rx="2" fill="{PURPLE}" fill-opacity=".18"/><text x="128" y="{83+i*24}">{t}</text></g>' for i, t in enumerate(["1995", "2008", "1980", "1827"]))
    + "".join(f'<text x="204" y="{83+i*24}">{t}</text>' for i, t in enumerate(["Lyon", "Paris", "Rennes", "Paris"]))
    + arrow(284, 110, 318, "a ar")
    + arvest_box(326, 30, 132, 140, "Arvest · Data")
    + "".join(f'<g class="a d{i}"><rect x="336" y="{62+i*26}" width="112" height="20" rx="3" fill="#fff" stroke="{MUTED}"/><text x="342" y="{76+i*26}">{t}</text></g>'
              for i, t in enumerate(["year 1995", "year 2008", "year 1980", "year 1827"])),
    "".join(appear(f"c{i}", 8 + i * 8, dy=0) for i in range(4)) + appear("ar", 44, dy=0) + "".join(appear(f"d{i}", 50 + i * 6) for i in range(4))))

S["project"] = ("A project written as JSON, then opened in Arvest", lambda: svg("project", "A project written as JSON, then opened in Arvest",
    '<text class="h" x="24" y="34">project.json</text>'
    + f'<rect x="24" y="46" width="170" height="128" rx="6" fill="#1d1d1d"/>'
    + "".join(f'<text x="{34+ind*10}" y="{64+i*15}" class="a j{i}" style="fill:{col}">{t}</text>' for i, (ind, t, col) in enumerate([
        (0, '{"workspaces": [{', "#ddd"), (1, '"items": [ … ],', BLUE), (1, '"groups": [ … ],', "#f0b8f0"), (1, '"edges": [ … ]', "#ddd"), (0, '}]}', "#ddd")]))
    + arrow(204, 110, 250, "a ar")
    + f'<rect x="258" y="30" width="200" height="144" rx="8" fill="#fff" stroke="{INK}" stroke-width="1.5"/>'
    + f'<text class="t" x="268" y="46">workspace</text>'
    + f'<rect class="a gr" x="266" y="54" width="110" height="58" rx="8" fill="none" stroke="{PURPLE}" stroke-width="2"/>'
    + "".join(picture(274 + i * 50, 62, 40, 32, f"a w{i}") for i in range(2))
    + "".join(picture(274 + i * 50, 124, 40, 32, f"a w{i+2}") for i in range(2))
    + f'<line class="a ln" x1="314" y1="78" x2="324" y2="78" stroke="{INK}" stroke-width="1.5"/>'
    + f'<g class="a nt"><rect x="384" y="62" width="64" height="44" rx="3" fill="#fff6b8" stroke="{INK}"/><text class="t" x="390" y="80">a note</text></g>',
    "".join(appear(f"j{i}", 4 + i * 6, dy=0) for i in range(5)) + appear("ar", 36, dy=0) + "".join(appear(f"w{i}", 42 + i * 5) for i in range(4))
    + appear("gr", 64, dy=0) + appear("ln", 68, dy=0) + appear("nt", 72)))

S["annotations-table"] = ("Annotations to and from a table", lambda: svg("annotations-table", "Annotations to and from a table",
    '<text class="h" x="24" y="34">annotations.csv</text>'
    + f'<rect x="24" y="46" width="200" height="128" rx="4" fill="#fff" stroke="{INK}" stroke-width="1.2"/>'
    + "".join(f'<text x="{x}" y="62" style="font-weight:600">{t}</text>' for x, t in [(32, "region"), (110, "text"), (176, "tags")])
    + f'<line x1="24" y1="68" x2="224" y2="68" stroke="{INK}"/>'
    + "".join(f'<g class="a rw{i}"><text x="32" y="{86+i*24}">{r}</text><text x="110" y="{86+i*24}">{t}</text><text x="176" y="{86+i*24}" style="fill:{PURPLE}">{g}</text></g>'
              for i, (r, t, g) in enumerate([("40,30,80,60", "a face", "person"), ("t=12,18", "the turn", "gesture"), ("150,90,60,40", "a chair", "object"), ("t=40,52", "the fall", "gesture")]))
    + arrow(234, 110, 268, "a ar")
    + f'<rect x="276" y="30" width="182" height="144" rx="8" fill="#fff" stroke="{INK}" stroke-width="1.5"/>'
    + picture(290, 46, 154, 112)
    + "".join(f'<rect class="a bx{i}" x="{x}" y="{y}" width="{w}" height="{h}" fill="{PURPLE}" fill-opacity=".15" stroke="{PURPLE}" stroke-width="1.6"/>'
              for i, (x, y, w, h) in enumerate([(300, 56, 44, 34), (372, 96, 40, 30)])),
    "".join(appear(f"rw{i}", 4 + i * 7) for i in range(4)) + appear("ar", 36, dy=0) + appear("bx0", 44, dy=0) + appear("bx1", 52, dy=0)))



def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (label, make) in S.items():
        (OUT / f"{name}.svg").write_text(make(), encoding="utf-8")
    print(f"{len(S)} schemas in {OUT}")


if __name__ == "__main__":
    sys.exit(main())
