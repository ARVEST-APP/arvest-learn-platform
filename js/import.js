// "Add a list to Arvest" (import.html): a CSV of records of the collections, with values of the
// visitor's own. The list is read (lists.js), each line's record found in the collections' data,
// and, before anything is sent, the staging table says what each line will do in the account:
// add a document (to its corpus's folder, as the collection page adds it: records.js), update the
// Data of the one already there (old → new), nothing, or why not. Then one button sends them, one
// at a time. A document is found again by the record's page kept in its metadata (arvest.js
// PAGE_KEY), else by its manifest's homepage (documents added before that key existed).
import { Catalogue, fold } from "./catalogue.js";
import { ArvestError, PAGE_KEY, clip, meta_of } from "./arvest.js";
import { account, arvest, toast } from "./account.js";
import { Collection, record_id } from "./records.js";
import { Finder, LIST_SEP, column_kinds, column_roles, line_data, parse_csv } from "./lists.js";
import { t, loc } from "./i18n.js";

const MAX_ADD = 50;   // documents made in one go (as the collection page's selection): the rest at the next run
const $ = (id) => document.getElementById(id);
function h(tag, attrs = {}, ...kids) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs ?? {})) {
        if (v == null || v === false) continue;
        if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
        else if (k === "class") e.className = v;
        else e.setAttribute(k, v === true ? "" : v);
    }
    for (const kid of kids.flat()) if (kid != null && kid !== false) e.append(kid.nodeType ? kid : String(kid));
    return e;
}
const nf = new Intl.NumberFormat(document.documentElement.lang === "fr" ? "fr-FR" : "en-US");

// ------------------------------------------------------------------ the collections' data

const finder = new Finder();
const colls = new Map();      // id -> { meta (platform.json), config, coll: Collection, built, catalogue }
let platform = null;

async function json(url) {
    const r = await fetch(url);
    if (!r.ok) throw new Error(`${url}: ${r.status}`);
    return r.json();
}

async function collection(id) {
    if (!colls.has(id)) {
        const [config, built] = await Promise.all([json(`data/collections/${id}/corpora.json`),
            json(`data/collections/${id}/corpus/index.json`).catch(() => ({}))]);
        colls.set(id, { meta: platform.collections.find((c) => c.id === id), config, built, coll: new Collection(id, config), catalogue: new Catalogue() });
    }
    return colls.get(id);
}

/** Reads a corpus's records (once), for the finder. */
async function read_corpus(id, cid, on_read) {
    const c = await collection(id);
    if (finder.loaded.has(`${id}/${cid}`) || !c.built[cid]) return;
    const corpus = c.coll.corpus_of(cid);
    on_read(t("Reading {coll} · {corpus} ({kb})…", { coll: loc(c.config, "name"), corpus: loc(corpus, "title"), kb: size(c.built[cid].kb) }));
    const data = await json(`data/collections/${id}/corpus/${cid}.json`);
    c.catalogue.add(cid, data);
    finder.add(id, cid, data.records, (r) => (r.m?.length || r.u || r.a ? c.coll.record_url(r) : null));
}
const size = (kb) => (kb > 1000 ? `${nf.format(Math.round(kb / 100) / 10)} MB` : `${nf.format(Math.max(1, Math.round(kb)))} KB`);

/** A collection or corpus as a line names it (its id, name, folder or title, in either language): its id, or null. */
function collection_named(name) {
    const f = fold(name);
    return platform.collections.find((c) => [c.id, c.name, c.title, c.fr?.title].some((x) => x && fold(x) === f))?.id
        ?? [...colls.values()].find((c) => [c.config.folder, c.config.name].some((x) => x && fold(x) === f))?.meta.id ?? null;
}
function corpus_named(name, coll_id) {
    const f = fold(name);
    for (const c of colls.values()) {
        if (coll_id && c.meta.id !== coll_id) continue;
        const hit = c.config.corpora.find((x) => [x.id, x.title, x.fr?.title].some((y) => y && fold(y) === f));
        if (hit) return { coll: c.meta.id, corpus: hit.id };
    }
    return null;
}

// ------------------------------------------------------------------ the list, and what it will do

let list = null;      // { header, rows, roles, kinds, lines }
let reading = 0;      // a newer reading cancels an older one
let running = null;   // { done, total } while sending
let in_arvest = null; // record page -> Arvest document (null: not connected, or not looked yet)
let looked_for = "";  // the account whose documents were looked in
let filter = null;    // a kind of line shown alone

