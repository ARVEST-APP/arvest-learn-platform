// An article of the guides: each <section class="scrolly"> has a diagram (figure.sfig, an inline
// SVG) and text steps (.step[data-step]). The step read in the middle of the window is the
// current one, and the diagram shows it:
//   data-from="3"      shown from step 3 on        data-to="4"   shown up to step 4
//   data-hl="2 5"      highlighted at steps 2 and 5 (an accent outline)
// The dots under the diagram go to a step. Nothing moves for visitors who ask for less motion
// (the CSS); the diagrams work without this script too, showing every part.
import { account } from "./account.js";
import "./i18n.js";

account(document.getElementById("account"));

function setup(section) {
    const fig = section.querySelector(".sfig");
    const svg = fig.querySelector("svg");
    const steps = [...section.querySelectorAll(".step")];
    const parts = [...svg.querySelectorAll("[data-from], [data-to], [data-hl]")];
    const dots = document.createElement("span");
    dots.className = "dots";
    const count = document.createElement("span");
    const cap = document.createElement("figcaption");
    cap.append(count, dots);
    fig.append(cap);
    steps.forEach((step, i) => {
        const b = document.createElement("button");
        b.type = "button";
        b.setAttribute("aria-label", `${i + 1}`);
        b.addEventListener("click", () => step.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "center" }));
        dots.append(b);
    });

    let current = 0;
    function show(n) {
        if (n === current) return;
        current = n;
        for (const el of parts) {
            const from = Number(el.dataset.from ?? 1), to = Number(el.dataset.to ?? 99);
            el.classList.toggle("off", n < from || n > to);
            el.classList.toggle("hl", (el.dataset.hl ?? "").split(/\s+/).includes(String(n)));
        }
        steps.forEach((s, i) => s.classList.toggle("on", i + 1 === n));
        [...dots.children].forEach((d, i) => (i + 1 === n ? d.setAttribute("aria-current", "step") : d.removeAttribute("aria-current")));
        count.textContent = `${n} / ${steps.length}`;
    }
    // The step whose middle is nearest the window's middle.
    function pick() {
        const mid = innerHeight / 2;
        let best = 1, gap = Infinity;
        steps.forEach((s, i) => {
            const r = s.getBoundingClientRect();
            const d = Math.abs((r.top + r.bottom) / 2 - mid);
            if (d < gap) { gap = d; best = i + 1; }
        });
        show(best);
    }
    let queued = false;
    const later = () => { if (!queued) { queued = true; requestAnimationFrame(() => { queued = false; pick(); }); } };
    addEventListener("scroll", later, { passive: true });
    addEventListener("resize", later);
    pick();
}

document.querySelectorAll(".scrolly").forEach(setup);
