// node --test tests/
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { Finder, cell_value, column_kinds, column_roles, file_key, line_data, norm_key, parse_csv } from "../js/lists.js";

test("parse_csv: commas, semicolons, tabs, quotes, line breaks in quotes, a BOM, empty lines", () => {
    const a = parse_csv('﻿id,place,note\n1,"Paris, rue X","say ""hi"""\n\n2,Lyon,"two\nlines"\n');
    assert.equal(a.sep, ",");
    assert.deepEqual(a.header, ["id", "place", "note"]);
    assert.deepEqual(a.rows, [["1", "Paris, rue X", 'say "hi"'], ["2", "Lyon", "two\nlines"]]);
    const b = parse_csv("fichier;rue;année\r\nFRAN_1_L-medium.jpg;Arbre-Sec (rue de l');1809\r\n");
    assert.equal(b.sep, ";");
    assert.deepEqual(b.rows, [["FRAN_1_L-medium.jpg", "Arbre-Sec (rue de l')", "1809"]]);
    assert.deepEqual(parse_csv("id\tx\n7\t\n").rows, [["7", ""]]);
    assert.deepEqual(parse_csv("id,a,b\n1\n").rows, [["1", "", ""]]);   // short lines filled
});

test("column_roles: the identifier named or first, collection and corpus, the rest is Data", () => {
    assert.deepEqual(column_roles(["year", "Identifiant", "Corpus", "group"]),
        { id: 1, collection: null, corpus: 2, data: [{ index: 0, name: "year" }, { index: 3, name: "group" }] });
    assert.equal(column_roles(["record page", "x"]).id, 0);
    assert.equal(column_roles(["Fichier", "x"]).id, 0);
});

test("column_kinds and values: numbers, ISO dates, lists, text; empty cells left out", () => {
    const rows = [["1", "1936", "1751-01-16", "a | b", "x"], ["2", "", "1751-02", "c", "12"]];
    const data = [1, 2, 3, 4].map((index) => ({ index, name: `c${index}` }));
    const kinds = column_kinds(rows, data);
    assert.deepEqual(kinds, { c1: "number", c2: "date", c3: "list", c4: "text" });
    assert.deepEqual(line_data(rows[0], data, kinds), { c1: 1936, c2: "1751-01-16", c3: ["a", "b"], c4: "x" });
    assert.deepEqual(line_data(rows[1], data, kinds), { c2: "1751-02", c3: ["c"], c4: "12" });
    assert.equal(cell_value(" 2.5 ", "number"), 2.5);
});

test("keys: addresses and file names", () => {
    assert.equal(norm_key("https://www.loc.gov/item/2017877351/"), "loc.gov/item/2017877351");
    assert.equal(file_key("FRAN_0198_0002_L-medium.jpg"), "fran_0198_0002_l");
    assert.equal(file_key("https://tile.loc.gov/storage-services/service/pnp/fsa/8a19000/8a19084v.jpg"), "8a19084v");
});

test("Finder: identifiers, images, pages, call numbers, titles; ambiguity; narrowing", () => {
    const f = new Finder();
    f.add("pictoria", "cadastre", [
        { i: "d_1", a: "FRAN_IR_1", t: "Rue A", c: "CP/F/31/3", m: ["FRAN_0198_0002_L"] },
        { i: "d_1", a: "FRAN_IR_2", t: "Rue B", c: "CP/F/31/3", m: ["FRAN_0198_0003_L"] },
    ], (r) => `https://siv/UD/${r.a}/${r.i}`);
    f.add("pictoria", "photos-idf", [{ i: "photo_1", a: "FRAN_IR_3", t: "La plage", m: ["FRAN_0528_0054_L"] }]);
    f.add("fsa", "lange", [{ i: "2017745026", u: "https://www.loc.gov/item/2017745026/", t: "Radiator", c: "LC-USF33- 015325-M1 [P&P]",
        m: ["https://tile.loc.gov/storage-services/service/pnp/fsa/8b31000/8b31300/8b31311v.jpg"] }]);
    f.add("avignon", "recordings", [{ i: "jFWtVu5W3gs", t: "Liceu", v: "https://www.youtube.com/watch?v=jFWtVu5W3gs", m: ["https://i.ytimg.com/vi/jFWtVu5W3gs/hqdefault.jpg"] }]);
    const one = (id, o) => { const { found, by } = f.find(id, o); return [found.map((e) => `${e.corpus}:${e.r.a ?? ""}/${e.r.i}`), by]; };
    assert.deepEqual(one("FRAN_IR_2/d_1"), [["cadastre:FRAN_IR_2/d_1"], "identifier"]);
    assert.deepEqual(one("d_1")[0].length, 2);                                   // shared: ambiguous
    assert.deepEqual(one("FRAN_0198_0003_L-medium.jpg"), [["cadastre:FRAN_IR_2/d_1"], "identifier"]);
    assert.deepEqual(one("https://siv/UD/FRAN_IR_1/d_1"), [["cadastre:FRAN_IR_1/d_1"], "identifier"]);
    assert.deepEqual(one("8b31311v.jpg"), [["lange:/2017745026"], "identifier"]);
    assert.deepEqual(one("https://www.loc.gov/item/2017745026"), [["lange:/2017745026"], "identifier"]);
    assert.deepEqual(one("LC-USF33- 015325-M1 [P&P]"), [["lange:/2017745026"], "call number"]);
    assert.deepEqual(one("la plage"), [["photos-idf:FRAN_IR_3/photo_1"], "title"]);
    assert.deepEqual(one("https://youtu.be/jFWtVu5W3gs"), [["recordings:/jFWtVu5W3gs"], "identifier"]);
    assert.deepEqual(one("photo_1", { corpus: "cadastre" }), [[], null]);
    assert.deepEqual(one("2017745026", { collection: "fsa" })[0].length, 1);
});

test("the example lists: every line found once, in the collections' own data", () => {
    const lists = JSON.parse(readFileSync("data/lists/index.json", "utf8"));
    const f = new Finder();
    for (const coll of ["pictoria", "fsa", "avignon"]) {
        const config = JSON.parse(readFileSync(`data/collections/${coll}/corpora.json`, "utf8"));
        const built = JSON.parse(readFileSync(`data/collections/${coll}/corpus/index.json`, "utf8"));
        for (const cid of Object.keys(built)) {
            if (cid === "ecclesiastiques") continue;   // 31 MB, in none of the examples
            const c = config.corpora.find((x) => x.id === cid);
            f.add(coll, cid, JSON.parse(readFileSync(`data/collections/${coll}/corpus/${cid}.json`, "utf8")).records,
                (r) => (r.u ? r.u : r.a ? (c.record_url ?? config.record_url).replace("{ir}", r.a).replace("{id}", r.i) : null));
        }
    }
    for (const ex of lists) {
        const { header, rows } = parse_csv(readFileSync(ex.file, "utf8"));
        const roles = column_roles(header);
        assert.ok(roles.data.length >= 2, `${ex.id}: Data columns`);
        for (const row of rows) {
            const corpus = roles.corpus != null ? row[roles.corpus] : null;
            const collection = roles.collection != null ? row[roles.collection] : ex.collection;
            const { found } = f.find(row[roles.id], { collection, corpus });
            assert.equal(found.length, 1, `${ex.id}: ${row[roles.id]} found ${found.length} times`);
            assert.ok(found[0].r.m?.length, `${ex.id}: ${row[roles.id]} has an image`);
        }
    }
});
