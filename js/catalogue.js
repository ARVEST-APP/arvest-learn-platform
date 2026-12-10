// The records of the corpora loaded so far, and the questions asked of them: which match the
// search and the filters, in what order, and how many each filter value would give.
// No DOM here (tests: tests/catalogue.test.mjs).
//
// A record is what tools/build_data.py writes (short keys, see there), plus:
//   k   its corpus's id        o   its place in archival order
//   key a unique key           _t  its text, folded (lower case, no accents), for the search

/** Lower case, no accents, single spaces: "Église  Saint-Éloi" -> "eglise saint-eloi". */
export function fold(text) {
    return String(text ?? "")
        .normalize("NFD")
        .replace(/[̀-ͯ]/g, "")
        .toLowerCase()
        .replace(/\s+/g, " ")
        .trim();
}

/** The words of a search, folded; quoted parts stay whole ("porte cochère"). */
export function words(query) {
    const out = [];
    const re = /"([^"]+)"|(\S+)/g;
    let m;
    const q = fold(query);
    while ((m = re.exec(q))) out.push((m[1] ?? m[2]).trim());
    return out.filter(Boolean);
}

// The filters a record can be narrowed by. `levels` are the steps of its finding aid's tree
// (département, commune…), offered when one corpus is chosen.
export const FACETS = [
    { id: "corpus", label: "Corpus", values: (r) => [r.k] },
    { id: "aid", label: "Finding aid", values: (r) => [r.a] },
    { id: "l0", label: "Level 1", level: 0, values: (r) => (r.p?.[0] != null ? [r.p[0]] : []) },
    { id: "l1", label: "Level 2", level: 1, values: (r) => (r.p?.[1] != null ? [r.p[1]] : []) },
    { id: "l2", label: "Level 3", level: 2, values: (r) => (r.p?.[2] != null ? [r.p[2]] : []) },
    { id: "place", label: "Places", values: (r) => r.g ?? [] },
    { id: "person", label: "People", values: (r) => r.h ?? [] },
    { id: "subject", label: "Subjects", values: (r) => r.s ?? [] },
];

export class Catalogue {
    constructor() {
        this.records = [];
        this.loaded = new Map();   // corpus id -> { finding_aids, missing, count }
    }

    /** Adds a corpus's data (data/corpus/<id>.json). Adding it twice does nothing. */
    add(corpus_id, data) {
        if (this.loaded.has(corpus_id)) return;
        const start = this.records.length;
        (data.records ?? []).forEach((r, n) => {
            r.k = corpus_id;
            r.o = start + n;
            r.key = `${corpus_id}:${r.a}:${r.i}:${n}`;
            r._t = fold([r.t, r.d, r.c, r.n, ...(r.p ?? []), ...(r.g ?? []), ...(r.h ?? []), ...(r.s ?? []), r.a].join(" "));
            this.records.push(r);
        });
        this.loaded.set(corpus_id, {
            images: (data.records ?? []).some((r) => r.m?.length),
            finding_aids: data.finding_aids ?? [],
            missing: data.missing ?? [],
            count: (data.records ?? []).length,
        });
    }

    get(key) {
        return this.records.find((r) => r.key === key) ?? null;
    }

    /**
     * The records that match, and the count of each filter value among the records that match
     * every *other* filter (so a value's count says what choosing it would give).
     *
     * @param {{ corpora: string[], text?: string, filters?: Record<string, string[]>,
     *           years?: [number|null, number|null], images_only?: boolean,
     *           sort?: "order"|"date"|"title" }} q
     * @returns {{ items: object[], counts: Record<string, Map<string, number>>, total_in_corpora: number }}
     */
    query(q) {
        const corpora = new Set(q.corpora ?? []);
        const terms = words(q.text ?? "");
        const filters = Object.entries(q.filters ?? {}).filter(([, v]) => v?.length);
        const chosen = Object.fromEntries(filters.map(([id, v]) => [id, new Set(v)]));
        const facet_of = Object.fromEntries(FACETS.map((f) => [f.id, f]));
        const [from, to] = q.years ?? [null, null];
        const counts = Object.fromEntries(FACETS.map((f) => [f.id, new Map()]));
        const items = [];
        let total_in_corpora = 0;

        for (const r of this.records) {
            if (!corpora.has(r.k)) continue;
            total_in_corpora += 1;
            // Search, dates and images narrow everything: they are not counted as filters.
            // "Images only" leaves alone the corpora that have none online (their records are all there is).
            if (q.images_only && !r.m?.length && this.loaded.get(r.k)?.images) continue;
            if (terms.length && !terms.every((w) => r._t.includes(w))) continue;
            if (from != null || to != null) {
                if (!r.y) continue;
                if (from != null && r.y[1] < from) continue;
                if (to != null && r.y[0] > to) continue;
            }
            // The filters this record fails: none -> a result; one -> counted for that one only.
            const failed = [];
            for (const [id] of filters) {
                if (!facet_of[id].values(r).some((v) => chosen[id].has(v))) {
                    failed.push(id);
                    if (failed.length > 1) break;
                }
            }
            if (failed.length > 1) continue;
            for (const f of FACETS) {
                if (failed.length && failed[0] !== f.id) continue;
                const seen = new Set(f.values(r));
                for (const v of seen) counts[f.id].set(v, (counts[f.id].get(v) ?? 0) + 1);
            }
            if (!failed.length) items.push(r);
        }

        const by_title = (a, b) => a.t.localeCompare(b.t, "fr", { numeric: true });
        if (q.sort === "title") items.sort((a, b) => by_title(a, b) || a.o - b.o);
        else if (q.sort === "date") items.sort((a, b) => (a.y?.[0] ?? 1e9) - (b.y?.[0] ?? 1e9) || a.o - b.o);
        else items.sort((a, b) => a.o - b.o);
        return { items, counts, total_in_corpora };
    }

    /** [first, last] year among the records of these corpora, or null. */
    year_span(corpora) {
        const set = new Set(corpora);
        let lo = Infinity, hi = -Infinity;
        for (const r of this.records) {
            if (!set.has(r.k) || !r.y) continue;
            if (r.y[0] < lo) lo = r.y[0];
            if (r.y[1] > hi) hi = r.y[1];
        }
        return lo === Infinity ? null : [lo, hi];
    }
}
