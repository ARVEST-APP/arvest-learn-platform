// The page: corpora on the left (ticked ones are browsed), filters under them, the documents
// in a grid, one opened in a card over the grid, and the visitor's Arvest account at the top.
// Questions and messages are Arvest's dialogs (dialog.js: ask, tell), never the browser's;
// menus and tips are drawn here too.
import { Catalogue, FACETS, SORTERS, fold } from "./catalogue.js";
import { Arvest, ArvestError, MAX_IMAGES, arvest_target, clip } from "./arvest.js";

const PER_PAGE = 48;
const FACET_SHOWN = 8;
const MAX_BATCH = 50;
const BIG_KB = 20000;       // corpora this big are not ticked at first (the ecclesiastics: 31 MB)
const SORTS = [
    ["order", "Archival order"],
    ["date", "Date"],
    ["title", "Title"],
    ["call", "Call number"],
];

const $ = (id) => document.getElementById(id);
function h(tag, attrs = {}, ...kids) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs ?? {})) {
        if (v == null || v === false) continue;
        if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
        else if (k === "class") e.className = v;
        else if (k === "dataset") Object.assign(e.dataset, v);
        else if (k in e && typeof v !== "string") e[k] = v;
        else e.setAttribute(k, v === true ? "" : v);
    }
    for (const kid of kids.flat()) if (kid != null && kid !== false) e.append(kid.nodeType ? kid : String(kid));
    return e;
}
const nf = new Intl.NumberFormat("fr-FR");

// ------------------------------------------------------------------ state

const catalogue = new Catalogue();
const arvest = new Arvest(arvest_target());
// The collection shown: collection.html?c=<id>, its files in data/collections/<id>/.
const COLLECTION = (new URLSearchParams(location.search).get("c") ?? "pictoria").replace(/[^a-z0-9-]/g, "");
const BASE = `data/collections/${COLLECTION}/`;
let config = null;       // <BASE>corpora.json
let built = {};          // <BASE>corpus/index.json: the corpora whose data is here
const loading = new Map();   // corpus id -> "loading" | "ready" | "error"
const state = {
    corpora: new Set(),
    text: "",
    filters: {},         // facet id -> [values]
    years: [null, null],
    images_only: true,
    sort: "order",
    dir: "asc",
    view: "grid",        // "grid" | "list"
    anchor: null,        // the last record clicked: Shift-click chooses from it to the one clicked
    page: 0,
    open: null,          // key of the record shown in the card
    image: 0,            // its image shown
    picked: new Set(),   // keys chosen for "Add to Arvest"
    expanded: new Set(), // facets showing all their values
    facet_find: {},      // facet id -> text typed in its find box
};
const folds = { corpora: true, filters: false };   // open on load: the corpora, not the filters
const added = new Map();     // record key -> Arvest document id (this visit)
let adding = null;           // { keys, done, step } while documents are being made

const corpus_of = (id) => config.corpora.find((c) => c.id === id);

// ------------------------------------------------------------------ the pages of a dossier
// Most records list their images. Some link only the first one (corpora.json `pages`), and the
// next ones are found by asking for them, one at a time, as a reader turning pages would:
//   "page-number"  ET001_0449_01P001_L -> …P002_L, …P003_L (the 1751 inventories)
//   "sequence"     FRAN_0451_000008_L -> …000009_L…, never past the next dossier's first (`b`)
// A page that does not load ends the dossier. What is known is kept for the visit.
const PAGE_GAP_MS = 120;
const pages_known = new Map();   // record key -> { count, ended }

function paged(r) {
    return !!(r.m?.length === 1 && corpus_of(r.k)?.pages);
}

/** The name of image `n` (0 = the first) of record `r`, or null past its end. */
function nth_image(r, n) {
    if (n < r.m.length) return r.m[n];
    const mode = corpus_of(r.k)?.pages;
    if (!mode || r.m.length !== 1) return null;
    if (r.b != null && n >= r.b) return null;
    const first = r.m[0];
    const m = mode === "page-number" ? first.match(/^(.*P)(\d+)(_L)$/) : first.match(/^(.*_)(\d+)(_L)$/);
    if (!m) return null;
    const next = String(Number(m[2]) + n).padStart(m[2].length, "0");
    return m[1] + next + m[3];
}

function known(r) {
    if (!paged(r)) return { count: r.m?.length ?? 0, ended: true };
    return pages_known.get(r.key) ?? { count: 1, ended: r.b === 1 };
}

/** Loads one image in the browser: true when it is there. */
function image_exists(url) {
    return new Promise((resolve) => {
        const img = new Image();
        img.onload = () => resolve(img.naturalWidth > 0);
        img.onerror = () => resolve(false);
        img.src = url;
    });
}

/** The images of a record, its following pages found one at a time (at most `max`). */
async function all_images(r, max, on_count = () => {}) {
    if (!paged(r)) return r.m.slice(0, max).map((name) => image_url(name, r.k));
    let k = known(r);
    const urls = [];
    for (let n = 0; n < max; n++) {
        const name = nth_image(r, n);
        if (!name) { k = { count: n, ended: true }; break; }
        if (n >= k.count) {
            if (k.ended) break;
            if (n > 0) await new Promise((res) => setTimeout(res, PAGE_GAP_MS));
            if (!(await image_exists(image_url(name, r.k)))) { k = { count: n, ended: true }; break; }
            k = { count: n + 1, ended: false };
        }
        urls.push(image_url(name, r.k));
        on_count(urls.length);
    }
    pages_known.set(r.key, k);
    return urls;
}
// Address templates: a corpus's own, else its collection's.
const tpl = (k, key) => corpus_of(k)?.[key] ?? config[key];
const image_url = (name, k) => (/^https?:/.test(name) ? name : (k ? tpl(k, "image_url") : config.image_url).replace("{name}", name));
// Records made from image ranges (Lapie) have no notice of their own: their image stands for it.
const record_url = (r) => (r.u ? r.u : r.a ? tpl(r.k, "record_url").replace("{ir}", r.a).replace("{id}", r.i) : image_url(r.m[0], r.k));
const aid_url = (ir) => config.finding_aid_url.replace("{ir}", ir);

// ------------------------------------------------------------------ messages: toasts and tips

function toast(message, { error = false, link = null } = {}) {
    const t = h("div", { class: "toast" + (error ? " err" : ""), role: error ? "alert" : "status" }, message);
    if (link) t.append(" ", h("a", { href: link.href, target: "_blank", rel: "noopener" }, link.label));
    $("toasts").append(t);
    setTimeout(() => t.remove(), error ? 9000 : 5000);
}

