import { account } from "./account.js";
import { t, loc } from "./i18n.js";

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
    ? t("{a} corpora · {b} documents", { a: n.ready, b: nf.format(n.records) })
    : t("{n} corpora proposed · sources being gathered", { n: n.corpora });

function collection_card(c, n) {
    const ready = is_ready(c, n);
    return h("a", { class: "coll-card" + (ready ? "" : " soon"), href: `collection.html?c=${encodeURIComponent(c.id)}` },
        h("div", { class: "coll-top" },
            h("h3", {}, loc(c, "name")),
            ready ? null : h("span", { class: "badge" }, t("In preparation"))),
        h("div", { class: "coll-title" }, loc(c, "title"), c.when ? h("span", { class: "muted" }, ` · ${loc(c, "when")}`) : null),
        h("p", {}, loc(c, "about")),
        h("div", { class: "coll-foot" }, h("span", {}, facts(c, n)), h("span", { class: "muted" }, loc(c, "source"))));
}

function collection_line(c, n) {
    const ready = is_ready(c, n);
    return h("li", {}, h("a", { href: `collection.html?c=${encodeURIComponent(c.id)}`, class: ready ? "" : "soon" },
        h("span", { class: "pl-name" }, h("strong", {}, loc(c, "name")), c.title !== c.name ? h("small", {}, loc(c, "title").split(" · ")[0]) : null),
        h("span", { class: "muted" }, ready ? facts(c, n) : t("in preparation"))));
}

// ---------------------------------------------------------------- notebooks

const media_of = (nb) => loc(nb, "media").split(" · ").map((m) => m.replace(/ \(.*\)$/, ""));

function notebook_card(nb, collections) {
    const coll = nb.collection ? loc(collections.get(nb.collection), "name") ?? nb.collection : null;
    return h("article", { class: "nb-card", id: nb.id },
        h("img", { class: "nb-schema", src: nb.schema, alt: "", loading: "lazy" }),
        h("div", { class: "nb-body" },
            h("div", { class: "nb-tags" },
                h("span", { class: "tag task" }, loc(nb, "task")),
                ...media_of(nb).map((m) => h("span", { class: "tag" }, m)),
                coll ? h("span", { class: "tag coll" }, coll) : null),
            h("h3", {}, loc(nb, "title")),
            h("p", { class: "nb-about" }, inline(loc(nb, "about"))),
            h("ol", { class: "nb-steps" }, ...loc(nb, "steps").map((s) => h("li", {}, s))),
            h("div", { class: "nb-meta" },
                h("span", {}, t("{level} · about {n} min", { level: loc(nb, "level"), n: nb.minutes })),
                h("span", { class: "muted" }, inline(loc(nb, "needs"))),
                nb.credits?.length ? h("span", { class: "nb-credits" }, t("Built with") + " ",
                    ...nb.credits.flatMap((c, i) => [i ? ", " : "", h("a", { href: c.url, target: "_blank", rel: "noopener" }, c.name), ` (${c.by})`])) : null),
            h("div", { class: "nb-actions" },
                h("a", { class: "btn create small", href: nb.colab, target: "_blank", rel: "noopener" }, t("Open in Colab ↗")),
                h("a", { class: "btn ghost small", href: nb.github, target: "_blank", rel: "noopener" }, t("View")),
                h("a", { class: "btn ghost small", href: nb.path, download: `${nb.id}.ipynb` }, t("Download")))));
}

/** One tab per section (notebooks.html#s-<section>, or #<notebook id> opens its tab), and in
 *  the open tab a row of its tasks to narrow it. */