/**
 * A line: { n (its line in the file), id, data, coll, corpus, entry ({collection, corpus, r}),
 *   kind: "add"|"update"|"same"|"later"|"unknown"|"ambiguous"|"missing"|"noimage"|"empty"|"twice"|"badplace",
 *   note, doc (the document already there), result: { ok, text } once sent }
 */
async function read_list(text) {
    const me = ++reading;
    const { header, rows } = parse_csv(text);
    if (!rows.length || !header.length) { list = null; draw(); return; }
    const roles = column_roles(header);
    const kinds = column_kinds(rows, roles.data);
    for (const c of platform.collections) await collection(c.id);   // their corpora's names (small files)
    const lines = rows.map((row, i) => {
        const line = { n: i + 2, id: row[roles.id] ?? "", data: line_data(row, roles.data, kinds), coll: null, corpus: null };
        if (roles.collection != null && row[roles.collection]) {
            line.coll = collection_named(row[roles.collection]);
            if (!line.coll) line.badplace = row[roles.collection];
        }
        if (roles.corpus != null && row[roles.corpus] && !line.badplace) {
            const hit = corpus_named(row[roles.corpus], line.coll);
            if (hit) Object.assign(line, hit);
            else line.badplace = row[roles.corpus];
        }
        return line;
    });
    list = { header, rows, roles, kinds, lines };
    in_arvest = null;
    filter = null;
    draw();

    // The collections' records, only those the lines need: small collections first; PictorIA's
    // corpora (large) when a line is still not found, or names one of them.
    const order = ["fsa", "avignon", ...platform.collections.map((c) => c.id).filter((id) => !["fsa", "avignon"].includes(id))];
    const on_read = (text) => { if (me === reading) { $("reading").hidden = false; $("reading").replaceChildren(h("span", { class: "spinner" }), text); } };
    try {
        for (const id of order) {
            const open = () => lines.filter((l) => l.id && !l.badplace && (!l.coll || l.coll === id) && !finder.find(l.id, { collection: l.coll, corpus: l.corpus }).found.length);
            let todo = open();
            if (!todo.length) continue;
            const c = await collection(id);
            const named = new Set(todo.map((l) => l.corpus).filter(Boolean));
            const all = todo.some((l) => !l.corpus);
            // smallest first: a list of photographs need not wait for the ecclesiastics' 31 MB
            const corpora = Object.keys(c.built).filter((cid) => all || named.has(cid)).sort((a, b) => c.built[a].kb - c.built[b].kb);
            for (const cid of corpora) {
                if (me !== reading) return;
                await read_corpus(id, cid, on_read);
                todo = open();
                if (!todo.length) break;
            }
        }
    } catch (e) {
        console.error(e);
        toast(t("The collections could not all be read: reload the page."), { error: true });
    }
    if (me !== reading) return;
    $("reading").hidden = true;
    find_lines();
    draw();
    await look_in_arvest();
}

function find_lines() {
    const seen = new Map();   // record key -> its first line
    for (const l of list.lines) {
        Object.assign(l, { entry: null, kind: null, note: "", doc: null, by: null });
        if (!l.id) { l.kind = "empty"; continue; }
        if (l.badplace) { l.kind = "badplace"; l.note = t("No collection or corpus is called “{x}”.", { x: l.badplace }); continue; }
        const { found, by } = finder.find(l.id, { collection: l.coll, corpus: l.corpus });
        if (!found.length) { l.kind = "missing"; continue; }
        if (found.length > 1) {
            l.kind = "ambiguous";
            l.note = t("{n} records have this {by}: give the identifier their card shows, or add a corpus column.", { n: found.length, by: t(by) });
            l.candidates = found.slice(0, 3);
            continue;
        }
        l.entry = found[0];
        l.by = by;
        const first = seen.get(l.entry.r.key);
        if (first) {
            l.kind = "twice";
            l.note = t("The same record as line {n}: its values join that line's.", { n: first.n });
            Object.assign(first.data, l.data);
            continue;
        }
        seen.set(l.entry.r.key, l);
    }
    stage();
}