// Tips: any element with data-tip shows a card after a short hover (no browser tooltip).
let tip = null, tip_timer = null;
document.addEventListener("pointerover", (e) => {
    const target = e.target.closest?.("[data-tip]");
    clearTimeout(tip_timer);
    tip?.remove();
    tip = null;
    if (!target) return;
    tip_timer = setTimeout(() => {
        tip = h("div", { class: "tip", role: "tooltip" }, target.dataset.tip);
        document.body.append(tip);
        const r = target.getBoundingClientRect();
        const w = tip.offsetWidth, hgt = tip.offsetHeight;
        const left = Math.min(Math.max(8, r.left + r.width / 2 - w / 2), innerWidth - w - 8);
        const top = r.bottom + 6 + hgt > innerHeight ? r.top - hgt - 6 : r.bottom + 6;
        Object.assign(tip.style, { left: `${left}px`, top: `${top}px` });
    }, 350);
});
document.addEventListener("pointerdown", () => { clearTimeout(tip_timer); tip?.remove(); tip = null; });

// ------------------------------------------------------------------ menu (instead of <select>)

function open_menu(button, items, current, choose) {
    document.querySelector(".menu")?.remove();
    const menu = h("div", { class: "menu", role: "menu" },
        items.map(([value, label]) => h("button", {
            type: "button", role: "menuitemradio", class: "menu-item" + (value === current ? " on" : ""),
            "aria-checked": String(value === current),
            onclick: () => { close(); choose(value); },
        }, label)));
    document.body.append(menu);
    const r = button.getBoundingClientRect();
    Object.assign(menu.style, { left: `${Math.min(r.left, innerWidth - menu.offsetWidth - 8)}px`, top: `${r.bottom + 4}px` });
    const close = () => {
        menu.remove();
        document.removeEventListener("pointerdown", outside, true);
        document.removeEventListener("keydown", keys, true);
        button.focus();
    };
    const outside = (e) => { if (!menu.contains(e.target) && e.target !== button) close(); };
    const keys = (e) => {
        const opts = [...menu.querySelectorAll(".menu-item")];
        const i = opts.indexOf(document.activeElement);
        if (e.key === "Escape") { e.preventDefault(); e.stopImmediatePropagation(); close(); }
        else if (e.key === "ArrowDown") { e.preventDefault(); opts[(i + 1) % opts.length].focus(); }
        else if (e.key === "ArrowUp") { e.preventDefault(); opts[(i - 1 + opts.length) % opts.length].focus(); }
    };
    document.addEventListener("pointerdown", outside, true);
    document.addEventListener("keydown", keys, true);
    (menu.querySelector(".on") ?? menu.firstChild).focus();
}

// ------------------------------------------------------------------ the Arvest account

function draw_account() {
    const box = $("account");
    box.replaceChildren();
    const local = arvest.target.id === "local" ? h("span", { class: "target", "data-tip": "This page works with the Arvest run on this computer (?arvest=local)." }, "local") : null;
    if (arvest.connected) {
        box.append(local ?? "",
            h("span", { class: "who", "data-tip": `Documents you add go to this Arvest account (${arvest.target.label}).` },
                h("span", { class: "dot" }), "Arvest:", h("b", {}, arvest.name)),
            h("a", { class: "btn ghost small", href: arvest.target.app + "/documents", target: "_blank", rel: "noopener" }, "Open Arvest"),
            h("button", { type: "button", class: "btn ghost small", onclick: disconnect }, "Disconnect"));
    } else {
        box.append(local ?? "",
            h("button", { type: "button", class: "btn external", onclick: () => login(), "data-tip": "Connect your Arvest account to add documents to it." }, "Connect to Arvest"));
    }
}
arvest.on_change = () => { draw_account(); draw_detail(); draw_selbar(); };

let refused = [];   // times of refused logins: a few in a row wait, so Arvest never bans the address

/** The login card. Resolves true once connected, false when closed. */
function login() {
    return new Promise((resolve) => {
        const email = h("input", { type: "email", autocomplete: "username", spellcheck: "false", placeholder: "you@example.org" });
        const password = h("input", { type: "password", autocomplete: "current-password" });
        const error = h("div", { class: "err", role: "alert" });
        const cancel = h("button", { type: "button", class: "btn" }, "Cancel");
        const ok = h("button", { type: "submit", class: "btn create" }, "Connect");
        const form = h("form", { class: "login-form", novalidate: true },
            h("label", {}, "Email", email),
            h("label", {}, "Password", password),
            error,
            h("p", { class: "note" },
                `Your email and password go only to Arvest (${arvest.target.label}). This page keeps the session in this tab until you close it or disconnect.`),
            h("div", { class: "modal-buttons" }, cancel, ok));
        const card = h("div", { class: "modal", role: "dialog", "aria-modal": "true", "aria-labelledby": "login-title" },
            h("h2", { id: "login-title" }, "Connect to Arvest"), form);
        const back = h("div", { class: "modal-back" }, card);
        const before = document.activeElement;
        const done = (value) => {
            document.removeEventListener("keydown", keys, true);
            back.remove();
            before?.focus?.();
            resolve(value);
        };
        const keys = (e) => {
            if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); if (!ok.disabled) done(false); }
            else if (e.key === "Tab") {
                const f = [email, password, cancel, ok];
                const i = f.indexOf(document.activeElement);
                e.preventDefault();
                f[(i + (e.shiftKey ? f.length - 1 : 1)) % f.length].focus();
            }
        };
        cancel.onclick = () => done(false);
        back.addEventListener("pointerdown", (e) => { if (e.target === back && !ok.disabled) done(false); });
        form.addEventListener("submit", async (e) => {
            e.preventDefault();
            error.textContent = "";
            refused = refused.filter((t) => Date.now() - t < 120000);
            if (refused.length >= 3) {
                error.textContent = "Three refusals in a row: wait two minutes before trying again (Arvest blocks addresses that insist).";
                return;
            }
            if (!email.value.trim() || !password.value) {
                error.textContent = "Give your Arvest email and password.";
                (email.value.trim() ? password : email).focus();
                return;
            }
            ok.disabled = cancel.disabled = email.disabled = password.disabled = true;
            ok.textContent = "Connecting…";
            try {
                await arvest.login(email.value.trim(), password.value);
                refused = [];
                done(true);
                toast(`Connected to Arvest as ${arvest.name}.`);
            } catch (err) {
                if (err.kind === "refused") refused.push(Date.now());
                error.textContent = err.message;
                ok.disabled = cancel.disabled = email.disabled = password.disabled = false;
                ok.textContent = "Connect";
                password.select();
            }
        });
        document.addEventListener("keydown", keys, true);
        document.body.append(back);
        email.focus();
    });
}

async function disconnect() {
    if (adding) {
        await tell("Documents are being added to Arvest. Disconnect once they are done.");
        return;
    }
    arvest.logout();
    toast("Disconnected from Arvest.");
}

// ------------------------------------------------------------------ corpora