function draw_notebooks(cat, collections) {
    const ids = Object.keys(cat.sections).filter((id) => cat.notebooks.some((nb) => nb.section === id));
    const tabs = new Map();
    let current = null, task = null;

    for (const id of ids) {
        const n = cat.notebooks.filter((nb) => nb.section === id).length;
        const tab = h("button", { class: "tab", type: "button", role: "tab", id: `tab-${id}`, "aria-selected": "false",
            onclick: () => { show(id); history.replaceState(null, "", `#s-${id}`); } },
            loc(cat.sections[id], "title"), h("span", { class: "count" }, String(n)));
        tabs.set(id, tab);
        $("nb-tabs").append(tab);
    }
    $("nb-tabs").addEventListener("keydown", (e) => {
        if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
        const i = ids.indexOf(current) + (e.key === "ArrowRight" ? 1 : -1);
        const next = ids[(i + ids.length) % ids.length];
        show(next);
        tabs.get(next).focus();
    });

    function show(id, focus_nb = null) {
        current = id;
        task = null;
        for (const [k, t] of tabs) {
            t.setAttribute("aria-selected", String(k === id));
            t.tabIndex = k === id ? 0 : -1;
        }
        $("nb-note").textContent = loc(cat.sections[id], "about");
        const list = cat.notebooks.filter((nb) => nb.section === id);
        const tasks = [...new Set(list.map((nb) => loc(nb, "task")))];
        $("nb-filters").replaceChildren(...(tasks.length > 1 ? [
            h("span", { class: "nb-filter-name" }, t("Task")),
            ...tasks.map((t) => h("button", { class: "chip toggle", type: "button", "aria-pressed": "false", "data-v": t,
                onclick: (e) => {
                    task = task === t ? null : t;
                    for (const c of $("nb-filters").querySelectorAll(".chip")) c.setAttribute("aria-pressed", String(c.dataset.v === task));
                    for (const card of $("notebooks").children) card.hidden = !!task && card.dataset.task !== task;
                },
            }, t))] : []));
        $("nb-filters").hidden = tasks.length < 2;
        $("notebooks").setAttribute("aria-labelledby", `tab-${id}`);
        $("notebooks").replaceChildren(...list.map((nb) => {
            const card = notebook_card(nb, collections);
            card.dataset.task = loc(nb, "task");
            if (nb.id === focus_nb) card.classList.add("flash");
            return card;
        }));
        $("nb-empty").hidden = list.length > 0;
        if (focus_nb) document.getElementById(focus_nb)?.scrollIntoView({ block: "center" });
    }

    // notebooks.html#s-<section> opens that tab; #<notebook id> opens its tab and marks its card.
    function follow_hash() {
        const hash = decodeURIComponent(location.hash.slice(1));
        const nb = cat.notebooks.find((x) => x.id === hash);
        if (nb) show(nb.section, nb.id);
        else if (ids.includes(hash.replace(/^s-/, ""))) show(hash.replace(/^s-/, ""));
        else if (!current) show(ids[0]);
    }
    addEventListener("hashchange", follow_hash);
    follow_hash();
}

// ---------------------------------------------------------------- pages

async function start() {
    const page = document.body.dataset.page;
    account($("account"));
    let platform;
    try {
        platform = await json("data/platform.json");
    } catch (e) {
        document.querySelector("main").prepend(h("p", { class: "error" }, t("This page could not be read: reload it.")));
        return;
    }
    const collections = new Map(platform.collections.map((c) => [c.id, c]));

    if (page === "home") {
        $("about").textContent = loc(platform, "about");
        $("nb-about").textContent = loc(platform, "notebooks_about");
        const n = await Promise.all(platform.collections.map(counts));
        $("collections").append(...platform.collections.map((c, i) => collection_line(c, n[i])));
        const cat = await json("notebooks/catalogue.json").catch(() => null);
        for (const [id, s] of Object.entries(cat?.sections ?? {})) {
            const k = cat.notebooks.filter((nb) => nb.section === id).length;
            if (k) $("notebooks").append(h("li", {}, h("a", { href: `notebooks.html#s-${id}` },
                h("strong", {}, loc(s, "title")), h("span", { class: "muted" }, k > 1 ? t("{n} notebooks", { n: k }) : t("1 notebook")))));
        }
    } else if (page === "collections") {
        const n = await Promise.all(platform.collections.map(counts));
        $("collections").append(...platform.collections.map((c, i) => collection_card(c, n[i])));
    } else if (page === "notebooks") {
        try {
            draw_notebooks(await json("notebooks/catalogue.json"), collections);
        } catch (e) {
            $("notebooks").append(h("p", { class: "error" }, t("The notebooks could not be read: reload the page.")));
        }
    }
}

start();