/** What each found line will do, from what is in the account (when connected). */
function stage() {
    let adds = 0;
    for (const l of list.lines) {
        if (!l.entry || l.kind === "twice") continue;
        const { r } = l.entry;
        const c = colls.get(l.entry.collection);
        const page = c.coll.record_url(r);
        l.page = page;
        l.doc = in_arvest?.get(page) ?? null;
        if (l.result?.ok) continue;   // sent: its kind stays what it was
        if (l.doc) {
            const had = meta_of(l.doc).dimensions ?? {};
            l.changes = Object.entries(l.data).filter(([k, v]) => JSON.stringify(had[k]) !== JSON.stringify(v));
            l.had = had;
            l.kind = l.changes.length || !meta_of(l.doc)[PAGE_KEY] ? "update" : "same";
        } else if (!r.m?.length && !r.v) {
            l.kind = "noimage";
            l.note = loc(c.coll.corpus_of(r.k), "no_images") ?? t("No image online for this record: it cannot become a document.");
        } else {
            adds += 1;
            l.kind = adds > MAX_ADD ? "later" : "add";
        }
    }
}

/** The account's documents made from these records: by the page kept in their metadata, else
 *  (documents added before it was kept) by their manifest's homepage, read only for those titled
 *  like a record of the list. */
async function look_in_arvest() {
    if (!list || !arvest.connected || running) return;
    const who = `${arvest.target.id}:${arvest.profile.id}`;
    const status = $("reading");
    status.hidden = false;
    status.replaceChildren(h("span", { class: "spinner" }), t("Looking in your Arvest documents…"));
    try {
        const docs = await arvest.own_documents();
        const found = new Map();
        const rest = [];
        for (const m of docs) {
            const page = meta_of(m)[PAGE_KEY];
            if (page) { if (!found.has(page)) found.set(page, m); } else rest.push(m);
        }
        const wanted = list.lines.filter((l) => l.entry && l.kind !== "twice" && !found.has(colls.get(l.entry.collection).coll.record_url(l.entry.r)));
        const titles = new Set(wanted.map((l) => fold(clip(l.entry.r.t, 200)).replace(/…$/, "").slice(0, 80)));
        const maybe = rest.filter((m) => titles.has(fold(m.title).replace(/…$/, "").slice(0, 80)));
        for (const m of maybe) {
            const content = await arvest.manifest_json(m);
            for (const hp of content?.homepage ?? []) if (hp?.id && !found.has(hp.id)) found.set(hp.id, m);
        }
        in_arvest = found;
        looked_for = who;
    } catch (e) {
        in_arvest = null;
        toast(e instanceof ArvestError ? e.message : t("Your Arvest documents could not be read ({x}).", { x: e.message }), { error: true });
    }
    status.hidden = true;
    stage();
    draw();
}

// ------------------------------------------------------------------ drawing

const KINDS = {
    add: { label: () => t("Add"), tip: () => t("A new document in your Arvest, in its corpus's folder, with these values as its Data"), cls: "add" },
    update: { label: () => t("Update"), tip: () => t("Already in your Arvest: these values go into its Data"), cls: "update" },
    same: { label: () => t("No change"), tip: () => t("Already in your Arvest, with these values"), cls: "same" },
    later: { label: () => t("Next time"), tip: () => t("At most {n} documents are made at a time: send the list again for these", { n: MAX_ADD }), cls: "same" },
    twice: { label: () => t("Twice"), cls: "same" },
    noimage: { label: () => t("Cannot add"), cls: "warn" },
    ambiguous: { label: () => t("Ambiguous"), cls: "warn" },
    missing: { label: () => t("Not found"), tip: () => t("No record of the collections has this identifier"), cls: "warn" },
    badplace: { label: () => t("Not found"), cls: "warn" },
    empty: { label: () => t("No identifier"), cls: "warn" },
};

function thumb(entry) {
    const { r, collection: id } = entry;
    const c = colls.get(id);
    const name = r.tn ?? r.m?.[0];
    const box = h("span", { class: "imp-thumb" });
    if (name) {
        const img = h("img", { src: c.coll.image_url(name, r.k), alt: "", loading: "lazy", decoding: "async" });
        img.addEventListener("error", () => img.remove());
        box.append(img);
    }
    return box;
}

const show_value = (v) => (Array.isArray(v) ? v.join(` ${LIST_SEP} `) : v == null ? "" : String(v));

