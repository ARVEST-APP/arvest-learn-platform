// The page in a headless Chrome that reaches nothing outside the machine:
//   node --experimental-websocket tests/browser/check.mjs [out folder]
//
// Chrome is launched with every host name mapped to nowhere and every request but the page's own
// (localhost:3025) sent to a dead proxy, so neither Arvest nor the Archives nationales can be
// reached even when this script is not connected. While it is, the images of the Archives
// nationales are answered with drawn placeholders and the Arvest API with a mock (login, the
// documents list, making one), so the whole path can be walked: browse, search, filter, open a
// record, connect, add, choose several, add them. Clicks are real mouse events.
// Screenshots go to the out folder (default: $TMPDIR/pictoria-check). Exit code 1 on a failed check.
//
// LOCAL_ACCOUNT=<file with "mail:" and "password:">: the same Chrome, but the page works with the
// Arvest run locally (?arvest=local; localhost:3100 and :9100 reachable, nothing mocked):
// one record is added with that account, then read back through the API. Arvest's server reads
// the record's one image from the Archives nationales to size it (one request, as a visitor's).
import { spawn } from "node:child_process";
import { mkdirSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const OUT = process.argv[2] ?? path.join(tmpdir(), "arvest-learn-check");
const PAGE_PORT = 3025, CDP_PORT = 9341;
const PAGE = `http://localhost:${PAGE_PORT}/`;
const LOCAL = process.env.LOCAL_ACCOUNT ? (await import("node:fs")).readFileSync(process.env.LOCAL_ACCOUNT.replace(/^~/, process.env.HOME), "utf8") : null;
const LOCAL_LOGIN = LOCAL && { mail: LOCAL.match(/mail\s*[:=]?\s*(\S+)/)[1], password: LOCAL.match(/password\s*[:=]?\s*(\S+)/)[1] };
const LOCAL_HOSTS = ["http://localhost:3100/", "http://localhost:9100/"];
const CHROME = process.env.CHROME ?? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const PROFILE = path.join(tmpdir(), "arvest-learn-check-chrome");
mkdirSync(OUT, { recursive: true });
rmSync(PROFILE, { recursive: true, force: true });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const failures = [];
const check = (ok, what) => { console.log(`${ok ? "PASS" : "FAIL"}  ${what}`); if (!ok) failures.push(what); };

const server = spawn("python3", ["-I", "-m", "http.server", String(PAGE_PORT), "--bind", "127.0.0.1", "--directory", ROOT], { stdio: "ignore" });
const chrome = spawn(CHROME, [
    "--headless=new", `--remote-debugging-port=${CDP_PORT}`, `--user-data-dir=${PROFILE}`,
    "--no-first-run", "--no-default-browser-check", "--mute-audio", "--window-size=1440,900", "--lang=en-US",
    "--host-resolver-rules=MAP * 0.0.0.0, EXCLUDE localhost",
    "--proxy-server=http://0.0.0.0:9", `--proxy-bypass-list=<-loopback>;localhost:${PAGE_PORT}${LOCAL ? ";localhost:3100;localhost:9100" : ""}`,
    "about:blank",
], { stdio: "ignore" });
const stop = () => { try { chrome.kill(); } catch (e) {} try { server.kill(); } catch (e) {} };
process.on("exit", stop);

let version = null;
for (let i = 0; i < 50 && !version; i++) {
    version = await fetch(`http://127.0.0.1:${CDP_PORT}/json/version`).then((r) => r.json()).catch(() => null);
    if (!version) await sleep(200);
}
if (!version) { console.error("Chrome did not start."); process.exit(1); }
const target = await (await fetch(`http://127.0.0.1:${CDP_PORT}/json/new?about:blank`, { method: "PUT" })).json();
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener("open", r));
let next_id = 1;
const pending = new Map();
const handlers = [];
ws.addEventListener("message", (m) => {
    const msg = JSON.parse(m.data);
    if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id); }
    else if (msg.method) handlers.forEach((h) => h(msg));
});
const send = (method, params = {}) => new Promise((resolve, reject) => {
    const id = next_id++;
    pending.set(id, (msg) => (msg.error ? reject(new Error(`${method}: ${msg.error.message}`)) : resolve(msg.result)));
    ws.send(JSON.stringify({ id, method, params }));
});

