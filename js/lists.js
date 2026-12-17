// A list of records to add to Arvest (import.html): a CSV table read, its columns' roles, its
// values typed for Arvest's Data, and each line's record found in the collections.
// No DOM here (tests: tests/lists.test.mjs). The notebook "Add a list of records" does the same
// in Python (tools/make_notebooks.py, LIST_CODE): change both.
//
// A line names one record by its identifier, in any of the forms the collections give it:
//   its identifier as the record card shows it   FRAN_IR_058572/d_1 · 2017877351 · TelAviv1981
//   the name of one of its images (as saved)     FRAN_0198_0002_L-medium.jpg · 8a19084v.jpg
//   its page at the source                       https://www.loc.gov/item/2017877351/
//   its call number, or its title                when no other record has the same
// Optional columns `collection` and `corpus` narrow the search; every other column is a Data value.

import { fold } from "./catalogue.js";

/** Separates a list's values in one cell: "Paris | Lyon" (as the notebooks write them). */
export const LIST_SEP = "|";

// Column names (folded) and their roles. The identifier is the first column when none is named.
const ID_NAMES = ["id", "identifier", "identifiant", "record", "notice", "file", "filename", "file name", "fichier", "nom du fichier", "image", "ark"];
const COLLECTION_NAMES = ["collection"];
const CORPUS_NAMES = ["corpus"];

/**
 * A CSV table: its header and rows of cells. Commas, semicolons (a spreadsheet in French) or
 * tabs, whichever the header line holds most of; quoted cells may hold them, and line breaks.
 * Empty lines are left out.
 */
export function parse_csv(text) {
    text = String(text ?? "").replace(/^﻿/, "");
    const first = text.split(/\r?\n/, 1)[0] ?? "";
    const outside = first.replace(/"[^"]*"/g, "");
    const sep = [",", ";", "\t"].map((s) => [s, outside.split(s).length]).sort((a, b) => b[1] - a[1])[0][0];
    const rows = [];
    let row = [], cell = "", quoted = false;
    for (let i = 0; i < text.length; i++) {
        const ch = text[i];
        if (quoted) {
            if (ch === '"' && text[i + 1] === '"') { cell += '"'; i++; }
            else if (ch === '"') quoted = false;
            else cell += ch;
        } else if (ch === '"' && cell.trim() === "") { quoted = true; cell = ""; }
        else if (ch === sep) { row.push(cell.trim()); cell = ""; }
        else if (ch === "\n" || ch === "\r") {
            if (ch === "\r" && text[i + 1] === "\n") i++;
            row.push(cell.trim()); cell = "";
            rows.push(row); row = [];
        } else cell += ch;
    }
    if (cell !== "" || row.length) { row.push(cell.trim()); rows.push(row); }
    const kept = rows.filter((r) => r.some((c) => c !== ""));
    const header = (kept.shift() ?? []).map((h, n) => h || `column ${n + 1}`);
    return { header, rows: kept.map((r) => header.map((_, n) => r[n] ?? "")), sep };
}

/** Which column says what: { id, collection, corpus } (indexes, or null) and `data`: [{ index, name }]. */
export function column_roles(header) {
    const names = header.map((h) => fold(h));
    const find = (list) => { const n = names.findIndex((x) => list.includes(x)); return n < 0 ? null : n; };
    let id = find(ID_NAMES);
    if (id == null && header.length) id = 0;
    const collection = find(COLLECTION_NAMES);
    const corpus = find(CORPUS_NAMES);
    const data = header.map((name, index) => ({ index, name: name.trim() }))
        .filter(({ index }) => index !== id && index !== collection && index !== corpus);
    return { id, collection, corpus, data };
}

const NUMBER = /^-?\d+(\.\d+)?$/;
const DATE = /^\d{4}-\d{2}(-\d{2})?$/;

/**
 * The kind of each Data column, from all its cells: "number" when every value is one, "date"
 * when every value is an ISO date, "list" when a value holds LIST_SEP, else "text".
 * @returns {Record<string, "number"|"date"|"list"|"text">}
 */