function draw_summary() {
    const counts = {};
    for (const l of list.lines) if (l.kind) counts[l.kind] = (counts[l.kind] ?? 0) + 1;
    const order = ["add", "update", "same", "later", "twice", "noimage", "ambiguous", "missing", "badplace", "empty"];
    const chip = (kind, n) => h("button", { type: "button", class: `chip toggle imp-k ${KINDS[kind].cls}`, "aria-pressed": filter === kind ? "true" : "false",
        "data-tip": t("Show these lines alone"), onclick: () => { filter = filter === kind ? null : kind; draw(); } },
        h("b", {}, nf.format(n)), " ", KINDS[kind].label());
    $("summary").replaceChildren(...[
        h("span", { class: "imp-total" }, t("{n} lines", { n: nf.format(list.lines.length) })),
        ...order.filter((k) => counts[k] && !(k === "badplace" && counts.missing)).map((k) => chip(k, k === "missing" ? counts.missing + (counts.badplace ?? 0) : counts[k])),
        filter ? h("button", { type: "button", class: "linkbtn", onclick: () => { filter = null; draw(); } }, t("Show all")) : null].filter(Boolean));
    const data = list.roles.data;
    const kind_label = { number: t("number"), date: t("date"), list: t("list"), text: t("text") };
    $("kinds").replaceChildren(...[
        h("span", { class: "muted" }, t("Identifier: column “{x}”.", { x: list.header[list.roles.id] })),
        list.roles.collection != null || list.roles.corpus != null ? h("span", { class: "muted" }, t("Where to look: “{x}”.", { x: [list.roles.collection, list.roles.corpus].filter((x) => x != null).map((x) => list.header[x]).join("”, “") })) : null,
        data.length ? h("span", { class: "muted" }, t("Data:")) : h("span", { class: "muted" }, t("No other column: no Data, the records are only added.")),
        ...data.map(({ name }) => h("span", { class: "tag", "data-tip": t("Data value “{x}”, read as a {k}", { x: name, k: kind_label[list.kinds[name]] }) }, name, h("span", { class: "muted" }, `\u00a0· ${kind_label[list.kinds[name]]}`)))].filter(Boolean));
}

function draw_table() {
    const data = list.roles.data;
    const head = h("tr", {},
        h("th", { class: "plain n" }, "#"),
        h("th", { class: "plain" }, t("Identifier")),
        h("th", { class: "plain" }, t("Record")),
        h("th", { class: "plain" }, t("What it will do")),
        ...data.map(({ name }) => h("th", { class: "plain" }, name)));
    const rows = list.lines.filter((l) => !filter || l.kind === filter || (filter === "missing" && l.kind === "badplace")).map((l) => {
        const k = KINDS[l.kind] ?? { label: () => "…", cls: "same" };
        const e = l.entry;
        const c = e && colls.get(e.collection);
        const record = e
            ? h("div", { class: "imp-rec" }, thumb(e),
                h("div", {},
                    h("a", { href: c.coll.record_url(e.r), target: "_blank", rel: "noopener", class: "imp-title" }, clip(e.r.t, 110)),
                    h("div", { class: "muted" }, `${loc(c.config, "name")} › ${loc(c.coll.corpus_of(e.r.k), "title")}`, " · ", record_id(e.r),
                        l.by && l.by !== "identifier" ? h("span", { class: "imp-by" }, ` · ${t("found by its {by}", { by: t(l.by) })}`) : null)))
            : h("span", { class: "muted" }, l.note || (l.kind ? "—" : t("Looking…")));
        let will = h("span", { class: `imp-will ${k.cls}`, "data-tip": k.tip?.() ?? null }, k.label());
        let detail = null;
        if (l.result) detail = h("div", { class: "imp-res " + (l.result.ok ? "ok" : "err") }, l.result.text);
        else if (l.kind === "add") detail = h("div", { class: "muted" }, t("to {f}", { f: c.coll.folder(c.coll.corpus_of(e.r.k)) }));
        else if (l.kind === "update" && !l.changes.length) detail = h("div", { class: "muted" }, t("its record noted, to find it faster"));
        else if (e && l.note) detail = h("div", { class: "muted" }, l.note);
        if (running?.line === l) will = h("span", { class: "imp-will busy" }, h("span", { class: "spinner" }), running.step || t("Sending…"));
        const cells = data.map(({ name }) => {
            const now = l.data[name];
            if (now === undefined) return h("td", { class: "imp-v empty" }, l.doc && l.had?.[name] !== undefined ? h("span", { class: "muted" }, show_value(l.had[name])) : "");
            if (l.doc && l.had) {
                const was = l.had[name];
                if (JSON.stringify(was) === JSON.stringify(now)) return h("td", { class: "imp-v" }, show_value(now));
                return h("td", { class: "imp-v changed" }, was !== undefined ? h("s", { class: "muted" }, show_value(was)) : null, was !== undefined ? " → " : null, h("b", {}, show_value(now)));
            }
            return h("td", { class: "imp-v" + (l.entry && ["add", "later"].includes(l.kind) ? " new" : "") }, show_value(now));
        });
        return h("tr", { class: `lrow imp-${l.kind ?? "wait"}` },
            h("td", { class: "n muted" }, String(l.n)),
            h("td", { class: "imp-id" }, h("code", {}, clip(l.id, 60))),
            h("td", {}, record),
            h("td", { class: "imp-will-cell" }, will, detail),
            ...cells);
    });
    $("table").replaceChildren(h("thead", {}, head), h("tbody", {}, ...rows));
}