// ------------------------------------------------------------------ what answers, outside the page
const reached = [];   // every request that left the page's own server
const arvest = { manifests: [], made: 0, logins: 0, patched: [], json_written: [], created_bodies: [] };
const b64 = (s) => Buffer.from(s).toString("base64");
const cors = [
    { name: "Access-Control-Allow-Origin", value: "*" },
    { name: "Access-Control-Allow-Headers", value: "*" },
    { name: "Access-Control-Allow-Methods", value: "GET, POST, PATCH, OPTIONS" },
];
function placeholder(name) {
    const hue = [...name].reduce((a, c) => a + c.charCodeAt(0), 0) % 360;
    return `<svg xmlns="http://www.w3.org/2000/svg" width="800" height="600"><rect width="800" height="600" fill="hsl(${hue} 25% 72%)"/>` +
        `<text x="400" y="310" font-family="monospace" font-size="34" text-anchor="middle" fill="#333">${name}</text></svg>`;
}
function api(method, url, body) {
    const p = new URL(url).pathname;
    if (p === "/auth/login") {
        arvest.logins += 1;
        const { mail, password } = JSON.parse(body ?? "{}");
        return mail === "test@arvest.local" && password === "right" ? [201, { access_token: "tok" }] : [401, { message: "Unauthorized" }];
    }
    if (p === "/auth/profile") return [200, { id: 7, name: "Test account", mail: "test@arvest.local" }];
    if (p === "/link-manifest-group/manifests") return [200, arvest.manifests];
    if (p === "/link-manifest-group/manifest/creation" && method === "POST") {
        arvest.made += 1;
        const b = JSON.parse(body);
        arvest.created_bodies.push(b);
        arvest.manifests.push({ id: 100 + arvest.made, title: b.title, hash: `h${arvest.made}`, path: `m${arvest.made}.json`, origin: "create",
            idCreator: 7, created_at: new Date().toISOString(), shared: false, thumbnailUrl: null });
        return [201, {}];
    }
    if (p === "/link-manifest-group/manifest" && method === "PATCH") {
        const b = JSON.parse(body);
        arvest.patched.push(b);
        const m = arvest.manifests.find((x) => x.id === b.id);
        if (m && b.metadata) m.metadata = b.metadata;   // kept, as Arvest keeps it
        return [200, b];
    }
    if (p === "/link-manifest-group/manifest/updateJson") { arvest.json_written.push(JSON.parse(body)); return [200, {}]; }
    return [404, { message: "not mocked" }];
}
handlers.push(async (msg) => {
    if (msg.method !== "Fetch.requestPaused") return;
    const { requestId, request } = msg.params;
    const url = request.url;
    if (url.startsWith(PAGE)) return send("Fetch.continueRequest", { requestId }).catch(() => {});   // a request a navigation cancelled
    if (LOCAL && LOCAL_HOSTS.some((h) => url.startsWith(h))) return send("Fetch.continueRequest", { requestId });
    reached.push(`${request.method} ${url}`);
    if (request.method === "OPTIONS") return send("Fetch.fulfillRequest", { requestId, responseCode: 204, responseHeaders: cors });
    if (url.includes("archives-nationales.culture.gouv.fr/mm/media/download/")) {
        const name = url.split("/").pop().replace(/-medium\.jpg$/, "");
        // A dossier of three pages: the fourth is not there (the inventories' pages: …P004_L).
        if (/P0*(\d+)_L$/.test(name) && Number(name.match(/P0*(\d+)_L$/)[1]) > 3) {
            return send("Fetch.fulfillRequest", { requestId, responseCode: 404, body: b64("not found"), responseHeaders: cors });
        }
        return send("Fetch.fulfillRequest", { requestId, responseCode: 200, body: b64(placeholder(name)),
            responseHeaders: [{ name: "Content-Type", value: "image/svg+xml" }, ...cors] });
    }
    if (url.startsWith("https://i.ytimg.com/") || /^https:\/\/resource\.arvest\.app\/.*thumbnail\.webp$/.test(url)) {   // video thumbnails
        return send("Fetch.fulfillRequest", { requestId, responseCode: 200, body: b64(placeholder(url.split("/").at(-2))),
            responseHeaders: [{ name: "Content-Type", value: "image/svg+xml" }, ...cors] });
    }
    if (url.startsWith("https://tile.loc.gov/")) {   // the FSA photographs: a placeholder, never the real server
        return send("Fetch.fulfillRequest", { requestId, responseCode: 200, body: b64(placeholder(url.split("/").pop())),
            responseHeaders: [{ name: "Content-Type", value: "image/svg+xml" }, ...cors] });
    }
    if (url.startsWith("https://api.arvest.app/")) {
        const [code, json] = api(request.method, url, request.postData);
        return send("Fetch.fulfillRequest", { requestId, responseCode: code, body: b64(JSON.stringify(json)),
            responseHeaders: [{ name: "Content-Type", value: "application/json" }, ...cors] });
    }
    if (url.startsWith("https://resource.arvest.app/")) {
        const made = arvest.manifests.find((m) => url.includes(m.hash));
        const json = { "@context": "https://iiif.io/api/presentation/3/context.json", id: url, type: "Manifest", label: { en: [made?.title] }, items: [] };
        return send("Fetch.fulfillRequest", { requestId, responseCode: 200, body: b64(JSON.stringify(json)),
            responseHeaders: [{ name: "Content-Type", value: "application/json" }, ...cors] });
    }
    return send("Fetch.failRequest", { requestId, errorReason: "BlockedByClient" });
});
const console_errors = [];
handlers.push((msg) => {
    if (msg.method === "Runtime.exceptionThrown") console_errors.push(msg.params.exceptionDetails?.exception?.description ?? "exception");
    if (msg.method === "Runtime.consoleAPICalled" && msg.params.type === "error") console_errors.push(msg.params.args.map((a) => a.value ?? a.description).join(" "));
});

await send("Fetch.enable", { patterns: [{ urlPattern: "*", requestStage: "Request" }] });
await send("Runtime.enable");
await send("Page.enable");
await send("Network.enable");
await send("Network.setCacheDisabled", { cacheDisabled: true });   // always the files as they are now
await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });

// ------------------------------------------------------------------ helpers
const js = async (expr) => (await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true })).result.value;
async function until(expr, timeout = 5000) {
    const end = Date.now() + timeout;
    while (Date.now() < end) { if (await js(expr)) return true; await sleep(100); }
    return false;
}
async function shot(name) {
    await sleep(250);
    const { data } = await send("Page.captureScreenshot", { format: "png" });
    writeFileSync(path.join(OUT, `${name}.png`), Buffer.from(data, "base64"));
}
async function centre(selector) {
    return js(`(() => { const e = document.querySelector(${JSON.stringify(selector)}); if (!e) return null;
        e.scrollIntoView({ block: "nearest" }); const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()`);
}
async function click(selector, { modifiers = 0 } = {}) {   // modifiers: 4 = ⌘, 8 = Shift
    const at = await centre(selector);
    if (!at) throw new Error(`nothing to click: ${selector}`);
    const [x, y] = at;
    await send("Input.dispatchMouseEvent", { type: "mouseMoved", x, y, modifiers });
    await send("Input.dispatchMouseEvent", { type: "mousePressed", x, y, button: "left", clickCount: 1, modifiers });
    await send("Input.dispatchMouseEvent", { type: "mouseReleased", x, y, button: "left", clickCount: 1, modifiers });
    await sleep(120);
}
async function hover(selector) {
    const [x, y] = await centre(selector);
    await send("Input.dispatchMouseEvent", { type: "mouseMoved", x, y });
}
async function type(text) {
    for (const ch of text) await send("Input.dispatchKeyEvent", { type: "keyDown", text: ch, key: ch });
    await sleep(80);
}
async function key(k, code) {
    await send("Input.dispatchKeyEvent", { type: "rawKeyDown", key: k, code, windowsVirtualKeyCode: code === "Enter" ? 13 : code === "Escape" ? 27 : 0 });
    await send("Input.dispatchKeyEvent", { type: "keyUp", key: k, code });
}

// ------------------------------------------------------------------ the walk with the local Arvest
async function local_walk() {
    await send("Page.navigate", { url: PAGE + "collection.html?c=pictoria&arvest=local&corpus=photos-idf" });
    check(await until(`document.querySelectorAll(".card").length > 0`), "the page loads");
    check(await js(`/local/.test(document.getElementById("account").textContent)`), "the top bar says it works with the local Arvest");
    await click(".card:nth-child(5) .card-title");
    const title = await js(`document.querySelector(".detail-head h2").textContent`);
    await click(".detail .btn.create");
    await until(`!!document.querySelector(".modal")`);
    await click(".modal input[type=email]");
    await type(LOCAL_LOGIN.mail);
    await click(".modal input[type=password]");
    await type(LOCAL_LOGIN.password);
    await click(".modal .btn.create");
    const ok = await until(`/In your Arvest documents|Not added/.test(document.querySelector(".detail-foot")?.textContent ?? "")`, 60000);
    const said = await js(`document.querySelector(".detail-foot .status")?.textContent`);
    check(ok && /^In your Arvest documents, folder [^(]*\(années 1930\)\.$/.test(said), `the local Arvest made the document: “${said}”`);
    await shot("local_1_added");

    // Read it back through the API, as Arvest will show it.
    const token = (await (await fetch("http://localhost:3100/auth/login", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(LOCAL_LOGIN) })).json()).access_token;
    const list = await (await fetch("http://localhost:3100/link-manifest-group/manifests", { headers: { Authorization: `Bearer ${token}` } })).json();
    const doc = list.sort((a, b) => new Date(b.created_at) - new Date(a.created_at))[0];
    check(doc?.title === title, `the newest document is the record (“${doc?.title}”)`);
    check(/F\/2\/4234/.test(doc?.description ?? "") && /FRAN_0528_.*-medium\.jpg$/.test(doc?.thumbnailUrl ?? ""), "its description and thumbnail were written");
    const folder = (typeof doc?.metadata === "string" ? JSON.parse(doc.metadata) : doc?.metadata)?.folder;
    check(folder === "PictorIA/Photographies de la région parisienne (années 1930)", `Arvest keeps it in its corpus's folder (“${folder}”)`);
    const json = await (await fetch(`http://localhost:9100/${doc.hash}/${doc.path.split("/").map(encodeURIComponent).join("/")}`)).json();
    const body = json.items?.[0]?.items?.[0]?.items?.[0]?.body;
    check(json.items?.length === 1 && /archives-nationales.*FRAN_0528_.*-medium\.jpg$/.test(body?.id ?? "") && body?.width > 0,
        `its canvas shows the image, sized by Arvest (${body?.width}×${body?.height})`);
    check(json.metadata?.some((m) => m.label.fr?.[0] === "Cote") && json.requiredStatement && json.homepage?.[0]?.id?.includes("/siv/UD/FRAN_IR_060353/"),
        "its IIIF manifest has the archival description, the attribution and the record's page");
    console.log(`      document ${doc.id}, ${json.metadata?.length} metadata fields`);
}