function draw_corpora() {
    const box = $("corpora");
    box.replaceChildren();
    const open = folds.corpora;
    const ticked = [...state.corpora].filter((id) => built[id]);
    $("corpora-n").textContent = ticked.length ? `${ticked.length} ticked` : "";
    $("fold-corpora").setAttribute("aria-expanded", String(open));
    $("all-corpora").hidden = $("no-corpora").hidden = !open;
    const later = [];
    for (const c of config.corpora) {
        const here = built[c.id];
        if (!here) { later.push(c); continue; }
        if (!open && !state.corpora.has(c.id)) continue;   // folded: only what is ticked
        const status = loading.get(c.id);
        const line = status === "loading" ? h("span", { class: "state" }, h("span", { class: "spinner" }), `Loading ${nf.format(here.kb)} KB…`)
            : status === "error" ? h("span", { class: "state warn" }, "Could not be loaded. ", h("button", { type: "button", class: "linkbtn", onclick: () => load_corpus(c.id) }, "Try again"))
            : here.missing ? h("span", { class: "state warn", "data-tip": `${here.missing} of its finding aids are still to be downloaded.` }, `${here.finding_aids} of ${here.finding_aids + here.missing} finding aids`)
            : here.total > here.saved ? h("span", { class: "state", "data-tip": `${nf.format(here.saved)} of its ${nf.format(here.total)} records are saved here so far.` }, `${nf.format(here.saved)} of ${nf.format(here.total)} saved so far`)
            : status !== "ready" && here.kb >= BIG_KB ? h("span", { class: "state" }, `${nf.format(Math.round(here.kb / 1024))} MB to load when ticked`)
            : null;
        box.append(h("label", { class: "corpus" },
            h("input", { type: "checkbox", checked: state.corpora.has(c.id), "aria-label": c.title, onchange: (e) => toggle_corpus(c.id, e.target.checked) }),
            h("span", { class: "name" }, c.title),
            h("span", { class: "n" }, nf.format(here.records)),
            info_button(c),
            line));
    }
    if (!open) {
        if (!ticked.length) box.append(h("div", { class: "folded-note" }, "No corpus ticked."));
        return;
    }
    if (!later.length) return;
    box.append(h("div", { class: "later" }, h("h3", {}, "Not available here yet"),
        later.map((c) => h("div", { class: "later-row" },
            c.link ? h("a", { class: "name", href: c.link, target: "_blank", rel: "noopener" }, `${c.title} ↗`) : h("span", { class: "name" }, c.title),
            h("span", { class: "n" }, c.views),
            info_button(c)))));
}

function info_button(c) {
    return h("button", { type: "button", class: "info-btn", "aria-label": `About ${c.title}`, "data-tip": "About this corpus",
        onclick: (e) => { e.preventDefault(); e.stopPropagation(); corpus_info(c); } }, "i");
}

/** A card over the page (Arvest's dialog look): Esc, a click outside or Close shut it. */
function open_card(title, body, { wide = false } = {}) {
    const before = document.activeElement;
    const close_btn = h("button", { type: "button", class: "btn" }, "Close");
    const card = h("div", { class: "modal" + (wide ? " info" : ""), role: "dialog", "aria-modal": "true", "aria-label": title },
        h("h2", {}, title), ...body, h("div", { class: "modal-buttons" }, close_btn));
    const back = h("div", { class: "modal-back" }, card);
    const close = () => { document.removeEventListener("keydown", keys, true); back.remove(); before?.focus?.(); };
    const keys = (e) => { if (e.key === "Escape") { e.preventDefault(); e.stopImmediatePropagation(); close(); } };
    close_btn.onclick = close;
    back.addEventListener("pointerdown", (e) => { if (e.target === back) close(); });
    document.addEventListener("keydown", keys, true);
    document.body.append(back);
    close_btn.focus();
    return close;
}

/** What a corpus is, as its collection describes it. */
function corpus_info(c) {
    const here = built[c.id];
    const aids = catalogue.loaded.get(c.id)?.finding_aids ?? c.irs.map((ir) => ({ id: ir.id, title: ir.title }));
    const facts = [c.typology, `${c.views} views`, here ? `${nf.format(here.records)} records here` : null].filter(Boolean).join(" · ");
    open_card(c.title, [
        h("div", { class: "facts" }, facts),
        h("p", {}, c.about),
        c.ai ? h("p", { class: "ai" }, h("b", {}, `${config.challenge_label ?? "Exercise"}: `), c.ai) : null,
        c.rights ? h("p", {}, h("b", {}, "Rights: "), c.rights) : null,
        c.no_images ? h("p", {}, h("b", {}, "Note: "), c.no_images) : null,
        !here && c.why ? h("p", {}, h("b", {}, "Not here yet: "), c.why) : null,
        c.link ? h("p", {}, h("a", { href: c.link, target: "_blank", rel: "noopener" }, "Open it on its site ↗")) : null,
        aids.length ? h("div", { class: "aids" },
            h("div", { class: "facts" }, aids.length > 1 ? `${nf.format(aids.length)} finding aids` : "Finding aid"),
            ...aids.map((fa) => h("a", { href: aid_url(fa.id), target: "_blank", rel: "noopener" }, `${fa.id} · ${fa.title}`))) : null,
    ].filter(Boolean), { wide: true });
}

async function load_corpus(id) {
    if (loading.get(id) === "loading" || loading.get(id) === "ready") return;
    loading.set(id, "loading");
    draw_corpora();
    try {
        const response = await fetch(`${BASE}corpus/${id}.json`);
        if (!response.ok) throw new Error(String(response.status));
        catalogue.add(id, await response.json());
        loading.set(id, "ready");
    } catch (e) {
        console.error(`Corpus ${id} could not be loaded.`, e);
        loading.set(id, "error");
    }
    draw_corpora();
    refresh();
}

function toggle_corpus(id, on) {
    if (on) state.corpora.add(id); else state.corpora.delete(id);
    // A filter of the tree (levels, finding aid) means nothing once the corpora change.
    for (const f of ["l0", "l1", "l2", "aid"]) delete state.filters[f];
    state.page = 0;
    save_prefs();
    if (on) load_corpus(id);
    draw_corpora();
    refresh();
}

// ------------------------------------------------------------------ filters

function facet_label(f, single) {
    if (f.level != null) return single?.levels?.[f.level] ?? `Level ${f.level + 1}`;
    if (f.id === "aid" && single?.aid_label) return single.aid_label;
    return f.label;
}

function value_label(facet_id, value) {
    if (facet_id === "corpus") return corpus_of(value)?.title ?? value;
    if (facet_id === "aid") {
        for (const c of config.corpora) {
            const ir = c.irs.find((i) => i.id === value);
            if (ir) return ir.title;
        }
    }
    return value;
}

function toggle_value(facet_id, value) {
    const now = new Set(state.filters[facet_id] ?? []);
    if (now.has(value)) now.delete(value); else now.add(value);
    state.filters[facet_id] = [...now];
    // Choosing a level resets the levels under it.
    const level = FACETS.find((f) => f.id === facet_id)?.level;
    if (level != null) for (const f of FACETS) if (f.level != null && f.level > level) delete state.filters[f.id];
    state.page = 0;
    refresh();
}