function draw_go() {
    const box = $("go");
    const n = (k) => list.lines.filter((l) => l.kind === k && !l.result?.ok).length;
    const adds = n("add"), updates = n("update");
    if (!arvest.connected) {
        box.replaceChildren(
            h("p", {}, t("Connect to Arvest to see which records are already in your account: those have their Data updated, the others are added.")),
            h("button", { type: "button", class: "btn external", onclick: () => acct.login() }, t("Connect to Arvest")));
        return;
    }
    if (running) {
        box.replaceChildren(h("p", { class: "imp-progress", role: "status" }, h("span", { class: "spinner" }),
            t("Sending line {a} of {b}…", { a: running.done + 1, b: running.total })),
            h("progress", { max: String(running.total), value: String(running.done) }));
        return;
    }
    if (!adds && !updates) {
        const sent = list.lines.filter((l) => l.result?.ok).length;
        box.replaceChildren(...[h("p", {}, sent ? t("Done: every line that could be sent is in your Arvest.") : t("Nothing to send: no line adds or updates a document.")),
            sent ? h("a", { class: "btn external", href: `${arvest.target.app}/documents`, target: "_blank", rel: "noopener" }, t("Open Arvest ↗")) : null].filter(Boolean));
        return;
    }
    const folders = [...new Set(list.lines.filter((l) => l.kind === "add").map((l) => colls.get(l.entry.collection).coll.folder(colls.get(l.entry.collection).coll.corpus_of(l.entry.r.k))))];
    const label = adds && updates ? t("Add {a} and update {b}", { a: adds, b: updates }) : adds ? t("Add {n} to Arvest", { n: adds }) : t("Update {n} in Arvest", { n: updates });
    box.replaceChildren(
        h("p", {}, t("In the documents of {name} ({label}):", { name: arvest.name, label: arvest.target.label })),
        h("ul", { class: "imp-plan" },
            adds ? h("li", {}, t("{n} new documents, one at a time, in {f}", { n: adds, f: folders.map((f) => `“${f}”`).join(", ") })) : null,
            updates ? h("li", {}, t("{n} documents already there: their Data updated (other values kept)", { n: updates })) : null,
            n("later") ? h("li", { class: "muted" }, t("{n} more to add next time (at most {max} at a time)", { n: n("later"), max: MAX_ADD })) : null),
        h("button", { type: "button", class: "btn create", onclick: send }, label));
}

function draw() {
    const has = !!list;
    $("step-stage").hidden = !has;
    $("step-go").hidden = !has || !list.lines.some((l) => l.kind);
    if (!has) return;
    draw_summary();
    draw_table();
    if (!$("step-go").hidden) draw_go();
}

// ------------------------------------------------------------------ sending

const types_of = (data) => Object.fromEntries(Object.keys(data).filter((k) => list.kinds[k] !== "text").map((k) => [k, list.kinds[k]]));

