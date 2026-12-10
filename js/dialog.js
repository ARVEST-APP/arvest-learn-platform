/* Arvest's own dialogs, instead of the browser's confirm(), alert() and prompt(): the card the
   Arvest playground shows (src/lib/stores/dialog.js, DialogHost.svelte), in plain JavaScript.
   The same file in mmm's studio, lapa-editor, process-history and arvest-local-connector: change
   it in one, copy it to the others. Each returns a promise:

     if (!(await ask("Delete “Lab”?", { confirm: "Delete", danger: true }))) return;
     await tell("A document keeps at least one page.");
     const name = await askText("Title of the new format", { value: "mmm answers" });   // null: cancelled

   Enter confirms, Esc or a click outside cancels; several asked at once wait their turn; the
   focus goes back where it was. A first line ending the message with a blank line after it,
   "Delete “Lab”?\n\nThis cannot be undone.", shows as a title and its text. Colours from the
   page's variables (either naming: --panel/--ink/--muted/--red or --bg2/--fg/--fg2/--danger),
   so dark mode follows. */
(function () {
  const STYLE = `
.adlg-back { position: fixed; inset: 0; z-index: 10000; display: flex; align-items: center; justify-content: center;
  padding: 16px; background: rgba(20, 10, 30, .35); animation: adlg-fade .12s ease-out; }
.adlg { width: min(30em, 100%); max-height: 85vh; overflow: auto; display: flex; flex-direction: column; gap: .9em;
  padding: 1.4em 1.5em 1.2em; box-sizing: border-box; font-family: var(--text, var(--mono, "Input Mono Narrow", ui-monospace, monospace));
  font-size: 14px; color: var(--ink, var(--fg, #000)); background: var(--panel, var(--bg2, #fff));
  border: 2px solid var(--ink, var(--fg, #000)); border-radius: 8px; box-shadow: var(--card-shadow, 5px 5px 0 rgba(0, 0, 0, .15));
  animation: adlg-rise .14s ease-out; text-align: left; }
.adlg.danger { border-top: 6px solid var(--red, var(--danger, #b3261e)); }
.adlg h2 { margin: 0; padding: 0; font-family: var(--title, "Steinbeck", serif); font-size: 1.3em; font-weight: normal; line-height: 1.25; }
.adlg p { margin: 0; line-height: 1.5; white-space: pre-line; overflow-wrap: anywhere; }
.adlg input { width: 100%; box-sizing: border-box; padding: .45em .6em; font: inherit; color: inherit;
  background: var(--panel, var(--bg2, #fff)); border: 1px solid var(--line2, var(--line, #c4c4c4)); border-radius: 5px; }
.adlg input:focus { outline: 2px solid var(--accent, #800080); outline-offset: 0; }
.adlg-buttons { display: flex; justify-content: flex-end; gap: .5em; margin-top: .2em; }
.adlg-buttons button { padding: .35em 1.2em; border-radius: 999px; font: inherit; cursor: pointer; margin: 0; }
.adlg-cancel { border: 1px solid var(--line2, var(--line, #c4c4c4)); background: var(--panel, var(--bg2, #fff)); color: inherit; }
.adlg-cancel:hover { background: var(--hover, var(--bg3, #f2f4f5)); }
.adlg-ok { border: 1px solid var(--accent, #800080); background: var(--accent, #800080); color: var(--on-accent, #fff); }
.adlg-ok.danger { border-color: var(--red, var(--danger, #b3261e)); background: var(--red, var(--danger, #b3261e)); color: #fff; }
.adlg-ok:disabled { opacity: .5; cursor: default; }
.adlg button:focus-visible { outline: 3px solid var(--sel-strong, #add8e6); outline-offset: 2px; }
@keyframes adlg-fade { from { opacity: 0; } }
@keyframes adlg-rise { from { transform: translateY(8px); opacity: 0; } }
@media (prefers-reduced-motion: reduce) { .adlg-back, .adlg { animation: none; } }`;

  const queue = [];
  let backTo = null;

  function el(tag, attrs, ...kids) {
    const e = document.createElement(tag);
    Object.assign(e, attrs || {});
    for (const k of kids) if (k != null) e.append(k);
    return e;
  }

  function styled() {
    if (document.getElementById("adlg-style")) return;
    document.head.append(el("style", { id: "adlg-style", textContent: STYLE }));
  }

  function open(spec) {
    return new Promise((resolve) => {
      queue.push({ ...spec, resolve });
      if (queue.length === 1) show();
    });
  }

  function show() {
    const d = queue[0];
    if (!d) {
      backTo?.focus?.();
      backTo = null;
      return;
    }
    styled();
    if (!backTo) backTo = document.activeElement;
    // "Title?\n\nMore." : the first paragraph as the title, when no title is given and there is more.
    let { title, message } = d;
    if (!title && message.includes("\n\n")) {
      const i = message.indexOf("\n\n");
      title = message.slice(0, i);
      message = message.slice(i + 2);
    }
    const field = d.kind === "text" ? el("input", { type: "text", value: d.value || "", placeholder: d.placeholder || "" }) : null;
    if (field) field.setAttribute("aria-label", title || message);
    const ok = el("button", { type: "button", className: "adlg-ok" + (d.danger ? " danger" : ""), textContent: d.confirm });
    const cancel = d.kind === "tell" ? null : el("button", { type: "button", className: "adlg-cancel", textContent: d.cancel });
    const card = el("div", { className: "adlg" + (d.danger ? " danger" : "") },
      title ? el("h2", { id: "adlg-title", textContent: title }) : null,
      message ? el("p", { id: "adlg-message", textContent: message }) : null,
      field,
      el("div", { className: "adlg-buttons" }, cancel, ok));
    card.setAttribute("role", d.kind === "tell" ? "alertdialog" : "dialog");
    card.setAttribute("aria-modal", "true");
    if (title) card.setAttribute("aria-labelledby", "adlg-title");
    if (message) card.setAttribute("aria-describedby", "adlg-message");
    const back = el("div", { className: "adlg-back" }, card);

    const done = (value) => {
      document.removeEventListener("keydown", keys, true);
      back.remove();
      queue.shift();
      d.resolve(value);
      show();
    };
    const confirm = () => {
      if (d.kind === "text") {
        if (!field.value.trim()) return;
        done(field.value.trim());
      } else done(d.kind === "tell" ? undefined : true);
    };
    const dismiss = () => done(d.kind === "text" ? null : d.kind === "tell" ? undefined : false);
    function keys(e) {
      if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); dismiss(); }
      else if (e.key === "Enter" && !e.isComposing && (e.target === field || !e.target.closest?.(".adlg-cancel"))) {
        e.preventDefault(); e.stopPropagation(); confirm();
      } else if (e.key === "Tab") {
        // the focus stays in the card
        const f = [field, cancel, ok].filter(Boolean);
        const i = f.indexOf(document.activeElement);
        e.preventDefault();
        f[(i + (e.shiftKey ? f.length - 1 : 1)) % f.length].focus();
      } else if (!card.contains(e.target)) e.stopPropagation();   // no page shortcut behind it
    }
    ok.onclick = confirm;
    if (cancel) cancel.onclick = dismiss;
    back.onclick = (e) => { if (e.target === back) dismiss(); };
    if (field) {
      const sync = () => (ok.disabled = !field.value.trim());
      field.oninput = sync;
      sync();
    }
    document.addEventListener("keydown", keys, true);
    document.body.append(back);
    if (field) { field.focus(); field.select(); } else ok.focus();
  }

  /** A question: true when confirmed. `danger`: the confirm button is red (deleting, losing work). */
  // The page's language (<html lang>, set by i18n.js) gives the buttons' words.
  const CANCEL = () => (document.documentElement.lang === "fr" ? "Annuler" : "Cancel");
  window.ask = (message, { title = "", confirm = "OK", cancel = CANCEL(), danger = false } = {}) =>
    open({ kind: "ask", title, message: String(message), confirm, cancel, danger });
  /** Something to know: resolves when closed. */
  window.tell = (message, { title = "", confirm = "OK" } = {}) =>
    open({ kind: "tell", title, message: String(message), confirm });
  /** A line to type: the text (trimmed), or null when cancelled. */
  window.askText = (message, { title = "", value = "", placeholder = "", confirm = "OK", cancel = CANCEL() } = {}) =>
    open({ kind: "text", title, message: String(message), value, placeholder, confirm, cancel });
})();