function draw_filters(result) {
    const box = $("filters");
    box.replaceChildren();
    const ready = [...state.corpora].filter((id) => loading.get(id) === "ready");
    const single = ready.length === 1 ? corpus_of(ready[0]) : null;
    const chosen_n = Object.values(state.filters).reduce((n, v) => n + (v?.length ?? 0), 0) + (state.years.some((y) => y != null) ? 1 : 0) + (state.images_only ? 0 : 1);
    $("clear-filters").hidden = !chosen_n;
    $("filters-n").textContent = chosen_n ? `${chosen_n} chosen` : "";
    $("fold-filters").setAttribute("aria-expanded", String(folds.filters));
    if (!folds.filters) {
        // Folded: only what is chosen, each removable.
        const row = (k, v, remove) => h("div", { class: "chosen-row" }, h("span", { class: "k" }, `${k}:`), h("span", { class: "v", "data-tip": v.length > 30 ? v : null }, v),
            h("button", { type: "button", class: "iconbtn", "aria-label": `Remove ${v}`, onclick: remove }, "×"));
        for (const f of FACETS) for (const v of state.filters[f.id] ?? []) box.append(row(facet_label(f, single), value_label(f.id, v), () => toggle_value(f.id, v)));
        const [from, to] = state.years;
        if (from != null || to != null) box.append(row("Dates", `${from ?? "…"} – ${to ?? "…"}`, () => { state.years = [null, null]; refresh(); }));
        if (!state.images_only) box.append(row("Images", "with or without", () => { state.images_only = true; refresh(); }));
        if (!chosen_n) box.append(h("div", { class: "folded-note" }, "No filter chosen: open to filter by place, date, ", single?.levels?.[0]?.toLowerCase() ?? "level", "…"));
        return;
    }

    // Dates
    const span = catalogue.year_span(ready);
    const year_input = (n) => h("input", {
        type: "number", inputmode: "numeric", value: state.years[n] ?? "", placeholder: span ? String(span[n]) : "",
        "aria-label": n ? "To year" : "From year",
        onchange: (e) => {
            const v = e.target.value.trim();
            state.years[n] = /^\d{3,4}$/.test(v) ? Number(v) : null;
            if (v && state.years[n] == null) e.target.value = "";
            state.page = 0;
            refresh();
        },
    });
    box.append(h("div", { class: "facet" }, h("h3", {}, "Dates"),
        h("div", { class: "years" }, year_input(0), h("span", { class: "muted" }, "to"), year_input(1))));
    box.append(h("div", { class: "facet" }, h("label", { class: "check" },
        h("input", { type: "checkbox", checked: state.images_only, onchange: (e) => { state.images_only = e.target.checked; state.page = 0; refresh(); } }),
        "Only documents with images")));

    for (const f of FACETS) {
        if (f.level != null && !single) continue;
        const counts = result.counts[f.id];
        const chosen = new Set(state.filters[f.id] ?? []);
        for (const v of chosen) if (!counts.has(v)) counts.set(v, 0);
        if (counts.size === 0) continue;
        if (counts.size === 1 && !chosen.size && (f.id === "corpus" || f.id === "aid" || f.level != null)) continue;
        let values = [...counts.entries()].sort((a, b) => (chosen.has(b[0]) - chosen.has(a[0])) || b[1] - a[1] || String(a[0]).localeCompare(String(b[0]), "fr", { numeric: true }));
        const find = state.facet_find[f.id] ?? "";
        if (find) values = values.filter(([v]) => chosen.has(v) || fold(value_label(f.id, v)).includes(fold(find)));
        const expanded = state.expanded.has(f.id);
        const shown = expanded ? values.slice(0, 400) : values.slice(0, FACET_SHOWN);
        const section = h("div", { class: "facet" },
            h("h3", {}, facet_label(f, single), h("span", { class: "n" }, nf.format(counts.size))));
        if (expanded && counts.size > FACET_SHOWN) {
            const input = h("input", { type: "search", class: "find", placeholder: `Find a ${facet_label(f, single).toLowerCase()}…`, value: find, "aria-label": `Find in ${facet_label(f, single)}`,
                oninput: (e) => { state.facet_find[f.id] = e.target.value; draw_filters(last_result); document.querySelector(`[data-find="${f.id}"]`)?.focus(); } });
            input.dataset.find = f.id;
            section.append(input);
        }
        for (const [v, n] of shown) {
            const label = value_label(f.id, v);
            section.append(h("label", { class: "facet-row" + (chosen.has(v) ? " on" : "") },
                h("input", { type: "checkbox", checked: chosen.has(v), onchange: () => toggle_value(f.id, v) }),
                h("span", { class: "v", "data-tip": label.length > 34 ? label : null }, label),
                h("span", { class: "c" }, nf.format(n))));
        }
        if (values.length > FACET_SHOWN || expanded) {
            section.append(h("button", { type: "button", class: "linkbtn more", onclick: () => {
                if (expanded) { state.expanded.delete(f.id); delete state.facet_find[f.id]; } else state.expanded.add(f.id);
                draw_filters(last_result);
            } }, expanded ? "Show fewer" : `Show all ${nf.format(values.length)}`));
        }
        box.append(section);
    }
}

function draw_active() {
    const box = $("active");
    box.replaceChildren();
    for (const [id, values] of Object.entries(state.filters)) {
        for (const v of values ?? []) {
            box.append(h("span", { class: "chip" }, h("span", {}, value_label(id, v)),
                h("button", { type: "button", class: "x", "aria-label": `Remove ${value_label(id, v)}`, onclick: () => toggle_value(id, v) }, "×")));
        }
    }
    const [from, to] = state.years;
    if (from != null || to != null) {
        box.append(h("span", { class: "chip" }, h("span", {}, `${from ?? "…"} – ${to ?? "…"}`),
            h("button", { type: "button", class: "x", "aria-label": "Remove the dates", onclick: () => { state.years = [null, null]; refresh(); } }, "×")));
    }
}

// ------------------------------------------------------------------ results

let last_result = null;

function refresh() {
    const ready = [...state.corpora].filter((id) => loading.get(id) === "ready");
    last_result = catalogue.query({ corpora: ready, text: state.text, filters: state.filters, years: state.years, images_only: state.images_only, sort: state.sort, dir: state.dir });
    const pages = Math.max(1, Math.ceil(last_result.items.length / PER_PAGE));
    if (state.page >= pages) state.page = pages - 1;
    draw_filters(last_result);
    draw_active();
    draw_results();
    draw_detail();
    draw_selbar();
}

function thumb(r, large = false) {
    const box = h("div", { class: "thumb" });
    if (!r.m?.length) {
        box.append(h("span", { class: "none" }, "No image online"));
        return box;
    }
    const img = h("img", { src: image_url(r.tn ?? r.m[0], r.k), alt: "", loading: "lazy", decoding: "async", draggable: "false" });
    img.addEventListener("error", () => img.replaceWith(h("span", { class: "none" }, "Image unavailable")));
    box.append(img);
    if (r.m.length > 1 && !large) box.append(h("span", { class: "pages" }, `${r.m.length} images`));
    return box;
}

