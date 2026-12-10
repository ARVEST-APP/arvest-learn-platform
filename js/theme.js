// Light or dark: the system's, until the visitor chooses with the top bar's button; the choice is
// kept in this browser ("arvest-learn-theme") and applied by a line in each page's <head> before
// the page draws, so it never flashes.
const KEY = "arvest-learn-theme";
const dark_system = matchMedia("(prefers-color-scheme: dark)");
const SUN = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" aria-hidden="true"><circle cx="8" cy="8" r="3"/><path d="M8 1v1.6M8 13.4V15M1 8h1.6M13.4 8H15M3.05 3.05l1.13 1.13M11.82 11.82l1.13 1.13M3.05 12.95l1.13-1.13M11.82 4.18l1.13-1.13"/></svg>';
const MOON = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" aria-hidden="true"><path d="M13.5 9.6A5.6 5.6 0 0 1 6.4 2.5a5.6 5.6 0 1 0 7.1 7.1z"/></svg>';

export const is_dark = () => (document.documentElement.dataset.theme ?? (dark_system.matches ? "dark" : "light")) === "dark";

/** The button, labelled with what a click does (in the page's language, from `t`). */
export function theme_button(t) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "theme-btn";
    const show = () => {
        const label = is_dark() ? t("Light mode") : t("Dark mode");
        b.innerHTML = is_dark() ? SUN : MOON;
        b.title = label;
        b.setAttribute("aria-label", label);
    };
    b.addEventListener("click", () => {
        const to = is_dark() ? "light" : "dark";
        document.documentElement.dataset.theme = to;
        try { localStorage.setItem(KEY, to); } catch (e) {}
        show();
    });
    dark_system.addEventListener("change", show);
    show();
    return b;
}
