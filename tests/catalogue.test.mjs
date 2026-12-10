// node --test tests/
import test from "node:test";
import assert from "node:assert/strict";
import { Catalogue, fold, words } from "../js/catalogue.js";

const rec = (i, extra) => ({ i, a: "FRAN_IR_1", t: `Doc ${i}`, m: ["IMG_" + i], ...extra });
function sample() {
    const c = new Catalogue();
    c.add("photos", { records: [
        rec("a", { t: "Église Saint-Éloi", p: ["Oise", "Boran"], g: ["Boran (Oise)"], y: [1935, 1935], d: "1935" }),
        rec("b", { t: "La plage", p: ["Oise", "Boran"], y: [1936, 1936] }),
        rec("c", { t: "Le marché", p: ["Seine", "Montrouge"], y: [1933, 1938] }),
        rec("d", { t: "Sans image", p: ["Seine", "Montrouge"], m: [] }),
    ] });
    c.add("cadastre", { records: [rec("e", { a: "FRAN_IR_2", t: "Rue de la Paix", p: ["1er arrondissement"] })] });
    return c;
}

test("fold and words: no accents, quotes kept whole", () => {
    assert.equal(fold("  Église   Saint-Éloi "), "eglise saint-eloi");
    assert.deepEqual(words('porte "cochère du roi" Éloi'), ["porte", "cochere du roi", "eloi"]);
});

test("only the corpora asked, images only when asked", () => {
    const c = sample();
    assert.equal(c.query({ corpora: ["photos"] }).items.length, 4);
    assert.equal(c.query({ corpora: ["photos"], images_only: true }).items.length, 3);
    assert.equal(c.query({ corpora: ["photos", "cadastre"], images_only: true }).items.length, 4);
    assert.equal(c.query({ corpora: [] }).items.length, 0);
});

test("search: every word, accents ignored, in any field", () => {
    const c = sample();
    assert.deepEqual(c.query({ corpora: ["photos"], text: "eglise eloi" }).items.map((r) => r.i), ["a"]);
    assert.deepEqual(c.query({ corpora: ["photos"], text: "montrouge" }).items.map((r) => r.i), ["c", "d"]);
    assert.equal(c.query({ corpora: ["photos"], text: "eglise montrouge" }).items.length, 0);
});

test("a value's count is what choosing it would give", () => {
    const c = sample();
    const q = c.query({ corpora: ["photos"], filters: { l0: ["Oise"] } });
    assert.deepEqual(q.items.map((r) => r.i), ["a", "b"]);
    // l0's own counts ignore the l0 filter; l1's follow it.
    assert.equal(q.counts.l0.get("Seine"), 2);
    assert.equal(q.counts.l1.get("Boran"), 2);
    assert.equal(q.counts.l1.get("Montrouge"), undefined);
});

test("dates overlap the range; records without dates drop out", () => {
    const c = sample();
    assert.deepEqual(c.query({ corpora: ["photos"], years: [1936, null] }).items.map((r) => r.i), ["b", "c"]);
    assert.deepEqual(c.query({ corpora: ["photos"], years: [null, 1934] }).items.map((r) => r.i), ["c"]);
});

test("sorting and keys", () => {
    const c = sample();
    assert.deepEqual(c.query({ corpora: ["photos"], sort: "title" }).items.map((r) => r.i), ["a", "b", "c", "d"]);
    assert.deepEqual(c.query({ corpora: ["photos"], sort: "date" }).items.map((r) => r.i), ["c", "a", "b", "d"]);
    // Descending; records without the value stay last either way.
    assert.deepEqual(c.query({ corpora: ["photos"], sort: "date", dir: "desc" }).items.map((r) => r.i), ["b", "a", "c", "d"]);
    assert.deepEqual(c.query({ corpora: ["photos"], sort: "title", dir: "desc" }).items.map((r) => r.i), ["d", "c", "b", "a"]);
    const keys = c.records.map((r) => r.key);
    assert.equal(new Set(keys).size, keys.length);
    c.add("photos", { records: [rec("z")] });   // twice: ignored
    assert.equal(c.records.length, 5);
    assert.deepEqual(c.year_span(["photos"]), [1933, 1938]);
});