function draw_results() {
    const box = $("results");
    const scroll_top = box.scrollTop;
    box.replaceChildren();
    const ready = [...state.corpora].filter((id) => loading.get(id) === "ready");
    const waiting = [...state.corpora].some((id) => loading.get(id) === "loading");
    const items = last_result.items;
    $("count").replaceChildren(ready.length
        ? h("span", {}, h("b", {}, nf.format(items.length)), ` of ${nf.format(last_result.total_in_corpora)} documents`)
        : "");

    if (!state.corpora.size) {
        box.append(h("div", { class: "empty" }, h("h2", {}, "Tick a corpus"), h("p", {}, "Its documents show here, to browse; the search and the filters narrow them.")));
        return;
    }
    if (!ready.length && waiting) {
        box.append(h("div", { class: "empty" }, h("p", {}, h("span", { class: "spinner" }), " Loading the corpora…")));
        return;
    }
    if (!items.length) {
        box.append(h("div", { class: "empty" }, h("h2", {}, "Nothing matches"),
            h("p", {}, state.text ? `No document of the corpora ticked has “${state.text}” with these filters.` : "No document matches these filters.")));
        return;
    }
    const start = state.page * PER_PAGE;
    const shown = items.slice(start, start + PER_PAGE);
    box.append(state.view === "list" ? list_view(shown, ready.length > 1) : grid_view(shown, ready.length > 1));
    const pages = Math.ceil(items.length / PER_PAGE);
    if (pages > 1) {
        const go = (p) => { state.page = p; draw_results(); $("results").scrollTop = 0; };
        box.append(h("nav", { class: "pager", "aria-label": "Pages" },
            h("button", { type: "button", class: "btn small", disabled: state.page === 0, onclick: () => go(state.page - 1) }, "‹ Previous"),
            h("span", {}, `Page ${state.page + 1} of ${nf.format(pages)}`),
            h("button", { type: "button", class: "btn small", disabled: state.page >= pages - 1, onclick: () => go(state.page + 1) }, "Next ›")));
    }
    box.scrollTop = scroll_top;
}

function grid_view(shown, several) {
    const grid = h("div", { class: "grid", role: "list" });
    for (const r of shown) {
        const picked = state.picked.has(r.key);
        grid.append(h("article", { class: "card" + (state.open === r.key ? " open" : "") + (picked ? " picked" : ""), role: "listitem", tabindex: "0",
            onclick: (e) => { if (!e.target.closest(".card-sel")) item_click(e, r); },
            onmousedown: (e) => { if (e.shiftKey) e.preventDefault(); },
            onkeydown: (e) => { if (e.key === "Enter" && e.target === e.currentTarget) open_record(r.key); } },
            thumb(r),
            h("label", { class: "card-sel", "data-tip": "Choose it, to add several to Arvest at once (or ⌘/Ctrl-click the card; Shift-click: all from the last one)" },
                h("input", { type: "checkbox", checked: picked, "aria-label": `Choose ${r.t}`, onclick: (e) => box_click(e, r) })),
            added.has(r.key) ? h("span", { class: "added" }, "In Arvest") : null,
            h("div", { class: "card-body" },
                h("div", { class: "card-title" }, r.t),
                h("div", { class: "card-meta" }, [r.d, r.c].filter(Boolean).join(" · ") || " "),
                several ? h("div", { class: "card-corpus" }, corpus_of(r.k)?.title) : null)));
    }
    return grid;
}

// The list's columns: [sort key or null, title, cell]. A click on a title sorts by it; again, the other way.
function list_view(shown, several) {
    const single = !several ? corpus_of([...state.corpora].find((id) => loading.get(id) === "ready")) : null;
    const columns = [
        ["title", "Title", "t", (r) => [r.t, added.has(r.key) ? h("span", { class: "added" }, "In Arvest") : null]],
        ["date", "Date", "d", (r) => r.d ?? ""],
        ["call", "Call number", "c", (r) => r.c ?? ""],
        several ? ["corpus", "Corpus", "k", (r) => corpus_of(r.k)?.title ?? ""] : null,
        ["path", single?.levels?.length ? single.levels.slice(0, 2).join(" › ") : "Classification", "p", (r) => (r.p ?? []).join(" › ")],
        ["images", "Images", "n", (r) => (r.m?.length ? (paged(r) && !known(r).ended ? `${known(r).count}+` : String(known(r).count || r.m.length)) : "–")],
    ].filter(Boolean);
    const head = h("tr", {},
        h("th", { class: "sel plain" }, h("input", { type: "checkbox", "aria-label": "Choose all on this page", "data-tip": "Choose all on this page",
            checked: shown.length > 0 && shown.every((r) => state.picked.has(r.key)),
            onclick: (e) => { const all = shown.every((r) => state.picked.has(r.key)); pick_many(shown.map((r) => r.key), !all); } })),
        h("th", { class: "mini plain" }, ""),
        ...columns.map(([key, label, cls]) => h("th", { class: cls, "aria-sort": state.sort === key ? (state.dir === "desc" ? "descending" : "ascending") : null },
            h("button", { type: "button", class: "sorter", onclick: () => set_sort(key, state.sort === key ? (state.dir === "asc" ? "desc" : "asc") : "asc") },
                label, state.sort === key ? h("span", { class: "arrow" }, state.dir === "desc" ? "▼" : "▲") : null))));
    const body = h("tbody", {});
    for (const r of shown) {
        const picked = state.picked.has(r.key);
        body.append(h("tr", { class: "lrow" + (state.open === r.key ? " open" : "") + (picked ? " picked" : ""), tabindex: "0",
            onclick: (e) => { if (!e.target.closest(".sel")) item_click(e, r); },
            onmousedown: (e) => { if (e.shiftKey) e.preventDefault(); },
            onkeydown: (e) => { if (e.key === "Enter" && e.target === e.currentTarget) open_record(r.key); } },
            h("td", { class: "sel" }, h("input", { type: "checkbox", checked: picked, "aria-label": `Choose ${r.t}`, onclick: (e) => box_click(e, r) })),
            h("td", { class: "mini" }, thumb(r)),
            ...columns.map(([, , cls, cell]) => h("td", { class: cls }, cell(r)))));
    }
    return h("div", { class: "list-wrap" }, h("table", { class: "list" }, h("thead", {}, head), body));
}

function set_sort(key, dir = "asc") {
    state.sort = key;
    state.dir = dir;
    state.page = 0;
    save_prefs();
    draw_sort();
    refresh();
}

function set_view(view) {
    state.view = view;
    save_prefs();
    draw_sort();
    draw_results();
}

/** A click on a card or a row: open it; ⌘/Ctrl: choose it or not; Shift: choose all from the last one clicked. */
function item_click(e, r) {
    if (e.metaKey || e.ctrlKey) {
        pick_many([r.key], !state.picked.has(r.key));
        state.anchor = r.key;
    } else if (e.shiftKey) {
        choose_range(r);
    } else {
        state.anchor = r.key;
        open_record(r.key);
    }
}