export function column_kinds(rows, data_columns) {
    const kinds = {};
    for (const { index, name } of data_columns) {
        const cells = rows.map((r) => r[index]).filter((c) => c !== "" && c != null);
        kinds[name] = !cells.length ? "text"
            : cells.some((c) => c.includes(LIST_SEP)) ? "list"
            : cells.every((c) => NUMBER.test(c)) ? "number"
            : cells.every((c) => DATE.test(c)) ? "date" : "text";
    }
    return kinds;
}

/** One cell as a Data value of its column's kind; undefined when empty (the value is left as it is). */
export function cell_value(cell, kind) {
    const c = String(cell ?? "").trim();
    if (c === "") return undefined;
    if (kind === "number") return Number(c);
    if (kind === "list") return c.split(LIST_SEP).map((x) => x.trim()).filter(Boolean);
    return c;
}

/** A line's Data: { name: value } for its cells that are not empty. */
export function line_data(row, data_columns, kinds) {
    const out = {};
    for (const { index, name } of data_columns) {
        const v = cell_value(row[index], kinds[name]);
        if (v !== undefined && name) out[name] = v;
    }
    return out;
}

// ------------------------------------------------------------------ finding the records

/** An identifier as it is looked up: no case, no "http(s)://www.", no slash at the end. */
export function norm_key(s) {
    let k = String(s ?? "").trim();
    try { k = decodeURIComponent(k); } catch (e) { /* as it is */ }
    return k.toLowerCase().replace(/^https?:\/\/(www\.)?/, "").replace(/[?#].*$/, "").replace(/\/+$/, "");
}

/** A file's name without its folder, extension or "-medium" ("…/FRAN_0198_0002_L-medium.jpg" -> "fran_0198_0002_l"). */
export function file_key(s) {
    const base = norm_key(s).split("/").pop() ?? "";
    return base.replace(/\.(jpe?g|png|webp|tiff?|gif)$/, "").replace(/-(medium|small|large|thumb)$/, "");
}

/** A YouTube video's id in its address. */
const youtube_id = (url) => String(url ?? "").match(/(?:v=|youtu\.be\/|embed\/)([\w-]{11})/)?.[1] ?? null;

/**
 * The records of the collections read so far, found by any of their identifiers. Strong keys
 * (identifier, image name, page, video) first; then call number; then title.
 */
export class Finder {
    constructor() {
        this.strong = new Map();
        this.calls = new Map();
        this.titles = new Map();
        this.loaded = new Set();   // "collection/corpus"
    }

    static _put(map, key, entry) {
        if (!key) return;
        const list = map.get(key);
        if (!list) map.set(key, [entry]);
        else if (!list.includes(entry)) list.push(entry);
    }

    /** Adds a corpus's records. `page_of(r)`: the record's page at its source (Collection.record_url). */
    add(collection, corpus, records, page_of = () => null) {
        const id = `${collection}/${corpus}`;
        if (this.loaded.has(id)) return;
        this.loaded.add(id);
        for (const r of records) {
            const entry = { collection, corpus, r };
            const put = (k) => Finder._put(this.strong, k, entry);
            put(norm_key(r.i));
            if (r.a) { put(norm_key(`${r.a}/${r.i}`)); put(norm_key(`${r.a}:${r.i}`)); }
            for (const m of r.m ?? []) put(file_key(m));
            if (r.v) { put(norm_key(r.v)); put(norm_key(youtube_id(r.v))); }
            if (r.u) put(norm_key(r.u));
            const page = page_of(r);
            if (page) put(norm_key(page));
            Finder._put(this.calls, norm_key(r.c), entry);
            Finder._put(this.titles, fold(r.t), entry);
        }
    }

    /**
     * The records an identifier names, among those of `collection` and `corpus` when given:
     * { found: entries, by: "identifier"|"call number"|"title"|null }. Several: it is ambiguous.
     */
    find(identifier, { collection = null, corpus = null } = {}) {
        const ok = (e) => (!collection || e.collection === collection) && (!corpus || e.corpus === corpus);
        const tries = [
            ["identifier", this.strong, norm_key(identifier)],
            ["identifier", this.strong, file_key(identifier)],
            ["call number", this.calls, norm_key(identifier)],
            ["title", this.titles, fold(identifier)],
        ];
        for (const [by, map, key] of tries) {
            if (!key) continue;
            const found = (map.get(key) ?? []).filter(ok);
            if (found.length) return { found, by };
        }
        return { found: [], by: null };
    }
}
