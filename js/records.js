// A collection's records as Arvest documents: their images' and pages' addresses, the folder
// they go to, and the document made from one. Shared by the collection page (app.js) and the
// list page (import.js), so a record becomes the same document from either.
//
// A record is what tools/build_*.py write (short keys: i id, a finding aid, t title, d date,
// c call number, p arrangement, g places, h people, s subjects, n note, m images, tn thumbnail,
// v video, u its page), plus `k` (its corpus) and `key` (catalogue.js).
import { MAX_IMAGES } from "./arvest.js";
import { t, loc } from "./i18n.js";

/** An address Arvest's server can read: images served by this site are given in full. */
export const absolute = (url) => new URL(url, globalThis.location?.href ?? "http://localhost/").href;
/** Where a video record plays (YouTube, PeerTube): the name of the site. */
export const video_site = (r) => (/youtu\.?be/.test(r.v) ? "YouTube" : "PeerTube");
/** A record's identifier in its collection: its finding aid and its id ("FRAN_IR_058572/d_1"), or its id. */
export const record_id = (r) => (r.a ? `${r.a}/${r.i}` : r.i);

// The pages of a dossier. Most records list their images. Some link only the first one
// (corpora.json `pages`), and the next ones are found by asking for them, one at a time, as a
// reader turning pages would:
//   "page-number"  ET001_0449_01P001_L -> …P002_L, …P003_L (the 1751 inventories)
//   "sequence"     FRAN_0451_000008_L -> …000009_L…, never past the next dossier's first (`b`)
// A page that does not load ends the dossier. What is known is kept for the visit.
const PAGE_GAP_MS = 120;

/** Loads one image in the browser: true when it is there. */
function image_exists(url) {
    return new Promise((resolve) => {
        const img = new Image();
        img.onload = () => resolve(img.naturalWidth > 0);
        img.onerror = () => resolve(false);
        img.src = url;
    });
}

export class Collection {
    /** @param {string} id  data/collections/<id>/   @param {object} config  its corpora.json */
    constructor(id, config) {
        this.id = id;
        this.config = config;
        this.pages_known = new Map();   // record key -> { count, ended }
    }

    corpus_of(k) {
        return this.config.corpora.find((c) => c.id === k);
    }

    /** An address template: a corpus's own, else its collection's. */
    tpl(k, key) {
        return this.corpus_of(k)?.[key] ?? this.config[key];
    }

    image_url(name, k) {
        return /^https?:/.test(name) ? name : (k ? this.tpl(k, "image_url") : this.config.image_url).replace("{name}", name);
    }

    /** The record's page at its source (a record made from an image range: its image). */
    record_url(r) {
        return r.u ? r.u : r.a ? this.tpl(r.k, "record_url").replace("{ir}", r.a).replace("{id}", r.i) : this.image_url(r.m[0], r.k);
    }

    /** Where its documents go in the account's Documents: one folder per corpus, inside one for
     *  the collection. A "/" in a corpus's title would make a subfolder: it becomes a dash. */
    folder(c) {
        return `${this.config.folder ?? this.config.name}/${c.title.replace(/\//g, "-")}`;
    }

    paged(r) {
        return !!(r.m?.length === 1 && this.corpus_of(r.k)?.pages);
    }

    /** The name of image `n` (0 = the first) of record `r`, or null past its end. */
    nth_image(r, n) {
        if (n < r.m.length) return r.m[n];
        const mode = this.corpus_of(r.k)?.pages;
        if (!mode || r.m.length !== 1) return null;
        if (r.b != null && n >= r.b) return null;
        const first = r.m[0];
        const m = mode === "page-number" ? first.match(/^(.*P)(\d+)(_L)$/) : first.match(/^(.*_)(\d+)(_L)$/);
        if (!m) return null;
        const next = String(Number(m[2]) + n).padStart(m[2].length, "0");
        return m[1] + next + m[3];
    }

    known(r) {
        if (!this.paged(r)) return { count: r.m?.length ?? 0, ended: true };
        return this.pages_known.get(r.key) ?? { count: 1, ended: r.b === 1 };
    }

    /** The images of a record, its following pages found one at a time (at most `max`). */
    async all_images(r, max, on_count = () => {}) {
        if (!this.paged(r)) return r.m.slice(0, max).map((name) => this.image_url(name, r.k));
        let k = this.known(r);
        const urls = [];
        for (let n = 0; n < max; n++) {
            const name = this.nth_image(r, n);
            if (!name) { k = { count: n, ended: true }; break; }
            if (n >= k.count) {
                if (k.ended) break;
                if (n > 0) await new Promise((res) => setTimeout(res, PAGE_GAP_MS));
                if (!(await image_exists(this.image_url(name, r.k)))) { k = { count: n, ended: true }; break; }
                k = { count: n + 1, ended: false };
            }
            urls.push(this.image_url(name, r.k));
            on_count(urls.length);
        }
        this.pages_known.set(r.key, k);
        return urls;
    }

    /** What arvest.add_document() makes of a record: its images (or video), title, description,
     *  folder, page and archival description. */
    async document(r, on_step = () => {}) {
        const c = this.corpus_of(r.k);
        const config = this.config;
        // A video record: Arvest's server makes the video document from its YouTube or PeerTube address.
        const images = r.v ? [] : (await this.all_images(r, MAX_IMAGES, (n) => this.paged(r) && on_step(t("Finding its pages on the site of {src}: {n}…", { src: loc(config, "source"), n })))).map(absolute);
        const aid_title = r.a ? c.irs.find((i) => i.id === r.a)?.title ?? r.a : "";
        return {
            title: r.t,
            description: [r.c, r.d, c.title].filter(Boolean).join(" · "),
            images,
            video: r.v ?? null,
            thumbnail: r.v ? absolute(r.tn ?? r.m[0]) : images[0],
            homepage: this.record_url(r),
            folder: this.folder(c),
            attribution: c.attribution ?? config.attribution,
            metadata: [
                ["Cote", r.c], ["Date", r.d], ["Corpus", c.title],
                ["Instrument de recherche", r.a ? `${aid_title} (${r.a})` : ""], ["Classement", r.p?.join(" › ")],
                ["Lieux", r.g?.join(" ; ")], ["Personnes", r.h?.join(" ; ")], ["Sujets", r.s?.join(" ; ")],
                ["Note", r.n], ["Notice", this.record_url(r)], ["Source", config.source_note], ["Droits", c.rights],
            ],
        };
    }
}