/** Its checkbox: on or off; with Shift, all from the last one clicked. */
function box_click(e, r) {
    e.stopPropagation();
    if (e.shiftKey && state.anchor && state.anchor !== r.key) {
        e.preventDefault();
        choose_range(r);
        return;
    }
    pick_many([r.key], e.currentTarget.checked);
    state.anchor = r.key;
}

function choose_range(r) {
    const items = last_result.items;
    const from = items.findIndex((x) => x.key === state.anchor);
    const to = items.findIndex((x) => x.key === r.key);
    if (from < 0) { pick_many([r.key], true); state.anchor = r.key; return; }
    const [a, b] = from < to ? [from, to] : [to, from];
    pick_many(items.slice(a, b + 1).map((x) => x.key), true);
}

/** The finding aids of a corpus, in its header: each linked, or a count when there are many. */
function about_aids(c) {
    const aids = catalogue.loaded.get(c.id)?.finding_aids ?? [];
    if (!aids.length) return [];
    if (aids.length > 6) {
        return [" · ", h("span", { "data-tip": `Their finding aids: ${aids.map((fa) => fa.id).join(", ")}. Choose one in the filters, “${c.aid_label ?? "Finding aid"}”.` },
            `${nf.format(aids.length)} finding aids`)];
    }
    return [" · ", ...aids.flatMap((fa, n) => [n ? ", " : "", h("a", { href: aid_url(fa.id), target: "_blank", rel: "noopener", "data-tip": fa.title }, fa.id)])];
}

// ------------------------------------------------------------------ one record

function open_record(key) {
    state.open = key;
    state.image = 0;
    draw_detail();
    document.querySelectorAll(".card.open").forEach((c) => c.classList.remove("open"));
    draw_results();
}

let detail_status = null;   // { key, kind: "busy"|"ok"|"err", text }

function draw_detail() {
    const box = $("detail");
    const r = state.open ? catalogue.get(state.open) : null;
    if (!r) { box.hidden = true; box.replaceChildren(); return; }
    box.hidden = false;
    const c = corpus_of(r.k);
    const n = r.m?.length ?? 0;   // images linked (a paged dossier: its first; the rest come on demand)
    const viewer = h("div", { class: "viewer" });
    const k = known(r);
    if (n) {
        const name = nth_image(r, state.image) ?? r.m[0];
        const img = h("img", { src: image_url(name, r.k), alt: `${r.t}, image ${state.image + 1}`, draggable: "false" });
        img.addEventListener("error", () => {
            if (paged(r) && state.image > 0 && state.open === r.key) {
                // The page asked for is not there: the dossier ends before it.
                pages_known.set(r.key, { count: state.image, ended: true });
                state.image -= 1;
                draw_detail();
                return;
            }
            img.replaceWith(h("span", { class: "muted" }, "Image unavailable"));
        });
        img.addEventListener("load", () => {
            if (paged(r) && state.image >= known(r).count) pages_known.set(r.key, { count: state.image + 1, ended: !nth_image(r, state.image + 1) });
            draw_viewer_nav();
        });
        viewer.append(img);
        const nav = h("div", { class: "nav" });
        const draw_viewer_nav = () => {
            const kk = known(r);
            const more = state.image + 1 < kk.count || (!kk.ended && !!nth_image(r, state.image + 1));
            const total = kk.ended ? String(kk.count) : `${kk.count}+`;
            nav.replaceChildren(
                h("button", { type: "button", class: "iconbtn", "aria-label": "Previous image", disabled: state.image === 0, onclick: () => { state.image -= 1; draw_detail(); } }, "‹"),
                `${state.image + 1} / ${total}`,
                h("button", { type: "button", class: "iconbtn", "aria-label": "Next image", disabled: !more,
                    "data-tip": paged(r) && !kk.ended && state.image + 1 >= kk.count ? "The next page is asked for when you turn to it" : null,
                    onclick: () => { state.image += 1; draw_detail(); } }, "›"));
            nav.hidden = kk.ended && kk.count <= 1;
        };
        draw_viewer_nav();
        viewer.append(nav);
    } else viewer.append(h("span", { class: "muted" }, corpus_of(r.k)?.no_images ?? "No image online for this record."));

    const field = (label, value) => (value ? [h("dt", {}, label), h("dd", {}, value)] : []);
    const aid_title = c.irs.find((i) => i.id === r.a)?.title ?? r.a;
    const status = detail_status?.key === r.key ? detail_status : null;
    const busy = !!adding;
    const in_arvest = added.has(r.key);
    box.replaceChildren(
        h("div", { class: "detail-head" },
            h("h2", {}, r.t),
            h("button", { type: "button", class: "iconbtn", "aria-label": "Close", onclick: () => { state.open = null; draw_detail(); draw_results(); } }, "✕")),
        h("div", { class: "detail-body" },
            viewer,
            r.p?.length ? h("div", { class: "crumbs" }, ...r.p.map((p) => h("span", {}, p))) : null,
            h("dl", { class: "fields" },
                ...field("Call number", r.c),
                ...field("Date", r.d),
                ...field("Corpus", c.title),
                ...field(c.aid_label ?? "Finding aid", r.a ? h("a", { href: aid_url(r.a), target: "_blank", rel: "noopener" }, aid_title) : ""),
                ...field("Places", r.g?.join(" ; ")),
                ...field("People", r.h?.join(" ; ")),
                ...field("Subjects", r.s?.join(" ; ")),
                ...field("Note", r.n),
                ...field("Images", !n ? "" : paged(r)
                    ? (k.ended ? `${k.count}${k.count > MAX_IMAGES ? ` (the first ${MAX_IMAGES} go to Arvest)` : ""}` : `${k.count} seen so far: the dossier's pages are found when you turn them, or when it is added`)
                    : n > MAX_IMAGES ? `${n} (the first ${MAX_IMAGES} go to Arvest)` : String(n)))),
        h("div", { class: "detail-foot" },
            status ? h("div", { class: "status " + status.kind, role: status.kind === "err" ? "alert" : "status" },
                status.kind === "busy" ? h("span", { class: "spinner" }) : null, status.text) : null,
            h("a", { class: "btn external small", href: record_url(r), target: "_blank", rel: "noopener" }, r.a || r.u ? `On the site of ${config.source} ↗` : `The image on the site of ${config.source} ↗`),
            h("span", { class: "spacer" }),
            n ? h("button", { type: "button", class: "btn create", disabled: busy,
                onclick: () => add_records([r.key]) },
                busy && status?.kind === "busy" ? "Adding…" : in_arvest ? "Add again" : "Add to Arvest") : null));
}

// ------------------------------------------------------------------ choosing and adding

