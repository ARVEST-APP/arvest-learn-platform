// The guides: guides.html (articles, challenges, reference) and encyclopedia.html (Arvest's
// help, data/guides/encyclopedia.json, built by tools/build_encyclopedia.py).
// Challenges come from data/guides/challenges.json. Both files are this repository's own text:
// their HTML (bold, keys, links) is shown as written.
import { account } from "./account.js";
import { t, loc } from "./i18n.js";

const $ = (id) => document.getElementById(id);
function h(tag, attrs = {}, ...kids) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
        if (v == null || v === false) continue;
        if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
        else if (k === "class") el.className = v;
        else if (k === "html") el.innerHTML = v;
        else el.setAttribute(k, v === true ? "" : v);
    }
    for (const kid of kids.flat()) if (kid != null && kid !== false) el.append(kid);
    return el;
}
const json = (url) => fetch(url).then((r) => (r.ok ? r.json() : Promise.reject(new Error(`${url}: ${r.status}`))));
const fold = (s) => String(s ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

account($("account"));

// ---------------------------------------------------------------- challenges

function challenge(c) {
    return h("details", { class: "ch", id: `ch-${c.id}` },
        h("summary", {},
            h("div", { class: "ch-tags" },
                h("span", { class: "tag task" }, loc(c, "level")),
                h("span", { class: "tag" }, t("about {n} min", { n: c.minutes }))),
            h("h3", {}, loc(c, "title")),
            h("p", {}, loc(c, "goal")),
            h("span", { class: "more" }, t("The steps ›"))),
        h("div", { class: "ch-body" },
            h("h4", {}, t("For")), h("p", {}, loc(c, "who")),
            h("h4", {}, t("Steps")), h("ol", {}, ...loc(c, "steps").map((s) => h("li", { html: s }))),
            h("h4", {}, t("What you end with")), h("p", {}, loc(c, "result")),
            h("h4", {}, t("Going further")), h("p", { html: loc(c, "further") }),
            h("h4", {}, t("Uses")),
            h("div", { class: "uses" }, ...c.uses.map((u) => h("a", { class: "btn ghost small", href: u.href }, u[document.documentElement.lang === "fr" ? "fr" : "en"])))));
}

async function guides_page() {
    try {
        const { challenges } = await json("data/guides/challenges.json");
        $("ch-projects").append(...challenges.filter((c) => c.kind === "project").map(challenge));
        $("ch-workflows").append(...challenges.filter((c) => c.kind === "workflow").map(challenge));
    } catch (e) {
        $("ch-projects").append(h("p", { class: "error" }, t("This page could not be read: reload it.")));
    }
    const open_hash = () => {
        const el = document.getElementById(decodeURIComponent(location.hash.slice(1)));
        if (el?.tagName === "DETAILS") el.open = true;
        el?.scrollIntoView({ block: "start" });
    };
    addEventListener("hashchange", open_hash);
    if (location.hash) open_hash();
}

// ---------------------------------------------------------------- the encyclopedia

async function encyclopedia_page() {
    let data;
    try {
        data = await json("data/guides/encyclopedia.json");
    } catch (e) {
        $("enc").append(h("p", { class: "error" }, t("This page could not be read: reload it.")));
        return;
    }
    const items = [];   // { el, text }
    for (const part of data.parts) {
        const box = h("section", { class: "enc-part", id: part.id }, h("h3", {}, loc(part, "title")));
        for (const s of part.sections) {
            const sec = h("div", { class: "enc-sec" }, h("h4", {}, loc(s, "title")), loc(s, "about") ? h("p", {}, loc(s, "about")) : null);
            for (const it of s.items) {
                const note = loc(it, "note");
                const el = h("details", { class: "enc-item" },
                    h("summary", {}, loc(it, "q")),
                    h("div", { class: "a" }, note ? h("div", { class: "coming" }, note) : null, h("div", { html: loc(it, "a") })));
                sec.append(el);
                items.push({ el, sec, part: box, text: fold(`${loc(it, "q")} ${el.textContent} ${loc(s, "title")}`) });
            }
            box.append(sec);
        }
        $("enc").append(box);
    }
    const count = $("enc-count");
    const total = items.length;
    count.textContent = t("{n} entries", { n: total });
    $("enc-q").addEventListener("input", (e) => {
        const words = fold(e.target.value).split(/\s+/).filter(Boolean);
        let shown = 0;
        for (const it of items) {
            const ok = words.every((w) => it.text.includes(w));
            it.el.hidden = !ok;
            it.el.open = ok && words.length > 0 && words.join("").length > 2;
            if (ok) shown++;
        }
        for (const sec of document.querySelectorAll(".enc-sec")) sec.hidden = ![...sec.querySelectorAll(".enc-item")].some((x) => !x.hidden);
        for (const part of document.querySelectorAll(".enc-part")) part.hidden = ![...part.querySelectorAll(".enc-item")].some((x) => !x.hidden);
        count.textContent = words.length ? t("{a} of {b} entries", { a: shown, b: total }) : t("{n} entries", { n: total });
        $("enc-empty").hidden = shown > 0;
    });
}

if (document.body.dataset.sub === "encyclopedia") encyclopedia_page();
else guides_page();