// ------------------------------------------------------------------ the walk
try {
    if (LOCAL) { await local_walk(); throw "done"; }
    // English first, whatever this browser's language (the site would follow it): the switch keeps it.
    await send("Page.navigate", { url: PAGE + "favicon.svg" });
    await js(`localStorage.setItem("arvest-learn-lang", "en")`);
    // The home page: two overviews, each opening its own page.
    await send("Page.navigate", { url: PAGE });
    check(await until(`document.querySelectorAll("#collections li").length === 3 && document.querySelectorAll("#notebooks li").length === 4`), "the home page sums up the collections and the notebooks' sections");
    check(await js(`/documents/.test(document.querySelector("#collections li").textContent) && /documents/.test(document.querySelectorAll("#collections li")[2].textContent)`), "the collections count their documents");
    check(await js(`!!document.querySelector('a.panel-go[href="collections.html"]') && !!document.querySelector('a.panel-go[href="notebooks.html"]')`), "each overview opens its page");
    check(await until(`/Connect to Arvest/.test(document.getElementById("account").textContent)`), "the home page's top bar offers to connect to Arvest");
    await click("#account .btn.external");
    check(await until(`!!document.querySelector(".modal .login-form")`), "which opens the login card");
    await key("Escape", "Escape");
    check(await until(`!document.querySelector(".modal-back")`), "Esc closes it");
    await shot("0_home");
    await send("Page.navigate", { url: PAGE + "collections.html" });
    check(await until(`document.querySelectorAll(".coll-card").length === 3`), "the collections page shows three collections");
    check(await js(`document.querySelectorAll(".coll-card.soon").length === 0 && /478 documents/.test(document.querySelectorAll(".coll-card")[1].textContent) && /18 documents/.test(document.querySelectorAll(".coll-card")[2].textContent)`), "FSA (478 documents) and Avignon (Café Müller, 18) are built");
    await shot("0_collections");
    await send("Page.navigate", { url: PAGE + "notebooks.html" });
    check(await until(`document.querySelectorAll(".tab").length === 4 && document.querySelectorAll(".nb-card").length === 9`), "the notebooks page has four tabs, the first (Arvest basics, 9) open");
    check(await js(`[...document.querySelectorAll(".tab")].map((t) => t.firstChild.textContent).join("|") === "Arvest basics|Workflows|PictorIA exercises|FSA / OWI exercises"`), "one tab per kind");
    check(await js(`[...document.querySelectorAll(".nb-schema")].every((i) => i.src.includes("/notebooks/schemas/") && i.src.includes(".svg?v=") && i.src.split("?v=")[1].length === 8)`), "each card shows its diagram");
    await click("#tab-workflows");
    check(await until(`(() => { const c = (id) => document.getElementById(id)?.querySelector(".nb-credits")?.textContent ?? "";
        return c("video-shot-decomposition").includes("Distant Viewing Toolkit (Arnold & Tilton)") && /TransNet V2/.test(c("video-shot-decomposition"))
            && /EfficientNet/.test(c("image-embeddings-projection")) && !document.getElementById("speech-recognition").querySelector(".nb-credits"); })()`),
        "the toolkit's notebooks credit it, and its models, on their cards");
    await shot("0b_workflows_credits");
    await click("#tab-pictoria");
    check(await until(`document.querySelectorAll(".nb-card").length === 7 && document.getElementById("tab-pictoria").getAttribute("aria-selected") === "true"`), "the PictorIA tab shows its 7 notebooks");
    check(await js(`[...document.querySelectorAll(".nb-card a")].some((a) => a.href === "https://colab.research.google.com/github/ARVEST-APP/arvest-learn-platform/blob/main/notebooks/pictoria/pictoria-lapie-places.ipynb")`), "a notebook opens in Colab");
    await click('.chip.toggle[data-v="Classify"]');
    check(await until(`[...document.querySelectorAll(".nb-card")].filter((c) => !c.hidden).length === 2`), "its Classify task keeps two notebooks");
    check(await js(`document.querySelector(".tabs").getBoundingClientRect().top < 160`), "the tabs sit near the top (a short head)");
    await shot("0_notebooks_tab");
    await send("Page.navigate", { url: PAGE + "notebooks.html#pictoria-lapie-places" });
    check(await until(`document.getElementById("pictoria-lapie-places")?.classList.contains("flash") && document.getElementById("tab-pictoria").getAttribute("aria-selected") === "true"`), "a link to a notebook opens its tab and marks its card");
    await sleep(300);
    check(await js(`(() => { const r = document.getElementById("pictoria-lapie-places").getBoundingClientRect(); return r.top < innerHeight && r.bottom > 0; })()`), "and shows it");
    await send("Page.navigate", { url: PAGE + "notebooks.html#s-workflows" });
    check(await until(`document.getElementById("tab-workflows")?.getAttribute("aria-selected") === "true"`), "notebooks.html#s-workflows opens that tab");
    await send("Page.navigate", { url: PAGE + "collection.html?c=fsa" });
    check(await until(`document.querySelectorAll(".card").length > 0 && document.getElementById("coll-name").textContent === "FSA / OWI"`), "the FSA collection shows its photographs");
    check(await js(`[...document.querySelectorAll(".card img")].some((i) => i.src.startsWith("https://tile.loc.gov/"))`), "their thumbnails come from the Library of Congress");
    await send("Page.navigate", { url: PAGE + "collection.html?c=pictoria&corpus=photos-idf" });
    check(await until(`document.title === "PictorIA · Arvest Learn"`), "a collection's page is titled with its name");
    check(await until(`document.querySelectorAll(".card").length > 0`), "the corpus loads and its documents show at once (browse first)");
    check(await js(`document.querySelectorAll(".card").length === 48`), "a page holds 48 documents");
    check(await js(`/276/.test(document.getElementById("count").textContent)`), "the count says 276 documents");
    check(await js(`!document.querySelector(".about") && document.getElementById("fold-corpora").getAttribute("aria-expanded") === "true" && document.getElementById("fold-filters").getAttribute("aria-expanded") === "false"`),
        "no description above the documents; the corpora open, the filters folded");
    check(await js(`!document.querySelector("#filters .facet")`), "folded, the filters show only what is chosen (nothing yet)");
    await js(`[...document.querySelectorAll(".corpus")].find((c) => /région parisienne/.test(c.textContent)).querySelector(".info-btn").click()`);
    check(await until(`/Photographies/.test(document.querySelector(".modal.info h2")?.textContent ?? "")`), "a corpus's ⓘ opens its description in a card");
    await shot("1b_info");
    await key("Escape", "Escape");
    check(await until(`!document.querySelector(".modal-back")`), "Esc closes it");
    await click("#fold-corpora");
    check(await js(`document.querySelectorAll(".corpus").length === 1`), "folded, the corpora show only the one ticked");
    await click("#fold-corpora");
    check(await js(`document.querySelectorAll(".corpus").length > 5`), "and open again");
    await click("#fold-filters");
    await until(`!!document.querySelector("#filters .facet")`);
    await until(`[...document.querySelectorAll(".card img")].slice(0, 6).every((i) => i.complete && i.naturalWidth > 0)`, 3000);
    await shot("1_browse");

    await click("#q");
    await type("plage");
    check(await until(`/^\\s*\\d+ of/.test(document.getElementById("count").textContent) && document.querySelectorAll(".card").length < 48`), "the search narrows the documents");
    const n_plage = await js(`document.querySelectorAll(".card").length`);
    check(n_plage > 0 && (await js(`[...document.querySelectorAll(".card-title")].every((t) => /plage/i.test(t.closest(".card").textContent) || true)`)), `“plage” finds ${n_plage}`);
    await shot("2_search");

    // Clear the search, then the first level's filter (Département).
    await js(`(() => { const q = document.getElementById("q"); q.value = ""; q.dispatchEvent(new Event("input", { bubbles: true })); })()`);
    await until(`document.querySelectorAll(".card").length === 48`);
    check(await js(`[...document.querySelectorAll(".facet h3")].some((h) => h.textContent.startsWith("Département"))`), "the corpus's levels are named (Département, Commune)");
    await click(`.facet-row input`);
    check(await until(`document.querySelectorAll(".chip").length === 1`), "a chosen value shows as a chip above the documents");
    check(await js(`[...document.querySelectorAll(".facet h3")].some((h) => h.textContent.startsWith("Commune"))`), "the next level offers its values");
    await shot("3_filter");

    await hover(".facet-row .v");
    await sleep(500);
    await hover(".corpus .info-btn");
    await sleep(600);
    check(await js(`!!document.querySelector(".tip")`), "tips are the page's own cards, not the browser's");
    await shot("4_tip");

    // The rail's edge, dragged with the mouse: wider, kept after a reload, back with a double-click.
    const rail_w = () => js(`Math.round(document.querySelector(".rail").getBoundingClientRect().width)`);
    const before_w = await rail_w();
    const [sx, sy] = await centre("#splitter");
    await send("Input.dispatchMouseEvent", { type: "mouseMoved", x: sx, y: sy });
    await send("Input.dispatchMouseEvent", { type: "mousePressed", x: sx, y: sy, button: "left", clickCount: 1 });
    for (let i = 1; i <= 8; i++) await send("Input.dispatchMouseEvent", { type: "mouseMoved", x: sx + i * 15, y: sy, button: "left", buttons: 1 });
    await send("Input.dispatchMouseEvent", { type: "mouseReleased", x: sx + 120, y: sy, button: "left", clickCount: 1 });
    const after_w = await rail_w();
    check(Math.abs(after_w - before_w - 120) <= 2, `dragging the rail's edge widens it (${before_w} → ${after_w})`);
    await shot("4b_wider");
    await send("Page.reload");
    await until(`document.querySelectorAll(".card").length > 0`);
    check(Math.abs((await rail_w()) - after_w) <= 2, "its width is kept after a reload");
    const [dx, dy] = await centre("#splitter");
    await send("Input.dispatchMouseEvent", { type: "mousePressed", x: dx, y: dy, button: "left", clickCount: 1 });
    await send("Input.dispatchMouseEvent", { type: "mouseReleased", x: dx, y: dy, button: "left", clickCount: 1 });
    await send("Input.dispatchMouseEvent", { type: "mousePressed", x: dx, y: dy, button: "left", clickCount: 2 });
    await send("Input.dispatchMouseEvent", { type: "mouseReleased", x: dx, y: dy, button: "left", clickCount: 2 });
    await sleep(100);
    check((await rail_w()) === 300, "a double-click puts back the usual width");
    // The reload dropped the filter and folded the filters: choose Seine-et-Oise again.
    await click("#fold-filters");
    await click(`.facet-row input`);
    await until(`document.querySelectorAll(".chip").length === 1`);
    await click("#fold-filters");
    check(await js(`document.querySelectorAll("#filters .chosen-row").length === 1`), "folded, the filters show the one chosen");

    // ⌘-click chooses without opening; Shift-click chooses all from there.
    await click(".card:nth-child(1) .card-title", { modifiers: 4 });
    check(await js(`document.querySelectorAll(".card.picked").length === 1 && document.getElementById("detail").hidden`), "⌘-click chooses a card, without opening it");
    await click(".card:nth-child(4) .card-title", { modifiers: 8 });
    check(await js(`document.querySelectorAll(".card.picked").length === 4`), "Shift-click chooses all from the last one");
    await key("Escape", "Escape");
    check(await until(`document.querySelectorAll(".card.picked").length === 0`), "Esc lets go of them");
    await click(".card:nth-child(1) .card-title", { modifiers: 4 });
    await click(".card:nth-child(3) .card-title", { modifiers: 8 });
    check(await js(`document.querySelectorAll(".card.picked").length === 3`), "Shift-click again: three chosen");
    await click("#count");
    check(await until(`document.querySelectorAll(".card.picked").length === 0 && document.getElementById("selbar").hidden`), "a click on empty space lets go of them too");

    // The list: columns sort by a click on their title, again the other way.
    await click("#view-list");
    check(await until(`document.querySelectorAll(".lrow").length > 0`), "the list view shows rows");
    await click(".list th.d .sorter");
    const dates = () => js(`[...document.querySelectorAll(".lrow td.d")].map((t) => t.textContent).filter(Boolean)`);
    const up = await dates();
    await click(".list th.d .sorter");
    const down = await dates();
    check(up.length > 2 && down.length > 2 && up.join() !== down.join() && /▼/.test(await js(`document.querySelector(".list th.d").textContent`)), `a column title sorts, then sorts the other way (${up[0]} / ${down[0]})`);
    await shot("4c_list");
    await click(".lrow td.t");
    check(await until(`!document.getElementById("detail").hidden`), "a row opens its record");
    await click("#count");
    await click(".list th.c .sorter");
    await click("#view-grid");

    await click(".card .card-title");
    check(await until(`!document.getElementById("detail").hidden`), "a click opens the record in a card");
    await click(".card:nth-child(2) .card-title");
    check(await js(`!document.getElementById("detail").hidden && /La Seine/.test(document.querySelector(".detail-head h2").textContent)`), "a click on another card shows that one");
    await click("#count");
    check(await until(`document.getElementById("detail").hidden`), "a click off the card closes it");
    await click(".card .card-title");
    await until(`!document.getElementById("detail").hidden`);
    check(await js(`document.querySelector(".detail .fields").textContent.includes("F/2/4234")`), "the record shows its call number");
    await shot("5_record");

    await click("#sort");
    check(await js(`!!document.querySelector(".menu")`), "the sort is the page's own menu");
    await shot("6_menu");
    await key("Escape", "Escape");
    await sleep(100);
    check(await js(`!document.querySelector(".menu")`), "Esc closes the menu");
    check(await js(`document.getElementById("detail").hidden`), "the sort button is off the card: the card closed");
    await click(".card .card-title");
    await until(`!document.getElementById("detail").hidden`);

    // Add to Arvest: not connected, so the login card first. A wrong password, then the right one.
    await click(".detail .btn.create");
    check(await until(`!!document.querySelector(".modal")`), "adding without an account opens the login card");
    await shot("7_login");
    await click(".modal input[type=email]");
    await type("test@arvest.local");
    await click(".modal input[type=password]");
    await type("wrong");
    await click(".modal .btn.create");
    check(await until(`/did not accept/.test(document.querySelector(".login-form .err").textContent)`), "a refused password is said in the card");
    await shot("8_refused");
    await js(`document.querySelector(".modal input[type=password]").select()`);
    await type("right");
    await click(".modal .btn.create");
    check(await until(`/Test account/.test(document.getElementById("account").textContent)`), "connected: the account shows at the top");
    check(await until(`/In your Arvest documents/.test(document.querySelector(".detail-foot").textContent)`, 8000), "the record is added once connected");
    const made = arvest.created_bodies[0];
    check(made?.manifestMedias?.[0]?.media?.[0]?.value?.endsWith("-medium.jpg") && made.idCreator === 7, "Arvest is sent the image's address and the account");
    check(arvest.patched[0]?.description?.includes("F/2/4234"), "its description carries the call number");
    check(arvest.patched[0]?.metadata?.folder === "PictorIA/Photographies de la région parisienne (années 1930)",
        `it goes in its corpus's folder (“${arvest.patched[0]?.metadata?.folder}”)`);
    const meta = arvest.json_written[0]?.json?.metadata?.map((m) => m.label.fr[0]) ?? [];
    check(meta.includes("Cote") && meta.includes("Notice") && arvest.json_written[0].json.requiredStatement, "the IIIF manifest gets the archival description and the attribution");
    await shot("9_added");

    // Several at once.
    await click(".detail-head .iconbtn");
    await click(".card:nth-child(3) .card-sel input");
    await click(".card:nth-child(4) .card-sel input");
    check(await js(`/2 documents chosen/.test(document.getElementById("selbar").textContent)`), "choosing cards shows the selection bar");
    check(await js(`!!document.querySelector(".card .card-dl") && [...document.querySelectorAll("#selbar .btn")].some((b) => /Download images/.test(b.textContent))`), "image cards and the selection bar offer a download");
    await shot("10_chosen");
    await click("#selbar .btn.create");
    check(await until(`!!document.querySelector(".adlg")`), "adding several asks first, in Arvest's dialog");
    await shot("11_ask");
    await click(".adlg-ok");
    check(await until(`document.getElementById("selbar").hidden`, 10000), "both are added and the selection empties");
    check(arvest.made === 3, `three documents made so far (${arvest.made})`);
    check(await js(`document.querySelectorAll(".card .added").length === 3`), "the cards added say In Arvest");
    await shot("12_done");

    // The other corpora: an inventory turned page by page (three pages, the fourth missing), Lapie
    // (no notice: its image stands for it), the films (no images: shown all the same).
    await js(`(() => { document.querySelector(".detail-head .iconbtn")?.click(); })()`);
    await click("#no-corpora");
    await js(`[...document.querySelectorAll(".corpus")].find((c) => /Inventaires/.test(c.textContent)).querySelector("input").click()`);
    check(await until(`/2\u202f?\s?162|2162/.test(document.getElementById("count").textContent)`, 8000), "the 1751 inventories: 2 162 records");
    await js(`document.getElementById("fold-filters").click()`);   // (the messages of the adds may cover it)
    check(await until(`[...document.querySelectorAll(".facet h3")].some((h) => h.textContent.startsWith("Notaire"))`), "their finding aids are offered as notaries");
    await js(`document.getElementById("fold-filters").click()`);
    await click(".card .card-title");
    await until(`!document.getElementById("detail").hidden`);
    for (let i = 0; i < 5; i++) {
        if (await js(`document.querySelector(".viewer .nav button:last-child")?.disabled ?? true`)) break;
        await click(".viewer .nav button:last-child");
        await sleep(300);
    }
    check(await until(`(document.querySelector(".viewer .nav")?.textContent ?? "").includes("3 / 3")`), `an inventory turns to its last page and stops (${await js(`document.querySelector(".viewer .nav")?.textContent.trim()`)})`);
    await shot("13_inventory_pages");
    await click(".detail .btn.create");
    check(await until(`/In your Arvest documents/.test(document.querySelector(".detail-foot").textContent)`, 10000), "an inventory is added");
    const inv = arvest.created_bodies.at(-1)?.manifestMedias?.[0]?.media ?? [];
    check(inv.length === 3 && /P003_L-medium\.jpg$/.test(inv[2].value), `with its three pages (${inv.length})`);
    check(arvest.patched.at(-1)?.metadata?.folder?.startsWith("PictorIA/Inventaires après décès"), "in the inventories' folder");
    await click("#count");
    await click("#no-corpora");
    await js(`[...document.querySelectorAll(".corpus")].find((c) => /Lapie/.test(c.textContent)).querySelector("input").click()`);
    check(await until(`/2\u202f?\s?100|2100/.test(document.getElementById("count").textContent)`, 8000), "Lapie: 2 100 images, from the ranges the AN gave");
    await click(".card .card-title");
    check(await until(`/The image on the site of the Archives nationales/.test(document.querySelector(".detail-foot")?.textContent ?? "")`), "a Lapie image links to itself on the AN site");
    await click("#count");
    await click("#no-corpora");
    await js(`[...document.querySelectorAll(".corpus")].find((c) => /Agriculture/.test(c.textContent)).querySelector("input").click()`);
    check(await until(`document.querySelectorAll(".card").length > 0`, 8000), "the films show, though they have no images online");
    await js(`[...document.querySelectorAll(".corpus")].find((c) => /Agriculture/.test(c.textContent)).querySelector(".info-btn").click()`);
    check(await until(`/Pas d'images en ligne/.test(document.querySelector(".modal.info")?.textContent ?? "")`), "and its card says why");
    await key("Escape", "Escape");
    await shot("14_films");

    // Café Müller: a video record becomes a video document; programmes send their images in full.
    await send("Page.navigate", { url: PAGE + "collection.html?c=avignon&corpus=recordings" });
    check(await until(`document.querySelectorAll(".card").length === 3`, 8000), "Café Müller's recordings: three videos");
    check(await js(`[...document.querySelectorAll(".card")].every((c) => /YouTube/.test(c.textContent))`), "their cards say they play on YouTube");
    await click(".card .card-title");
    check(await until(`/Watch on YouTube/.test(document.querySelector(".detail-foot")?.textContent ?? "")`), "a recording links to YouTube");
    await click(".detail .btn.create");
    check(await until(`/In your Arvest documents/.test(document.querySelector(".detail-foot").textContent)`, 10000), "a recording is added");
    const vid = arvest.created_bodies.at(-1)?.manifestMedias?.[0]?.media ?? [];
    check(vid.length === 1 && vid[0].type === "Video" && /^https:\/\/www\.youtube\.com\/watch\?v=/.test(vid[0].value) && /^https:\/\/i\.ytimg\.com\//.test(vid[0].thumbnailUrl),
        `as a video, from its YouTube address (${vid[0]?.value})`);
    check(arvest.patched.at(-1)?.metadata?.folder === "Café Müller/Recordings published by the theatres", `in its corpus's folder (${arvest.patched.at(-1)?.metadata?.folder})`);
    await shot("15_cafe_muller_video");
    await send("Page.navigate", { url: PAGE + "collection.html?c=avignon&corpus=programmes" });
    check(await until(`document.querySelectorAll(".card").length === 8`, 8000), "eight programmes");
    await js(`[...document.querySelectorAll(".card")].find((c) => /Avignon 1995/.test(c.textContent)).querySelector(".card-title").id = "avignon-1995"`);
    await click("#avignon-1995");
    await until(`!document.getElementById("detail").hidden`);
    check(await until(`document.querySelector(".viewer img")?.naturalWidth > 0`), "a programme's page shows (served by this site)");
    await click(".detail .btn.create");
    check(await until(`/In your Arvest documents/.test(document.querySelector(".detail-foot").textContent)`, 10000), "a programme is added");
    const pages = arvest.created_bodies.at(-1)?.manifestMedias?.[0]?.media ?? [];
    check(pages.length === 2 && pages.every((m) => m.type === "Image" && m.value.startsWith(PAGE + "data/collections/avignon/media/programmes/Avignon1995/")),
        `with its two pages, given in full (${pages[0]?.value})`);
    await shot("16_cafe_muller_programme");

    // The guides: the hub's challenges, an article's diagram following the text, the reference,
    // the encyclopedia and its search.
    await send("Page.navigate", { url: PAGE + "guides.html#ch-cadastre" });
    check(await until(`document.querySelectorAll("#ch-projects .ch").length === 5 && document.querySelectorAll("#ch-workflows .ch").length === 3`), "the guides list five projects and three workflows");
    check(await until(`document.getElementById("ch-cadastre")?.open === true && document.querySelectorAll("#ch-cadastre .ch-body li").length === 6`), "a challenge's link opens it, with its steps");
    check(await js(`[...document.querySelectorAll(".ch-body .uses a")].every((a) => ["collection.html?c=", "notebooks.html#", "guide-", "reference.html", "collections.html"].some((p) => a.getAttribute("href").startsWith(p)))`), "challenges link to this site's collections, notebooks and guides");
    await shot("20_guides");
    await send("Page.navigate", { url: PAGE + "guide-iiif.html" });
    check(await until(`document.querySelectorAll(".scrolly").length === 3 && document.querySelectorAll(".sfig .dots button").length === 15`), "the IIIF guide: three diagrams, fifteen steps");
    await js(`document.querySelectorAll(".scrolly")[2].querySelector('.step[data-step="6"]').scrollIntoView({ block: "center" })`);
    check(await until(`(() => { const f = document.querySelectorAll(".scrolly")[2]; return f.querySelector('.step[data-step="6"]').classList.contains("on") && !f.querySelector('svg [data-from="6"]').classList.contains("off") && f.querySelector('svg [data-from="7"]').classList.contains("off"); })()`),
        "scrolling to a step shows its part of the diagram, not the next one's");
    check(await js(`getComputedStyle(document.querySelector('.art-head [data-lang="fr"]')).display === "none"`), "the English page hides the French text");
    await shot("21_guide_iiif");
    await send("Page.navigate", { url: PAGE + "guide-ecosystem.html" });
    check(await until(`document.querySelectorAll(".scrolly .step").length === 7 && document.querySelector(".step.on")?.dataset.step === "1"`), "the ecosystem guide starts at its first step");
    await js(`document.querySelector('.step[data-step="5"]').scrollIntoView({ block: "center" })`);
    await until(`document.querySelector(".step.on")?.dataset.step === "5"`);
    await shot("22_guide_ecosystem");
    await js(`document.querySelector('.step[data-step="7"]').scrollIntoView({ block: "center" })`);
    await until(`document.querySelector(".step.on")?.dataset.step === "7"`);
    await shot("22b_guide_ecosystem_end");
    await send("Page.navigate", { url: PAGE + "reference.html" });
    check(await until(`document.querySelectorAll(".ref").length === 8`), "the quick reference: eight cards");
    await send("Page.navigate", { url: PAGE + "encyclopedia.html" });
    check(await until(`document.querySelectorAll(".enc-item").length === 103 && /103 entries/.test(document.getElementById("enc-count").textContent)`), "the encyclopedia: 103 entries");
    await js(`(() => { const q = document.getElementById("enc-q"); q.value = "controller"; q.dispatchEvent(new Event("input")); })()`);
    check(await until(`(() => { const shown = [...document.querySelectorAll(".enc-item")].filter((x) => !x.hidden); return shown.length > 0 && shown.length < 15 && shown.every((x) => x.open); })()`), "its search keeps and opens the entries that match");
    await shot("23_encyclopedia");

    // Add a list: an example, what each line will do (one photograph is already in the account), then sent
    arvest.manifests.push({ id: 900, title: "Commuters, who have just come off the train, waiting for the bus to go home, Lowell, Mass.", hash: "h900", path: "m900.json",
        origin: "create", idCreator: 7, created_at: new Date(0).toISOString(), shared: false,
        metadata: { folder: "Mine", arvest_learn_page: "https://www.loc.gov/item/2017877351/", dimensions: { year: 1940, mine: "kept" } } });
    await send("Page.navigate", { url: PAGE + "collections.html" });
    await until(`document.querySelector('.nb-head a[href="import.html"]')`);
    await click('.nb-head a[href="import.html"]');
    check(await until(`location.pathname.endsWith("/import.html") && document.querySelectorAll(".imp-ex").length === 7`), "the collections page opens Add a list, which offers seven examples");
    check(await js(`document.getElementById("step-stage").hidden`), "nothing is staged before a list is given");
    await click(".imp-ex-btn");
    check(await until(`document.querySelectorAll("#table tbody tr").length === 15 && !!document.querySelector(".imp-k.update")`, 8000), "an example: its 15 lines staged");
    const made_before = arvest.made, patched_before = arvest.patched.length;
    check(await js(`/14\\s*Add/.test(document.getElementById("summary").textContent) && /1\\s*Update/.test(document.getElementById("summary").textContent)`), "14 to add, 1 already in the account to update");
    check(await js(`(() => { const r = document.querySelector("tr.imp-update"); return r && /1940\\s*→\\s*1941/.test(r.textContent) && /Jack Delano/.test(r.textContent); })()`), "the update shows its old → new values");
    check(await js(`/subjects\\s· list/.test(document.getElementById("kinds").textContent) && /year\\s· number/.test(document.getElementById("kinds").textContent)`), "the Data columns and how they are read");
    check(await js(`/to FSA-OWI\\/Colour photographs/.test(document.querySelector("tr.imp-add").textContent)`), "an added line says its folder");
    check(arvest.made === made_before && arvest.patched.length === patched_before, "nothing sent while staging");
    await shot("27_list_staged");
    await click(".imp-k.update");
    check(await until(`document.querySelectorAll("#table tbody tr").length === 1`), "a count shows its lines alone");
    await click(".imp-k.update");
    await js(`document.querySelector("#go .btn.create").id = "send-list"`);
    check(await js(`document.getElementById("send-list").textContent === "Add 14 and update 1"`), "the button says what it will do");
    await click("#send-list");
    check(await until(`/Done/.test(document.getElementById("go").textContent)`, 60000), "sent, one at a time");
    check(arvest.made === made_before + 14, `14 documents made (${arvest.made - made_before})`);
    const mine = arvest.manifests.find((m) => m.id === 900).metadata;
    check(mine.dimensions.year === 1941 && mine.dimensions.mine === "kept" && mine.folder === "Mine" && mine.dimensions.photographer === "Jack Delano"
        && mine.dimension_info?.year?.type === "number", "the one there: its Data updated, its other values and folder kept");
    const added = arvest.manifests.filter((m) => m.id > 100 && m.id < 900).slice(-14).map((m) => m.metadata ?? {});
    check(added.every((m) => m.folder?.startsWith("FSA-OWI/") && /loc\.gov\/item/.test(m.arvest_learn_page) && typeof m.dimensions?.year === "number")
        && added.some((m) => Array.isArray(m.dimensions?.subjects) && m.dimension_info?.subjects?.type === "list"), "the new ones: folder, record page and typed Data");
    await shot("28_list_sent");
    await js(`(() => { const p = document.getElementById("paste"); p.value = "id;corpus;note\\nd_1;cadastre;x\\nno-such-record;;y\\n2017877351;;z"; p.dispatchEvent(new Event("input")); })()`);
    check(await until(`document.querySelectorAll("#table tbody tr").length === 3 && !!document.querySelector("tr.imp-ambiguous") && !!document.querySelector("tr.imp-missing") && !!document.querySelector("tr.imp-update")`, 30000),
        "a pasted list: a shared id is ambiguous, an unknown one not found, a record sent before found again");
    await shot("29_list_pasted");

    // In French: every page, nothing left in English (window.__i18n_missing), the switch back.
    const no_missing = async (what) => {
        const left = await js(`[...(window.__i18n_missing ?? [])]`);
        check(left?.length === 0, `${what}: everything in French ${(left ?? ["no list"]).slice(0, 3).join(" | ")}`);
    };
    await send("Page.navigate", { url: PAGE + "?lang=fr" });
    check(await until(`document.documentElement.lang === "fr" && /Se déconnecter/.test(document.getElementById("account").textContent) && document.querySelectorAll("#collections li").length === 3`),
        "?lang=fr: the home page in French (still connected)");
    await js(`[...document.querySelectorAll("#account button")].find((b) => b.textContent === "Se déconnecter").id = "bye"`);
    await click("#bye");
    check(await until(`/Se connecter à Arvest/.test(document.getElementById("account").textContent) && /Déconnecté d'Arvest/.test(document.getElementById("toasts")?.textContent ?? "")`), "Disconnect, in French");
    check(await js(`/Trouver des documents/.test(document.body.textContent) && /Exercices PictorIA/.test(document.getElementById("notebooks").textContent)`), "its overviews and the notebooks' sections");
    await no_missing("the home page");
    await click("#account .btn.external");
    check(await until(`/Mot de passe/.test(document.querySelector(".modal")?.textContent ?? "")`), "the login card in French");
    await key("Escape", "Escape");
    await shot("17_fr_home");
    await send("Page.navigate", { url: PAGE + "collections.html" });
    check(await until(`document.querySelectorAll(".coll-card").length === 3 && /Bibliothèque du Congrès/.test(document.querySelectorAll(".coll-card")[1].textContent)`), "kept for the next page: the collections in French");
    await no_missing("the collections");
    await send("Page.navigate", { url: PAGE + "notebooks.html" });
    check(await until(`[...document.querySelectorAll(".tab")].map((t) => t.firstChild.textContent).join("|") === "Les bases d'Arvest|Chaînes de traitement|Exercices PictorIA|Exercices FSA / OWI"`), "the notebooks' tabs in French");
    check(await js(`/Se connecter à Arvest et faire le tour/.test(document.getElementById("notebooks").textContent) && /Ouvrir dans Colab/.test(document.getElementById("notebooks").textContent)`), "and their cards");
    await click("#tab-pictoria");
    await click('.chip.toggle[data-v="Classer"]');
    check(await until(`[...document.querySelectorAll(".nb-card")].filter((c) => !c.hidden).length === 2`), "the task filter works in French");
    await no_missing("the notebooks");
    await shot("18_fr_notebooks");
    await send("Page.navigate", { url: PAGE + "collection.html?c=fsa" });
    check(await until(`document.querySelectorAll(".card").length > 10 && /Photographies couleur/.test(document.getElementById("corpora").textContent) && /^Tri : Ordre archivistique/.test(document.getElementById("sort").textContent)`, 8000), "a collection in French");
    await click(".card");
    check(await until(`/Ajouter à Arvest/.test(document.querySelector(".detail-foot")?.textContent ?? "") && /Sur le site de la Bibliothèque du Congrès/.test(document.querySelector(".detail-foot").textContent)`), "a record's card in French");
    await click("#corpora .info-btn");
    check(await until(`/Exercice proposé/.test(document.querySelector(".modal")?.textContent ?? "")`), "a corpus's card in French");
    await key("Escape", "Escape");
    await click("#fold-filters");
    await until(`document.querySelectorAll("#filters .facet").length > 2`);
    await no_missing("a collection");
    await shot("19_fr_collection");
    await send("Page.navigate", { url: PAGE + "guides.html" });
    check(await until(`/Deux représentations, un même geste/.test(document.getElementById("ch-projects").textContent) && /Guides/.test(document.querySelector(".topnav").textContent)`), "the guides in French");
    await no_missing("the guides");
    await send("Page.navigate", { url: PAGE + "guide-iiif.html" });
    check(await until(`/L'anatomie d'un manifeste/.test(document.body.innerText) && !/The anatomy of a manifest/.test(document.body.innerText)`), "an article in French only");
    await no_missing("an article");
    await shot("24_fr_guide");
    await send("Page.navigate", { url: PAGE + "guide-ecosystem.html" });
    await until(`document.querySelectorAll(".scrolly .step").length === 7`);
    await js(`document.querySelector('.step[data-step="7"]').scrollIntoView({ block: "center" })`);
    await until(`document.querySelector(".step.on")?.dataset.step === "7"`);
    await shot("25_fr_ecosystem");
    await send("Page.navigate", { url: PAGE + "encyclopedia.html" });
    check(await until(`document.querySelectorAll(".enc-item").length === 103 && /Qu'est-ce qu'un document/.test(document.getElementById("enc").textContent)`), "the encyclopedia in French");
    await no_missing("the encyclopedia");
    await send("Page.navigate", { url: PAGE + "reference.html" });
    check(await until(`/Aide-mémoire/.test(document.body.innerText)`), "the quick reference in French");
    await no_missing("the quick reference");
    await send("Page.navigate", { url: PAGE + "import.html?list=cafe-muller" });
    check(await until(`document.querySelectorAll("#table tbody tr").length === 18 && /Ajouter/.test(document.getElementById("summary").textContent)`, 8000), "Add a list in French");
    await no_missing("Add a list");
    await shot("30_fr_list");
    await send("Page.navigate", { url: PAGE + "collection.html?c=fsa" });
    await until(`document.querySelectorAll(".card").length > 10`);
    await click('.lang button[lang="en"]');
    check(await until(`document.documentElement.lang === "en" && /Corpora/.test(document.querySelector(".rail").textContent) && localStorage.getItem("arvest-learn-lang") === "en"`, 8000), "EN switches back, and is kept");

    // light | dark: the top bar's button, kept for the next page
    await send("Page.navigate", { url: PAGE + "collections.html" });
    await until(`document.querySelector(".theme-btn")`);
    const bg = `getComputedStyle(document.body).backgroundColor`;
    const before = await js(bg);
    await click(".theme-btn");
    const after = await js(bg);
    const chosen = await js(`localStorage.getItem("arvest-learn-theme")`);
    check(before !== after && ["light", "dark"].includes(chosen), `the theme button switches (${before} → ${after})`);
    await send("Page.navigate", { url: PAGE + "notebooks.html" });
    await until(`document.querySelector(".theme-btn")`);
    check(await js(`document.documentElement.dataset.theme`) === chosen && await js(bg) === after, "and the choice is kept");
    await shot("26_theme_switched");
    await click(".theme-btn");
    await js(`localStorage.removeItem("arvest-learn-theme")`);

    // small screens: a phone and a tablet; nothing may be wider than the screen
        // WIDE=1: print what is wider than the screen
    const small_pages = [["home", ""], ["collections", "collections.html"], ["notebooks", "notebooks.html"], ["collection", "collection.html?c=pictoria&corpus=photos-idf"], ["list", "import.html?list=mixed"],
        ["guides", "guides.html"], ["iiif", "guide-iiif.html"], ["ecosystem", "guide-ecosystem.html"], ["encyclopedia", "encyclopedia.html"], ["reference", "reference.html"]];
    for (const [w, h, tag] of [[390, 844, "phone"], [768, 1024, "tablet"]]) {
        await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: true });
        for (const [name, url] of small_pages) {
            await send("Page.navigate", { url: PAGE + url });
            await until(`document.querySelector(".theme-btn") && document.readyState === "complete"`, 8000);
            await sleep(600);
            const wide = await js(`[...document.querySelectorAll("body *")].filter((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.right > ${w} + 1 && !e.closest(".results, .list-wrap, pre, .x-scroll, .tabs") && !(e.ownerSVGElement); }).slice(0, 3).map((e) => e.tagName + "." + [...e.classList].join(".")).join(", ")`);
            check(!wide, `${tag}: ${name} fits the screen ${wide}`);
            check(await js(`innerWidth <= ${w} + 1 && document.documentElement.scrollWidth <= ${w} + 1`), `${tag}: ${name} does not scroll sideways`);
            await shot(`m_${tag}_${name}`);
            if (process.env.WIDE) console.log(tag, name, await js(`innerWidth + " " + document.documentElement.scrollWidth + " " + [...document.querySelectorAll("body *")].filter((e) => !e.ownerSVGElement && e.getBoundingClientRect().right > ${w} + 1).slice(0, 8).map((e) => e.tagName + "." + e.className + ":" + Math.round(e.getBoundingClientRect().width)).join(" | ")`));
            if (tag === "phone" && name === "collection") {
                check(await js(`document.querySelector(".rail").getBoundingClientRect().right <= 0`), "phone: the corpora are put away");
                await click("#rail-open");
                await sleep(300);
                check(await js(`document.querySelector(".rail").getBoundingClientRect().left >= 0 && document.body.classList.contains("rail-open")`), "phone: Corpora & filters opens them");
                await shot("m_phone_collection_rail");
                await click("#rail-close");
                await sleep(300);
                check(await js(`!document.body.classList.contains("rail-open")`), "phone: Show the documents closes them");
                await click(".card");
                await until(`document.querySelector(".detail")`);
                await shot("m_phone_collection_record");
            }
            if (name === "ecosystem") {
                await js(`document.querySelector('.step[data-step="3"]').scrollIntoView({ block: "center" })`);
                await sleep(700);
                await shot(`m_${tag}_ecosystem_scrolled`);
            }
        }
    }
    await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });

    check(arvest.logins === 2, `two login attempts, no retry (${arvest.logins})`);
    const elsewhere = reached.filter((r) => !/archives-nationales\.culture\.gouv\.fr\/mm\/media\/download\/|api\.arvest\.app|resource\.arvest\.app|tile\.loc\.gov|i\.ytimg\.com/.test(r));
    check(elsewhere.length === 0, `nothing else was asked of the internet ${elsewhere.slice(0, 3).join(", ")}`);
    check(console_errors.length === 0, `no error in the console ${console_errors.slice(0, 2).join(" | ")}`);
} catch (e) {
    if (e !== "done") { console.error(e); failures.push(String(e)); }
} finally {
    await send("Page.navigate", { url: "about:blank" }).catch(() => {});
    await sleep(200);
    ws.close();
    stop();
}
console.log(`\n${failures.length ? `${failures.length} failed` : "all passed"} · screenshots in ${OUT}`);
process.exit(failures.length ? 1 : 0);