/** Choose (or not) these records, at most MAX_BATCH in all. */
function pick_many(keys, on) {
    if (on) {
        const room = MAX_BATCH - state.picked.size;
        const fresh = keys.filter((k) => !state.picked.has(k));
        if (fresh.length > room) tell(`At most ${MAX_BATCH} documents at a time: ${room > 0 ? `${room} more were chosen` : "none more were chosen"}. Add these first.`);
        fresh.slice(0, Math.max(0, room)).forEach((k) => state.picked.add(k));
    } else keys.forEach((k) => state.picked.delete(k));
    draw_results();
    draw_selbar();
}

function draw_selbar() {
    const bar = $("selbar");
    const n = state.picked.size;
    if (!n && !adding) { bar.hidden = true; return; }
    bar.hidden = false;
    if (adding && adding.keys.length > 1) {
        bar.replaceChildren(h("span", { class: "spinner" }), `Adding ${Math.min(adding.done + 1, adding.keys.length)} of ${adding.keys.length} to Arvest…`, h("span", { class: "muted" }, adding.step ?? ""));
        return;
    }
    bar.replaceChildren(
        h("span", {}, h("b", {}, nf.format(n)), n === 1 ? " document chosen" : " documents chosen"),
        h("button", { type: "button", class: "btn ghost small", onclick: () => { state.picked.clear(); draw_results(); draw_selbar(); } }, "Clear"),
        h("button", { type: "button", class: "btn create", disabled: !!adding, onclick: () => add_records([...state.picked]) }, `Add ${nf.format(n)} to Arvest`));
}

// Where added documents go in the account's Documents: one folder per corpus, inside one for
// the hackathon. A "/" in a corpus's title would make a subfolder: it becomes a dash.
const corpus_folder = (c) => `${config.folder ?? config.name}/${c.title.replace(/\//g, "-")}`;

async function arvest_document(r, on_step) {
    const c = corpus_of(r.k);
    const images = await all_images(r, MAX_IMAGES, (n) => paged(r) && on_step(`Finding its pages on the site of ${config.source}: ${n}…`));
    const aid_title = r.a ? c.irs.find((i) => i.id === r.a)?.title ?? r.a : "";
    return {
        title: r.t,
        description: [r.c, r.d, c.title].filter(Boolean).join(" · "),
        images,
        thumbnail: images[0],
        homepage: record_url(r),
        folder: corpus_folder(c),
        attribution: c.attribution ?? config.attribution,
        metadata: [
            ["Cote", r.c], ["Date", r.d], ["Corpus", c.title],
            ["Instrument de recherche", r.a ? `${aid_title} (${r.a})` : ""], ["Classement", r.p?.join(" › ")],
            ["Lieux", r.g?.join(" ; ")], ["Personnes", r.h?.join(" ; ")], ["Sujets", r.s?.join(" ; ")],
            ["Note", r.n], ["Notice", record_url(r)], ["Source", config.source_note], ["Droits", c.rights],
        ],
    };
}

async function add_records(keys) {
    if (adding) return;
    const records = keys.map((k) => catalogue.get(k)).filter((r) => r?.m?.length);
    if (!records.length) return;
    if (!arvest.connected && !(await login())) return;
    const long = records.filter((r) => r.m.length > MAX_IMAGES || (paged(r) && known(r).count > MAX_IMAGES));
    if (records.length > 1) {
        const again = records.filter((r) => added.has(r.key)).length;
        const ok = await ask(`Add ${records.length} documents to your Arvest account?\n\n` +
            `They go to ${arvest.name}'s documents (${arvest.target.label}), one at a time, in the folder ` +
            [...new Set(records.map((r) => `“${corpus_folder(corpus_of(r.k))}”`))].join(", ") + "." +
            (again ? ` ${again} of them were already added during this visit: they would be there twice.` : "") +
            (long.length ? ` ${long.length} have more than ${MAX_IMAGES} images: only their first ${MAX_IMAGES} go in.` : ""),
        { confirm: `Add ${records.length}` });
        if (!ok) return;
    } else if (long.length) {
        const ok = await ask(`This record has ${Math.max(records[0].m.length, known(records[0]).count)} images.\n\nThe Arvest document gets the first ${MAX_IMAGES}; the others stay on the site of ${config.source}.`, { confirm: "Add it" });
        if (!ok) return;
    }

    adding = { keys: records.map((r) => r.key), done: 0, step: "" };
    const failed = [];
    for (const r of records) {
        const set_step = (text) => {
            adding.step = text;
            detail_status = { key: r.key, kind: "busy", text };
            if (state.open === r.key) draw_detail();
            draw_selbar();
        };
        set_step("Starting…");
        try {
            const made = await arvest.add_document(await arvest_document(r, set_step), set_step);
            added.set(r.key, made.id);
            state.picked.delete(r.key);
            const extra = made.notes.length ? ` (${made.notes.join("; ")})` : "";
            const where = `In your Arvest documents, folder ${corpus_folder(corpus_of(r.k))}`;
            detail_status = { key: r.key, kind: made.notes.length ? "err" : "ok", text: `${where}${extra}.` };
            if (records.length === 1) toast(`“${clip(r.t, 60)}” is in your Arvest documents, folder ${corpus_folder(corpus_of(r.k))}${extra}.`, { link: { href: made.url, label: "Open Arvest" } });
        } catch (e) {
            const message = e instanceof ArvestError ? e.message : `Something went wrong (${e.message}).`;
            detail_status = { key: r.key, kind: "err", text: `Not added. ${message}` };
            failed.push([r, message]);
            if (records.length === 1) toast(`Not added. ${message}`, { error: true });
            if (e.kind === "expired" || e.kind === "network" || e.kind === "made-unknown") break;   // nothing more is sent
        }
        adding.done += 1;
        draw_selbar();
    }
    const done = adding.done - failed.length;
    adding = null;
    refresh();
    if (records.length > 1) {
        if (!failed.length) toast(`${done} documents are in your Arvest documents.`, { link: { href: arvest.target.app + "/documents", label: "Open Arvest" } });
        else await tell(`${done} of ${records.length} documents were added.\n\n` +
            failed.map(([r, m]) => `“${clip(r.t, 50)}”: ${m}`).join("\n") +
            (done + failed.length < records.length ? `\n\nThe ${records.length - done - failed.length} after it were not sent. Those not added stay chosen.` : ""),
        { title: "Not everything was added" });
    }
}

// ------------------------------------------------------------------ the rail's width

// A preference of the person at this computer (not of an Arvest account): kept bare.
const RAIL = { key: "arvest-learn-rail-width", usual: 300, min: 220, max: () => Math.max(260, Math.round(innerWidth * 0.5)) };

function set_rail(width, save = true) {
    const w = Math.round(Math.min(Math.max(width, RAIL.min), RAIL.max()));
    document.documentElement.style.setProperty("--rail-w", `${w}px`);
    $("splitter").setAttribute("aria-valuenow", String(w));
    if (save) { try { localStorage.setItem(RAIL.key, String(w)); } catch (e) { /* private mode */ } }
    return w;
}