async function send() {
    if (running) return;
    if (!arvest.connected && !(await acct.login())) return;
    if (looked_for !== `${arvest.target.id}:${arvest.profile.id}`) { await look_in_arvest(); return; }   // another account: stage again first
    const todo = list.lines.filter((l) => (l.kind === "add" || l.kind === "update") && !l.result?.ok);
    running = { done: 0, total: todo.length, line: null, step: "" };
    let stopped = false;
    for (const l of todo) {
        running.line = l;
        running.step = "";
        draw();
        const c = colls.get(l.entry.collection);
        try {
            if (l.kind === "update") {
                await arvest.set_data(l.doc, l.data, types_of(l.data), { [PAGE_KEY]: l.page });
                l.result = { ok: true, text: l.changes.length ? t("Data updated") : t("Its record noted") };
            } else {
                const doc = await c.coll.document(l.entry.r, (s) => { running.step = s; draw_table(); });
                doc.data = l.data;
                doc.types = types_of(l.data);
                const made = await arvest.add_document(doc, (s) => { running.step = s; draw_table(); });
                in_arvest?.set(l.page, made.manifest);
                l.result = { ok: !made.notes.length, text: made.notes.length ? `${t("Added")} (${made.notes.join("; ")})` : t("Added, in {f}", { f: doc.folder }) };
                if (made.notes.length) l.result.ok = true;   // it is there: not to be added again
            }
        } catch (e) {
            l.result = { ok: false, text: e instanceof ArvestError ? e.message : t("Something went wrong ({x}).", { x: e.message }) };
            if (e.kind === "expired" || e.kind === "network" || e.kind === "made-unknown") { stopped = true; }
        }
        running.done += 1;
        if (stopped) break;
    }
    const failed = todo.filter((l) => l.result && !l.result.ok);
    const sent = todo.filter((l) => l.result?.ok).length;
    running = null;
    stage();   // "next time" lines move up
    draw();
    if (!failed.length && !stopped) toast(t("{n} lines are in your Arvest.", { n: sent }), { link: { href: `${arvest.target.app}/documents`, label: t("Open Arvest") } });
    else await tell(t("{a} of {b} lines were sent.", { a: sent, b: todo.length }) + "\n\n" +
        failed.map((l) => t("Line {n}: {x}", { n: l.n, x: l.result.text })).join("\n") +
        (stopped ? "\n\n" + t("The lines after it were not sent: send the list again once Arvest answers.") : ""),
    { title: t("Not everything was sent") });
}

// ------------------------------------------------------------------ the page

let acct = null;
let typing = null;

function use_text(text, { show = true } = {}) {
    if (show) $("paste").value = text;
    read_list(text);
}

async function examples() {
    let lists = [];
    try { lists = await json("data/lists/index.json"); } catch (e) { return; }
    $("examples").replaceChildren(...lists.map((ex) => {
        const coll = ex.collection ? platform.collections.find((c) => c.id === ex.collection) : null;
        return h("div", { class: "imp-ex" },
            h("button", { type: "button", class: "imp-ex-btn", "data-tip": loc(ex, "about"),
                onclick: async () => { use_text(await (await fetch(ex.file)).text()); $("step-stage").scrollIntoView({ behavior: "smooth", block: "start" }); } },
                h("b", {}, loc(ex, "title")),
                h("span", { class: "muted" }, `${coll ? loc(coll, "name") : t("Every collection")} · ${t("{n} lines", { n: ex.lines })}`)),
            h("a", { class: "iconbtn imp-ex-dl", href: ex.file, download: `${ex.id}.csv`, "aria-label": t("Download {x}", { x: `${ex.id}.csv` }), "data-tip": t("Download it, to start your own from it") }, "↓"));
    }));
}

async function start() {
    acct = account($("account"), { busy: () => !!running, on_change: () => {
        if (!list) return;
        if (arvest.connected && looked_for !== `${arvest.target.id}:${arvest.profile.id}`) look_in_arvest();
        else if (!arvest.connected) { in_arvest = null; looked_for = ""; stage(); draw(); }
    } });
    try { platform = await json("data/platform.json"); } catch (e) { toast(t("The collections could not be read: reload the page."), { error: true }); return; }
    examples();
    $("paste").addEventListener("input", () => { clearTimeout(typing); typing = setTimeout(() => read_list($("paste").value), 400); });
    $("file").addEventListener("change", async (e) => { const f = e.target.files?.[0]; if (f) use_text(await f.text()); e.target.value = ""; });
    const drop = $("drop");
    drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("over"); });
    drop.addEventListener("dragleave", () => drop.classList.remove("over"));
    drop.addEventListener("drop", async (e) => {
        e.preventDefault();
        drop.classList.remove("over");
        const f = e.dataTransfer?.files?.[0];
        if (f) use_text(await f.text());
    });
    const asked = new URLSearchParams(location.search).get("list");   // ?list=<example id>
    if (asked && /^[\w-]+$/.test(asked)) use_text(await (await fetch(`data/lists/${asked}.csv`)).text());
}

start();
