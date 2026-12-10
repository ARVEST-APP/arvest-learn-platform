// Arvest Learn's pages around the collections: the home page (two overviews), collections.html
// (data/platform.json, each collection in data/collections/<id>/) and notebooks.html
// (notebooks/catalogue.json, written by tools/make_notebooks.py). <body data-page> says which.

const $ = (id) => document.getElementById(id);
function h(tag, attrs = {}, ...kids) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
        if (v == null || v === false) continue;
        if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
        else if (k === "class") el.className = v;
        else el.setAttribute(k, v === true ? "" : v);
    }
    for (const kid of kids.flat()) if (kid != null && kid !== false) el.append(kid);
    return el;
}
const nf = new Intl.NumberFormat("fr-FR");
/** The notebooks' short markdown: *italics* and [links](…) (as text). */
const inline = (text) => text.replace(/\[([^\]]+)\]\([^)]+\)/g, "$1").split(/\*([^*]+)\*/).map((part, i) => (i % 2 ? h("em", {}, part) : part));
const json = (url) => fetch(url).then((r) => (r.ok ? r.json() : Promise.reject(new Error(`${url}: ${r.status}`))));

// ---------------------------------------------------------------- collections

/** A collection's counts: its corpora, those built, their documents. */
async function counts(c) {
    try {
        const [built, cfg] = await Promise.all([
            fetch(`data/collections/${c.id}/corpus/index.json`).then((r) => (r.ok ? r.json() : {})),
            json(`data/collections/${c.id}/corpora.json`),
        ]);
        const ready = Object.values(built);
        return { corpora: cfg.corpora.length, ready: ready.length, records: ready.reduce((n, b) => n + (b.records ?? 0), 0) };
    } catch (e) {
        return null;
    }
}

const is_ready = (c, n) => c.status === "ready" || (n?.ready ?? 0) > 0;
const facts = (c, n) => !n ? "" : is_ready(c, n)
    ? `${n.ready} corpora · ${nf.format(n.records)} documents`
    : `${n.corpora} corpora proposed · sources being gathered`;

function collection_card(c, n) {
    const ready = is_ready(c, n);
    return h("a", { class: "coll-card" + (ready ? "" : " soon"), href: `collection.html?c=${encodeURIComponent(c.id)}` },
        h("div", { class: "coll-top" },
            h("h3", {}, c.name),
            ready ? null : h("span", { class: "badge" }, "In preparation")),
        h("div", { class: "coll-title" }, c.title, c.when ? h("span", { class: "muted" }, ` · ${c.when}`) : null),
        h("p", {}, c.about),
        h("div", { class: "coll-foot" }, h("span", {}, facts(c, n)), h("span", { class: "muted" }, c.source)));
}

function collection_line(c, n) {
    const ready = is_ready(c, n);
    return h("li", {}, h("a", { href: `collection.html?c=${encodeURIComponent(c.id)}`, class: ready ? "" : "soon" },
        h("span", { class: "pl-name" }, h("strong", {}, c.name), c.title !== c.name ? h("small", {}, c.title.split(" · ")[0]) : null),
        h("span", { class: "muted" }, ready ? facts(c, n) : "in preparation")));
}

// ---------------------------------------------------------------- notebooks

const FILTERS = [["task", "Task"], ["media", "Media"], ["collection", "Collection"]];
const media_of = (nb) => nb.media.split(" · ").map((m) => m.replace(/ \(.*\)$/, ""));

function notebook_card(nb, collections) {
    const coll = nb.collection ? collections.get(nb.collection)?.name ?? nb.collection : null;
    return h("article", { class: "nb-card", id: nb.id },
        h("img", { class: "nb-schema", src: nb.schema, alt: "", loading: "lazy" }),
        h("div", { class: "nb-body" },
            h("div", { class: "nb-tags" },
                h("span", { class: "tag task" }, nb.task),
                ...media_of(nb).map((m) => h("span", { class: "tag" }, m)),
                coll ? h("span", { class: "tag coll" }, coll) : null),
            h("h3", {}, nb.title),
            h("p", { class: "nb-about" }, inline(nb.about)),
            h("ol", { class: "nb-steps" }, ...nb.steps.map((s) => h("li", {}, s))),
            h("div", { class: "nb-meta" },
                h("span", {}, `${nb.level} · about ${nb.minutes} min`),
                h("span", { class: "muted" }, inline(nb.needs))),
            h("div", { class: "nb-actions" },
                h("a", { class: "btn create small", href: nb.colab, target: "_blank", rel: "noopener" }, "Open in Colab ↗"),
                h("a", { class: "btn ghost small", href: nb.github, target: "_blank", rel: "noopener" }, "View"),
                h("a", { class: "btn ghost small", href: nb.path, download: `${nb.id}.ipynb` }, "Download"))));
}