function rail_splitter() {
    const bar = $("splitter");
    bar.setAttribute("aria-valuemin", String(RAIL.min));
    const kept = Number(localStorage.getItem(RAIL.key));
    if (kept) set_rail(kept, false);
    bar.addEventListener("pointerdown", (e) => {
        if (e.button !== 0) return;
        e.preventDefault();
        const start_x = e.clientX, start_w = document.querySelector(".rail").getBoundingClientRect().width;
        bar.setPointerCapture(e.pointerId);   // the handle's own drag: nothing inside it to click
        bar.classList.add("dragging");
        document.body.classList.add("resizing");
        const move = (ev) => set_rail(start_w + ev.clientX - start_x, false);
        const up = (ev) => {
            bar.removeEventListener("pointermove", move);
            bar.removeEventListener("pointerup", up);
            bar.removeEventListener("pointercancel", up);
            bar.classList.remove("dragging");
            document.body.classList.remove("resizing");
            set_rail(start_w + ev.clientX - start_x);
        };
        bar.addEventListener("pointermove", move);
        bar.addEventListener("pointerup", up);
        bar.addEventListener("pointercancel", up);
    });
    bar.addEventListener("dblclick", () => set_rail(RAIL.usual));
    bar.addEventListener("keydown", (e) => {
        const now = document.querySelector(".rail").getBoundingClientRect().width;
        const step = e.shiftKey ? 60 : 20;
        if (e.key === "ArrowLeft") { e.preventDefault(); set_rail(now - step); }
        else if (e.key === "ArrowRight") { e.preventDefault(); set_rail(now + step); }
        else if (e.key === "Home") { e.preventDefault(); set_rail(RAIL.usual); }
    });
    addEventListener("resize", () => {
        const now = document.querySelector(".rail").getBoundingClientRect().width;
        if (now > RAIL.max()) set_rail(now, false);
    });
}

// ------------------------------------------------------------------ preferences, start

function save_prefs() {
    try { localStorage.setItem(`arvest-learn-prefs:${COLLECTION}`, JSON.stringify({ corpora: [...state.corpora], sort: state.sort, dir: state.dir, view: state.view })); } catch (e) { /* private mode */ }
}

function read_prefs() {
    try { return JSON.parse(localStorage.getItem(`arvest-learn-prefs:${COLLECTION}`) ?? "null"); } catch (e) { return null; }
}

const SORT_LABELS = { ...Object.fromEntries(SORTS), corpus: "Corpus", path: "Classification", images: "Images" };

function draw_sort() {
    $("sort").textContent = `Sort: ${SORT_LABELS[state.sort] ?? "Archival order"}${state.sort !== "order" ? (state.dir === "desc" ? " ▼" : " ▲") : ""}`;
    $("view-grid").setAttribute("aria-pressed", String(state.view === "grid"));
    $("view-list").setAttribute("aria-pressed", String(state.view === "list"));
}

async function start() {
    rail_splitter();
    draw_account();
    try {
        config = await (await fetch(`${BASE}corpora.json`)).json();
        built = await fetch(`${BASE}corpus/index.json`).then((r) => (r.ok ? r.json() : {})).catch(() => ({}));
    } catch (e) {
        $("results").replaceChildren(h("div", { class: "empty" }, h("h2", {}, "The corpora could not be read"), h("p", {}, "Reload the page.")));
        return;
    }
    document.title = `${config.name} · Arvest Learn`;
    $("coll-name").textContent = config.name;
    $("coll-sub").textContent = config.subtitle ?? "";
    $("credit").textContent = `A page of Arvest Learn, made with Arvest. ${config.credit ?? ""}`;
    // Ticked at first: ?corpus=a,b in the address, else those ticked last time, else every
    // corpus but the big ones (loaded when ticked).
    const prefs = read_prefs();
    const asked = (new URLSearchParams(location.search).get("corpus") ?? "").split(",").filter((id) => built[id]);
    const wanted = asked.length ? asked : prefs?.corpora?.filter((id) => built[id]) ?? [];
    state.corpora = new Set(wanted.length ? wanted : Object.keys(built).filter((id) => built[id].kb < BIG_KB));
    state.sort = prefs?.sort in SORTERS ? prefs.sort : "order";
    state.dir = prefs?.dir === "desc" ? "desc" : "asc";
    state.view = prefs?.view === "list" ? "list" : "grid";
    draw_sort();
    draw_corpora();
    refresh();
    state.corpora.forEach((id) => load_corpus(id));
    arvest.restore();

    let typing = null;
    $("q").addEventListener("input", (e) => {
        clearTimeout(typing);
        typing = setTimeout(() => { state.text = e.target.value; state.page = 0; refresh(); }, 150);
    });
    $("sort").addEventListener("click", (e) => open_menu(e.currentTarget, SORTS, state.sort, (v) => set_sort(v, "asc")));
    $("view-grid").addEventListener("click", () => set_view("grid"));
    $("view-list").addEventListener("click", () => set_view("list"));
    $("fold-corpora").addEventListener("click", () => { folds.corpora = !folds.corpora; draw_corpora(); });
    $("fold-filters").addEventListener("click", () => { folds.filters = !folds.filters; draw_filters(last_result); });
    $("all-corpora").addEventListener("click", () => Object.keys(built).forEach((id) => { if (!state.corpora.has(id)) toggle_corpus(id, true); }));
    $("no-corpora").addEventListener("click", () => { state.corpora.clear(); state.filters = {}; save_prefs(); draw_corpora(); refresh(); });
    $("clear-filters").addEventListener("click", () => { state.filters = {}; state.years = [null, null]; state.images_only = true; state.page = 0; refresh(); });
    // A click off the records closes the record card (on another card it opens that one instead)
    // and, on empty space (not a button, a field or a link), lets go of the records chosen, as in
    // a file browser. In a dialog, a menu, a message or the selection bar it does neither.
    document.addEventListener("click", (e) => {
        if (!e.isTrusted || !document.contains(e.target)) return;   // (a button redrawn by its own click)
        if (e.target.closest(".detail, .card, .lrow, .list thead, .modal-back, .adlg-back, .menu, .toast, #selbar, .splitter")) return;
        if (state.open) { state.open = null; draw_detail(); draw_results(); }
        if (state.picked.size && !e.target.closest("button, input, a, label, select, textarea, .rail, .chip")) {
            state.picked.clear();
            state.anchor = null;
            draw_results();
            draw_selbar();
        }
    });
    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && state.open && !document.querySelector(".modal-back,.adlg-back,.menu")) { state.open = null; draw_detail(); draw_results(); }
        if (e.key === "Escape" && !state.open && state.picked.size && !document.querySelector(".modal-back,.adlg-back,.menu")) { state.picked.clear(); draw_results(); draw_selbar(); }
        if (e.key === "/" && document.activeElement?.tagName !== "INPUT") { e.preventDefault(); $("q").focus(); }
    });
}

start();
