// The visitor's Arvest account in the top bar of every page: Connect (the login card),
// who is connected, Open Arvest, Disconnect. The session is kept in this tab (arvest.js), so it
// follows the visitor from page to page. Never the browser's own dialogs.
import { Arvest, arvest_target } from "./arvest.js";
import { t } from "./i18n.js";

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

/** A short message at the bottom of the page (a #toasts box, made if the page has none). */
export function toast(message, { error = false, link = null } = {}) {
    let box = document.getElementById("toasts");
    if (!box) document.body.append(box = h("div", { class: "toasts", id: "toasts", "aria-live": "polite" }));
    const t = h("div", { class: "toast" + (error ? " err" : ""), role: error ? "alert" : "status" }, message);
    if (link) t.append(" ", h("a", { href: link.href, target: "_blank", rel: "noopener" }, link.label));
    box.append(t);
    setTimeout(() => t.remove(), error ? 9000 : 5000);
}

export const arvest = new Arvest(arvest_target());

/** Draws the account in `box` (and again whenever it changes); `busy()` true blocks Disconnect;
 *  `restore`: pick up this tab's session now (the collection page does it once its corpora load). */
export function account(box, { busy = () => false, on_change = () => {}, restore = true } = {}) {
    function draw() {
        box.replaceChildren();
        const local = arvest.target.id === "local" ? h("span", { class: "target", "data-tip": t("This page works with an Arvest run on your computer (?arvest=local).") }, t("local")) : null;
        if (arvest.connected) {
            box.append(local ?? "",
                h("span", { class: "who", "data-tip": t("Documents you add go to this Arvest account ({label}).", { label: arvest.target.label }) },
                    h("span", { class: "dot" }), "Arvest:", h("b", {}, arvest.name)),
                h("a", { class: "btn ghost small", href: arvest.target.app + "/documents", target: "_blank", rel: "noopener" }, t("Open Arvest ↗")),
                h("button", { type: "button", class: "btn ghost small", onclick: disconnect }, t("Disconnect")));
        } else {
            box.append(local ?? "",
                h("a", { class: "btn ghost small", href: arvest.target.app + "/documents", target: "_blank", rel: "noopener" }, t("Open Arvest ↗")),
                h("button", { type: "button", class: "btn external", onclick: () => login(), "data-tip": t("Connect your Arvest account to add documents to it.") }, t("Connect to Arvest")));
        }
    }
    arvest.on_change = () => { draw(); on_change(); };

    let refused = [];   // times of refused logins: a few in a row wait, so Arvest never bans the address

    /** The login card. Resolves true once connected, false when closed. */
    function login() {
        return new Promise((resolve) => {
            const email = h("input", { type: "email", autocomplete: "username", spellcheck: "false", placeholder: t("you@example.org") });
            const password = h("input", { type: "password", autocomplete: "current-password" });
            const error = h("div", { class: "err", role: "alert" });
            const cancel = h("button", { type: "button", class: "btn" }, t("Cancel"));
            const ok = h("button", { type: "submit", class: "btn create" }, t("Connect"));
            const form = h("form", { class: "login-form", novalidate: true },
                h("label", {}, t("Email"), email),
                h("label", {}, t("Password"), password),
                error,
                h("p", { class: "note" },
                    t("Your email and password go only to Arvest ({label}). This page keeps the session in this tab until you close it or disconnect.", { label: arvest.target.label })),
                h("div", { class: "modal-buttons" }, cancel, ok));
            const card = h("div", { class: "modal", role: "dialog", "aria-modal": "true", "aria-labelledby": "login-title" },
                h("h2", { id: "login-title" }, t("Connect to Arvest")), form);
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
                    error.textContent = t("Three refusals in a row: wait two minutes before trying again (Arvest blocks addresses that insist).");
                    return;
                }
                if (!email.value.trim() || !password.value) {
                    error.textContent = t("Give your Arvest email and password.");
                    (email.value.trim() ? password : email).focus();
                    return;
                }
                ok.disabled = cancel.disabled = email.disabled = password.disabled = true;
                ok.textContent = t("Connecting…");
                try {
                    await arvest.login(email.value.trim(), password.value);
                    refused = [];
                    done(true);
                    toast(t("Connected to Arvest as {name}.", { name: arvest.name }));
                } catch (err) {
                    if (err.kind === "refused") refused.push(Date.now());
                    error.textContent = err.message;
                    ok.disabled = cancel.disabled = email.disabled = password.disabled = false;
                    ok.textContent = t("Connect");
                    password.select();
                }
            });
            document.addEventListener("keydown", keys, true);
            document.body.append(back);
            email.focus();
        });
    }

    async function disconnect() {
        if (busy()) {
            await window.tell(t("Documents are being added to Arvest. Disconnect once they are done."));
            return;
        }
        arvest.logout();
        toast(t("Disconnected from Arvest."));
    }

    draw();
    if (restore) arvest.restore();
    return { draw, login };
}
