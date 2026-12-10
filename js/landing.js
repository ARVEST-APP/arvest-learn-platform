// Arvest Learn's landing page: the collections (data/platform.json, each with its own
// data/collections/<id>/) and the notebooks, opened in Google Colab.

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

/** A notebook's Colab and GitHub addresses: its own, or from its path in this repository. */
function notebook_links(nb, repo) {
    if (nb.colab) return { colab: nb.colab, github: nb.github };
    return {
        colab: `https://colab.research.google.com/github/${repo}/blob/main/${nb.path}`,
        github: `https://github.com/${repo}/blob/main/${nb.path}`,
    };
}

async function collection_card(c) {
    let counts = null;
    try {
        const [built, cfg] = await Promise.all([
            fetch(`data/collections/${c.id}/corpus/index.json`).then((r) => (r.ok ? r.json() : {})),
            fetch(`data/collections/${c.id}/corpora.json`).then((r) => r.json()),
        ]);
        const ready = Object.values(built);
        counts = { corpora: cfg.corpora.length, ready: ready.length, records: ready.reduce((n, b) => n + (b.records ?? 0), 0) };
    } catch (e) { /* the card says less */ }
    const ready = c.status === "ready" && counts?.ready;
    const facts = counts
        ? ready ? `${counts.ready} corpora · ${nf.format(counts.records)} documents` : `${counts.corpora} corpora proposed · sources being gathered`
        : "";
    return h("a", { class: "coll-card" + (ready ? "" : " soon"), href: `collection.html?c=${encodeURIComponent(c.id)}` },
        h("div", { class: "coll-top" },
            h("h3", {}, c.name),
            ready ? null : h("span", { class: "badge" }, "In preparation")),
        h("div", { class: "coll-title" }, c.title, c.when ? h("span", { class: "muted" }, ` · ${c.when}`) : null),
        h("p", {}, c.about),
        h("div", { class: "coll-foot" }, h("span", {}, facts), h("span", { class: "muted" }, c.source)));
}

function notebook_row(nb, repo) {
    const { colab, github } = notebook_links(nb, repo);
    const coll = nb.collection ? h("span", { class: "badge" }, nb.collection) : null;
    return h("div", { class: "nb-row" },
        h("div", { class: "nb-text" }, h("div", { class: "nb-title" }, nb.title, coll), h("div", { class: "nb-about" }, nb.about)),
        h("div", { class: "nb-actions" },
            h("a", { class: "btn create small", href: colab, target: "_blank", rel: "noopener" }, "Open in Colab ↗"),
            h("a", { class: "btn ghost small", href: github, target: "_blank", rel: "noopener" }, "View")));
}

async function start() {
    let platform;
    try {
        platform = await (await fetch("data/platform.json")).json();
    } catch (e) {
        $("collections").append(h("p", {}, "The collections could not be read: reload the page."));
        return;
    }
    $("about").textContent = platform.about;
    $("collections").append(...(await Promise.all(platform.collections.map(collection_card))));
    const sections = new Map();
    for (const nb of platform.notebooks) {
        if (!sections.has(nb.section)) sections.set(nb.section, []);
        sections.get(nb.section).push(nb);
    }
    for (const [name, list] of sections) {
        $("notebooks").append(h("div", { class: "nb-section" }, h("h3", {}, name), ...list.map((nb) => notebook_row(nb, platform.repo))));
    }
}

start();
