"""The encyclopedia of Arvest Learn's guides, from the Arvest playground's own help.

    python3 -I tools/build_encyclopedia.py --refresh <arvest-playground checkout>   # copy its help
    python3 -I tools/build_encyclopedia.py                                         # build

The playground's help (src/lib/assets/*_encyclopedia.json, written by its tools/encyclopedia/)
is copied to sources/guides/playground/, with the commit it comes from. The build keeps what a
public build of Arvest shows: an entry that needs a feature switched off there (release_switches.js:
not built, off in builds, or served by the playground server, never deployed) is left out, or
keeps its note when it has one; answers written in parts keep the parts a public build shows.

The French is in sources/guides/encyclopedia.fr.json, keyed by the English text of each section
title, description, question and answer. A text with no French is listed when building and
shown in English; the browser check fails on it, so a refresh shows what to translate.
Writes data/guides/encyclopedia.json.
"""
import argparse
import json
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "sources" / "guides" / "playground"
FR = ROOT / "sources" / "guides" / "encyclopedia.fr.json"
OUT = ROOT / "data" / "guides" / "encyclopedia.json"

# The help's five parts, in the order the encyclopedia shows them.
PARTS = [
    ("general", "Arvest", "Arvest"),
    ("documents", "Documents", "Documents"),
    ("doc_editor", "The document editor", "L'éditeur de documents"),
    ("workspace_browser", "Projects", "Projets"),
    ("workspace", "The project editor", "L'éditeur de projets"),
]

# What a public build lacks (the playground's src/lib/scripts/release_switches.js): its
# NOT_BUILT, OFF_IN_BUILDS and SERVED_BY_PLAYGROUND_SERVER lists. Refreshing prints the
# lists as the playground has them now, to compare.
OFF = {
    # not built
    "audio_descriptors", "annotation_download", "iiif_collection", "gephi_links",
    # off in builds
    "sharing", "groups", "community", "profiles", "admin", "mobile", "chrome", "timeline_object",
    "terms", "rename", "document_page", "gephi", "data_abstraction", "connectors",
    # served by the playground server
    "spotlight", "admin_figures", "peertube_accounts", "sources", "schemas", "empty_folders",
    "blueprints", "kinds", "roles", "birds", "wikidata_search",
}


def available(name):
    return name not in OFF


def shown(text):
    """A text as a public build shows it (as_shown() in release_switches.js)."""
    if isinstance(text, list):
        return "".join(p if isinstance(p, str) else (p["text"] if available(p["needs"]) else p.get("otherwise", "")) for p in text)
    return text


def lacks(entry):
    return bool(entry.get("needs")) and not available(entry["needs"])


def left_out(entry):
    return bool(entry.get("shown_with")) and not available(entry["shown_with"])


def refresh(checkout):
    checkout = pathlib.Path(checkout).expanduser().resolve()
    assets = checkout / "src" / "lib" / "assets"
    SRC.mkdir(parents=True, exist_ok=True)
    for part, _, _ in PARTS:
        shutil.copyfile(assets / f"{part}_encyclopedia.json", SRC / f"{part}_encyclopedia.json")
    commit = subprocess.run(["git", "-C", str(checkout), "log", "-1", "--format=%H %cs"], capture_output=True, text=True).stdout.strip()
    (SRC / "FROM.txt").write_text(f"ARVEST-APP/arvest-playground {commit}\n", encoding="utf-8")
    switches = (checkout / "src" / "lib" / "scripts" / "release_switches.js").read_text(encoding="utf-8")
    names = set(re.findall(r'^\s+"?(\w+)"?[,:]', switches.split("export function available")[0], re.M))
    if names - OFF:
        print("Switched off in the playground, not in OFF here (check):", ", ".join(sorted(names - OFF)))
    if OFF - names:
        print("In OFF here, no longer in the playground's lists (check):", ", ".join(sorted(OFF - names)))
    print(f"Copied the help of {commit}")


def build():
    fr = json.loads(FR.read_text(encoding="utf-8")) if FR.exists() else {}
    missing = []

    def french(text):
        if text in fr:
            return fr[text]
        missing.append(text)
        return None

    parts = []
    for part, en_title, fr_title in PARTS:
        data = json.loads((SRC / f"{part}_encyclopedia.json").read_text(encoding="utf-8"))
        sections = []
        for s in data["sections"]:
            if left_out(s) or lacks(s):
                continue
            items = []
            for it in s["items"]:
                if left_out(it) or (lacks(it) and not it.get("note")):
                    continue
                label, html = shown(it["item_label"]), shown(it["item_content"])
                if label == "list" or html == "list":
                    continue   # a placeholder the playground fills in itself
                note = it.get("note") if lacks(it) else None
                item = {"q": label, "a": html}
                if note:
                    item["note"] = note
                item["fr"] = {k: f for k, v in item.items() if (f := french(v)) is not None}
                items.append(item)
            if items:
                sec = {"title": s["section_label"], "about": s.get("section_description", "")}
                sec["fr"] = {k: f for k, v in sec.items() if v and (f := french(v)) is not None}
                sections.append({**sec, "items": items, "id": s.get("id")})
        parts.append({"id": part, "title": en_title, "fr": {"title": fr_title}, "sections": sections})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    origin = (SRC / "FROM.txt").read_text(encoding="utf-8").strip()
    OUT.write_text(json.dumps({"from": origin, "parts": parts}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    n = sum(len(s["items"]) for p in parts for s in p["sections"])
    print(f"{n} entries in {sum(len(p['sections']) for p in parts)} sections; {len(missing)} texts with no French")
    return missing


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refresh", metavar="CHECKOUT", help="copy the help of this arvest-playground checkout first")
    ap.add_argument("--missing", metavar="FILE", help="write the texts with no French to this JSON file")
    args = ap.parse_args()
    if args.refresh:
        refresh(args.refresh)
    missing = build()
    if args.missing:
        pathlib.Path(args.missing).write_text(json.dumps(missing, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