function draw_notebooks(cat, collections) {
    const chosen = Object.fromEntries(FILTERS.map(([k]) => [k, new Set()]));
    const values = (nb, k) => (k === "media" ? media_of(nb) : [nb[k] ?? "—"]);
    const label = (k, v) => (k === "collection" ? collections.get(v)?.name ?? (v === "—" ? "None" : v) : v);

    const bar = $("nb-filters");
    for (const [k, title] of FILTERS) {
        const all = [...new Set(cat.notebooks.flatMap((nb) => values(nb, k)))];
        bar.append(h("div", { class: "nb-filter" }, h("span", { class: "nb-filter-name" }, title),
            ...all.map((v) => h("button", {
                class: "chip toggle", type: "button", "aria-pressed": "false", "data-k": k, "data-v": v,
                onclick: (e) => {
                    const on = !chosen[k].has(v);
                    on ? chosen[k].add(v) : chosen[k].delete(v);
                    e.currentTarget.setAttribute("aria-pressed", String(on));
                    apply();
                },
            }, label(k, v)))));
    }

    const sections = [];
    for (const [id, s] of Object.entries(cat.sections)) {
        const list = cat.notebooks.filter((nb) => nb.section === id);
        if (!list.length) continue;
        const cards = list.map((nb) => [nb, notebook_card(nb, collections)]);
        const el = h("section", { class: "nb-section", id: `s-${id}` },
            h("h2", { class: "section-title" }, s.title, h("span", { class: "count" }, String(list.length))),
            h("p", { class: "section-note" }, s.about),
            h("div", { class: "nb-grid" }, cards.map(([, c]) => c)));
        sections.push({ el, cards });
        $("notebooks").append(el);
    }

    function apply() {
        let shown = 0;
        for (const { el, cards } of sections) {
            let n = 0;
            for (const [nb, card] of cards) {
                const ok = FILTERS.every(([k]) => !chosen[k].size || values(nb, k).some((v) => chosen[k].has(v)));
                card.hidden = !ok;
                n += ok;
            }
            el.hidden = !n;
            shown += n;
        }
        $("nb-empty").hidden = shown > 0;
    }

    // notebooks.html#<id>: the notebook (or section) a link points to.
    const target = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (target) {
        if (target.classList.contains("nb-card")) target.classList.add("flash");
        target.scrollIntoView({ block: target.classList.contains("nb-card") ? "center" : "start" });
    }
}

// ---------------------------------------------------------------- pages

async function start() {
    const page = document.body.dataset.page;
    let platform;
    try {
        platform = await json("data/platform.json");
    } catch (e) {
        document.querySelector("main").prepend(h("p", { class: "error" }, "This page could not be read: reload it."));
        return;
    }
    const collections = new Map(platform.collections.map((c) => [c.id, c]));

    if (page === "home") {
        $("about").textContent = platform.about;
        $("nb-about").textContent = platform.notebooks_about;
        const n = await Promise.all(platform.collections.map(counts));
        $("collections").append(...platform.collections.map((c, i) => collection_line(c, n[i])));
        const cat = await json("notebooks/catalogue.json").catch(() => null);
        for (const [id, s] of Object.entries(cat?.sections ?? {})) {
            const k = cat.notebooks.filter((nb) => nb.section === id).length;
            if (k) $("notebooks").append(h("li", {}, h("a", { href: `notebooks.html#s-${id}` },
                h("strong", {}, s.title), h("span", { class: "muted" }, `${k} notebook${k > 1 ? "s" : ""}`))));
        }
    } else if (page === "collections") {
        const n = await Promise.all(platform.collections.map(counts));
        $("collections").append(...platform.collections.map((c, i) => collection_card(c, n[i])));
    } else if (page === "notebooks") {
        try {
            draw_notebooks(await json("notebooks/catalogue.json"), collections);
        } catch (e) {
            $("notebooks").append(h("p", { class: "error" }, "The notebooks could not be read: reload the page."));
        }
    }
}

start();
