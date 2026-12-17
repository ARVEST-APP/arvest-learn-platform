// The site's two languages, English and French.
//
// - The language: ?lang=fr|en in the address (then kept), else the one chosen last (the EN | FR switch in
//   the top bar), else the browser's. Switching reloads the page in the other language.
// - t("English text", { n: 3 }) gives the text in the page's language: FR below is keyed by the
//   English, and {name}s are filled in. The HTML pages' own text and attributes (placeholder,
//   aria-label, data-tip, title, alt, the meta description) are translated the same way when the
//   page loads; an element with data-i18n-html is translated whole, its links included. Long
//   texts (the guides) are written in both languages, data-lang="en" and "fr" (the CSS shows
//   one); data-i18n-skip marks text that is the same in both (names, code).
// - loc(obj, "field") reads a data file's field: obj.fr.field in French when there is one.
//   Collections, corpora and the notebook catalogue carry their French in a `fr` block.
// - Anything with no French stays English and is listed in window.__i18n_missing (the browser
//   check fails on it).

import { theme_button } from "./theme.js";
const KEY = "arvest-learn-lang";
const LANGS = ["en", "fr"];

function choose() {
    if (typeof location === "undefined") return "en";
    const asked = new URLSearchParams(location.search).get("lang");
    if (LANGS.includes(asked)) {   // a link in one language: the visitor stays in it
        try { localStorage.setItem(KEY, asked); } catch (e) { /* private mode */ }
        return asked;
    }
    try {
        const kept = localStorage.getItem(KEY);
        if (LANGS.includes(kept)) return kept;
    } catch (e) { /* private mode */ }
    return (navigator.languages ?? [navigator.language ?? "en"]).some((l) => /^fr\b/i.test(l)) ? "fr" : "en";
}

export const lang = choose();
const missing = new Set();
if (typeof window !== "undefined") window.__i18n_missing = missing;

const norm = (s) => String(s).replace(/\s+/g, " ").trim();

/** The text in the page's language, its {name}s filled in from `vars`. */
export function t(en, vars = {}) {
    let text = en;
    if (lang === "fr") {
        if (FR[en] != null) text = FR[en];
        else missing.add(en);
    }
    return text.replace(/\{(\w+)\}/g, (all, k) => (k in vars ? String(vars[k]) : all));
}

/** A data file's field in the page's language: `obj.fr[field]` in French when it has one. */
export function loc(obj, field) {
    if (obj == null) return undefined;
    if (lang !== "en" && obj[lang]?.[field] != null) return obj[lang][field];
    return obj[field];
}

/** Chooses a language for this browser and shows the page in it. */
export function set_lang(to) {
    try { localStorage.setItem(KEY, to); } catch (e) { /* private mode */ }
    const url = new URL(location.href);
    if (url.searchParams.has("lang")) url.searchParams.set("lang", to);
    location.replace(url.href);
}

// ------------------------------------------------------------------ the HTML's own text

const ATTRS = ["placeholder", "aria-label", "data-tip", "title", "alt"];

function translate_page() {
    document.documentElement.lang = lang;
    if (lang === "en") return;
    const word = (s) => /[A-Za-z]{2}/.test(s);
    const one = (s) => {
        const k = norm(s);
        if (FR[k] != null) return FR[k];
        if (k !== "Arvest Learn") missing.add(k);
        return null;
    };
    document.title = one(document.title) ?? document.title;
    const meta = document.querySelector('meta[name="description"]');
    if (meta) meta.content = one(meta.content) ?? meta.content;
    for (const el of document.querySelectorAll("[data-i18n-html]")) {
        const fr = one(el.innerHTML);
        if (fr != null) el.innerHTML = fr;   // our own dictionary, never data
    }
    const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {
        acceptNode: (n) => (n.parentElement.closest("script, style, svg, [data-i18n-html], [data-lang], [data-i18n-skip]") || !word(n.data) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT),
    });
    const nodes = [];
    while (walk.nextNode()) nodes.push(walk.currentNode);
    for (const n of nodes) {
        const fr = one(n.data);
        if (fr != null) n.data = n.data.replace(norm(n.data), fr);
    }
    for (const el of document.querySelectorAll(ATTRS.map((a) => `[${a}]`).join(","))) {
        if (el.closest("svg, [data-lang], [data-i18n-skip]")) continue;
        for (const a of ATTRS) {
            const v = el.getAttribute(a);
            if (v && word(v)) { const fr = one(v); if (fr != null) el.setAttribute(a, fr); }
        }
    }
}

/** EN | FR in the top bar, before the account. */
function draw_switch() {
    const bar = document.querySelector(".topbar");
    if (!bar) return;
    const box = document.createElement("div");
    box.className = "lang";
    box.setAttribute("role", "group");
    box.setAttribute("aria-label", lang === "fr" ? "Langue" : "Language");
    for (const l of LANGS) {
        const b = document.createElement("button");
        b.type = "button";
        b.textContent = l.toUpperCase();
        b.lang = l;
        b.setAttribute("aria-pressed", String(l === lang));
        b.setAttribute("aria-label", l === "fr" ? "Français" : "English");
        if (l !== lang) b.addEventListener("click", () => set_lang(l));
        box.append(b);
    }
    const account = bar.querySelector(".account");
    const theme = theme_button(t);
    if (account) { bar.insertBefore(box, account); bar.insertBefore(theme, account); } else bar.append(box, theme);
}

// ------------------------------------------------------------------ French

const FR = {
    // ---- pages
    "Collections · Arvest Learn": "Collections · Arvest Learn",
    "Notebooks · Arvest Learn": "Notebooks · Arvest Learn",
    "Guides · Arvest Learn": "Guides · Arvest Learn",
    "IIIF and the manifest · Arvest Learn": "IIIF et le manifeste · Arvest Learn",
    "The Arvest ecosystem · Arvest Learn": "L'écosystème Arvest · Arvest Learn",
    "Encyclopedia · Arvest Learn": "Encyclopédie · Arvest Learn",
    "Quick reference · Arvest Learn": "Aide-mémoire · Arvest Learn",
    "Guides": "Guides",
    "Guide · 10 min": "Guide · 10 min",
    "Guide · 8 min": "Guide · 8 min",
    "10 min": "10 min",
    "8 min": "8 min",
    "/ Guides": "/ Guides",
    "What IIIF is, how its image addresses work, and what a IIIF manifest holds, step by step.": "Ce qu'est IIIF, comment fonctionnent ses adresses d'images, et ce que contient un manifeste IIIF, pas à pas.",
    "How Arvest works: the app, its API, where files live, and how Arvest Learn, notebooks and other IIIF tools connect to it.": "Comment fonctionne Arvest : l'application, son API, où vivent les fichiers, et comment Arvest Learn, les notebooks et d'autres outils IIIF s'y connectent.",
    "Articles on IIIF and Arvest, challenges to build projects and workflows, a quick reference and the encyclopedia.": "Des articles sur IIIF et Arvest, des défis pour construire des projets et des méthodes, un aide-mémoire et l'encyclopédie.",
    "Arvest's help in one searchable page: documents, the document editor, projects and workspaces.": "L'aide d'Arvest sur une page, avec recherche : documents, éditeur de documents, projets et espaces de travail.",
    "Arvest on one page: where things are, the objects of a workspace, annotating, the keys and the IIIF addresses.": "Arvest sur une page : où sont les choses, les objets d'un espace de travail, l'annotation, les raccourcis et les adresses IIIF.",
    "Search the encyclopedia: annotate, folder, controller…": "Chercher dans l'encyclopédie : annotate, folder, controller…",
    "Search the encyclopedia": "Chercher dans l'encyclopédie",
    "Nothing matches: try another word.": "Aucun résultat : essayez un autre mot.",
    "{n} entries": "{n} entrées",
    "{a} of {b} entries": "{a} entrées sur {b}",
    "about {n} min": "environ {n} min",
    "The steps ›": "Les étapes ›",
    "For": "Pour qui",
    "Steps": "Étapes",
    "What you end with": "Ce que vous obtenez",
    "Going further": "Pour aller plus loin",
    "Uses": "Avec",
    "Understand and practise": "Comprendre et s'exercer",
    "How IIIF and Arvest work, challenges to build real projects, a quick reference and the encyclopedia.": "Comment fonctionnent IIIF et Arvest, des défis pour construire de vrais projets, un aide-mémoire et l'encyclopédie.",
    "IIIF and the manifest": "IIIF et le manifeste",
    "The Arvest ecosystem": "L'écosystème Arvest",
    "Challenges": "Défis",
    "Quick reference": "Aide-mémoire",
    "Encyclopedia": "Encyclopédie",
    "See the guides →": "Voir les guides →",
    "Open corpora and notebooks for workshops with Arvest: browse a collection, add documents to your Arvest account, work on them with a notebook.":
        "Corpus ouverts et notebooks pour les ateliers avec Arvest : parcourez une collection, ajoutez des documents à votre compte Arvest, travaillez dessus avec un notebook.",
    "The open corpora of Arvest Learn.": "Les corpus ouverts d'Arvest Learn.",
    "Python notebooks to work on your Arvest documents, in Google Colab.": "Des notebooks Python pour travailler sur vos documents Arvest, dans Google Colab.",
    "Browse a collection of open corpora and add documents to your Arvest account.": "Parcourir une collection de corpus ouverts et ajouter des documents à votre compte Arvest.",
    "Collections": "Collections",
    "Notebooks": "Notebooks",
    "/ Collections": "/ Collections",
    "/ Notebooks": "/ Notebooks",
    "Find documents": "Trouver des documents",
    "Work on them": "Travailler dessus",
    "Open corpora from archives and libraries, ready for a workshop: browse them, choose documents, add them to your Arvest account.":
        "Des corpus ouverts de services d'archives et de bibliothèques, prêts pour un atelier : parcourez-les, choisissez des documents, ajoutez-les à votre compte Arvest.",
    "See the collections →": "Voir les collections →",
    "See the notebooks →": "Voir les notebooks →",
    'Made with <a href="https://arvest.app" target="_blank" rel="noopener">Arvest</a>. Each collection says where its documents come from and on which terms; the notebooks are in <a href="https://github.com/ARVEST-APP/arvest-learn-platform" target="_blank" rel="noopener">the repository</a>.':
        'Fait avec <a href="https://arvest.app" target="_blank" rel="noopener">Arvest</a>. Chaque collection indique d\'où viennent ses documents et à quelles conditions ; les notebooks sont dans <a href="https://github.com/ARVEST-APP/arvest-learn-platform" target="_blank" rel="noopener">le dépôt</a>.',
    "Each collection gathers corpora for a workshop. Open one to browse its documents and add them to your Arvest account; its corpora say where they come from and on which terms you may use them.":
        "Chaque collection rassemble des corpus pour un atelier. Ouvrez-en une pour parcourir ses documents et les ajouter à votre compte Arvest ; ses corpus indiquent d'où ils viennent et à quelles conditions vous pouvez les utiliser.",
    "For Google Colab, nothing to install: run the cells in order. Each asks for your Arvest login when it runs, works on documents you choose and puts its result back in Arvest.":
        "Pour Google Colab, rien à installer : exécutez les cellules dans l'ordre. Chacun demande vos identifiants Arvest au moment voulu, travaille sur les documents que vous choisissez et renvoie son résultat dans Arvest.",
    "Kinds of notebook": "Types de notebooks",
    "No notebook matches this task.": "Aucun notebook ne correspond à cette tâche.",
    "{a} corpora · {b} documents": "{a} corpus · {b} documents",
    "{n} corpora proposed · sources being gathered": "{n} corpus proposés · sources en cours de collecte",
    "In preparation": "En préparation",
    "in preparation": "en préparation",
    "{level} · about {n} min": "{level} · environ {n} min",
    "Open in Colab ↗": "Ouvrir dans Colab ↗",
    "View": "Voir",
    "Download": "Télécharger",
    "Task": "Tâche",
    "This page could not be read: reload it.": "Cette page n'a pas pu être lue : rechargez-la.",
    "{n} notebooks": "{n} notebooks",
    "1 notebook": "1 notebook",
    "The notebooks could not be read: reload the page.": "Les notebooks n'ont pas pu être lus : rechargez la page.",

    // ---- the account
    "This page works with an Arvest run on your computer (?arvest=local).": "Cette page travaille avec un Arvest lancé sur votre ordinateur (?arvest=local).",
    "local": "local",
    "local Arvest": "Arvest local",
    "Documents you add go to this Arvest account ({label}).": "Les documents que vous ajoutez vont dans ce compte Arvest ({label}).",
    "Open Arvest": "Ouvrir Arvest",
    "Open Arvest ↗": "Ouvrir Arvest ↗",
    "Light mode": "Mode clair",
    "Built with": "Réalisé avec",
    "Corpora & filters": "Corpus et filtres",
    "Show the documents": "Voir les documents",
    "Dark mode": "Mode sombre",
    "Disconnect": "Se déconnecter",
    "Connect your Arvest account to add documents to it.": "Connectez votre compte Arvest pour y ajouter des documents.",
    "Connect to Arvest": "Se connecter à Arvest",
    "you@example.org": "vous@exemple.org",
    "Cancel": "Annuler",
    "Connect": "Se connecter",
    "Email": "E-mail",
    "Password": "Mot de passe",
    "Your email and password go only to Arvest ({label}). This page keeps the session in this tab until you close it or disconnect.":
        "Votre e-mail et votre mot de passe ne vont qu'à Arvest ({label}). Cette page garde la session dans cet onglet jusqu'à ce que vous le fermiez ou vous déconnectiez.",
    "Three refusals in a row: wait two minutes before trying again (Arvest blocks addresses that insist).":
        "Trois refus de suite : attendez deux minutes avant de réessayer (Arvest bloque les adresses qui insistent).",
    "Give your Arvest email and password.": "Indiquez votre e-mail et votre mot de passe Arvest.",
    "Connecting…": "Connexion…",
    "Connected to Arvest as {name}.": "Connecté à Arvest : {name}.",
    "Documents are being added to Arvest. Disconnect once they are done.": "Des documents sont en cours d'ajout à Arvest. Déconnectez-vous une fois terminé.",
    "Disconnected from Arvest.": "Déconnecté d'Arvest.",
    "You are not connected to Arvest.": "Vous n'êtes pas connecté à Arvest.",
    "{x} could not be reached. Check your connection, then try again.": "{x} n'a pas pu être joint. Vérifiez votre connexion, puis réessayez.",
    "Arvest no longer accepts this session. Connect again.": "Arvest n'accepte plus cette session. Reconnectez-vous.",
    "{x} answered {n}.": "{x} a répondu {n}.",
    "Arvest did not accept this email and password.": "Arvest n'a pas accepté cet e-mail et ce mot de passe.",
    "Arvest could not log you in ({n}). Try again later.": "Arvest n'a pas pu vous connecter ({n}). Réessayez plus tard.",
    "Arvest answered without a session.": "Arvest a répondu sans session.",
    "Arvest's list of documents": "La liste des documents d'Arvest",

    // ---- making documents
    "Reading your documents…": "Lecture de vos documents…",
    "Sending the video's address…": "Envoi de l'adresse de la vidéo…",
    "Sending {n} images…": "Envoi de {n} images…",
    "Sending the image…": "Envoi de l'image…",
    "Arvest could not make the document ({n}).": "Arvest n'a pas pu créer le document ({n}).",
    "Finding the new document…": "Recherche du nouveau document…",
    "Arvest says it made the document, but it is not in your list. Look in Arvest before adding it again.":
        "Arvest dit avoir créé le document, mais il n'est pas dans votre liste. Regardez dans Arvest avant de l'ajouter à nouveau.",
    "Writing its title, description and folder…": "Écriture de son titre, de sa description et de son dossier…",
    "Writing its title and description…": "Écriture de son titre et de sa description…",
    "its description and folder could not be written": "sa description et son dossier n'ont pas pu être écrits",
    "its description could not be written": "sa description n'a pas pu être écrite",
    "Writing the archival description…": "Écriture de la description archivistique…",
    "its archival description could not be written": "sa description archivistique n'a pas pu être écrite",

    // ---- a collection: corpora
    "All the collections and notebooks": "Toutes les collections et tous les notebooks",
    "Corpora and filters": "Corpus et filtres",
    "Corpora": "Corpus",
    "All": "Tous",
    "None": "Aucun",
    "Filters": "Filtres",
    "Clear all": "Tout effacer",
    "Width of the corpora and filters": "Largeur des corpus et des filtres",
    "Drag to widen or narrow · double-click: back to the usual width": "Glisser pour élargir ou rétrécir · double-clic : largeur habituelle",
    "{n} ticked": "{n} coché(s)",
    "Loading {n} KB…": "Chargement de {n} Ko…",
    "Could not be loaded.": "N'a pas pu être chargé.",
    "Try again": "Réessayer",
    "{n} of its finding aids are still to be downloaded.": "{n} de ses instruments de recherche restent à télécharger.",
    "{a} of {b} finding aids": "{a} instruments de recherche sur {b}",
    "{a} of its {b} records are saved here so far.": "{a} de ses {b} notices sont enregistrées ici pour l'instant.",
    "{a} of {b} saved so far": "{a} sur {b} enregistrées pour l'instant",
    "{n} MB to load when ticked": "{n} Mo à charger une fois coché",
    "No corpus ticked.": "Aucun corpus coché.",
    "Not available here yet": "Pas encore disponibles ici",
    "About {x}": "À propos : {x}",
    "About this corpus": "À propos de ce corpus",
    "Close": "Fermer",
    "{n} views": "{n} vues",
    "{n} records here": "{n} notices ici",
    "Exercise": "Exercice",
    ": ": " : ",
    "Rights": "Droits",
    "Note": "Note",
    "Not here yet": "Pas encore ici",
    "Open it on its site ↗": "L'ouvrir sur son site ↗",
    "{n} finding aids": "{n} instruments de recherche",
    "Finding aid": "Instrument de recherche",

    // ---- filters
    "Level {n}": "Niveau {n}",
    "Places": "Lieux",
    "People": "Personnes",
    "Subjects": "Sujets",
    "{n} chosen": "{n} choisi(s)",
    "Remove {x}": "Retirer {x}",
    "Dates": "Dates",
    "Images": "Images",
    "with or without": "avec ou sans",
    "No filter chosen: open to filter by place, date, ": "Aucun filtre choisi : ouvrez pour filtrer par lieu, date, ",
    "level": "niveau",
    "To year": "Jusqu'à l'année",
    "From year": "À partir de l'année",
    "to": "à",
    "Only documents with images": "Seulement les documents avec images",
    "Find a {x}…": "Chercher : {x}…",
    "Find in {x}": "Chercher dans {x}",
    "Show fewer": "Afficher moins",
    "Show all {n}": "Afficher les {n}",
    "Remove the dates": "Retirer les dates",

    // ---- results
    "Documents": "Documents",
    "Document": "Document",
    "Search the corpora ticked: names, places, call numbers…": "Chercher dans les corpus cochés : noms, lieux, cotes…",
    "Search": "Rechercher",
    "Images in a grid": "Les images en grille",
    "Grid": "Grille",
    "A list: click a column's title to sort by it": "Une liste : cliquez sur le titre d'une colonne pour trier",
    "List": "Liste",
    "Archival order": "Ordre archivistique",
    "Date": "Date",
    "Title": "Titre",
    "Call number": "Cote",
    "Corpus": "Corpus",
    "Classification": "Classement",
    "Sort: {x}": "Tri : {x}",
    "No image online": "Pas d'image en ligne",
    "Image unavailable": "Image indisponible",
    "{n} images": "{n} images",
    " of {n} documents": " documents sur {n}",
    "Tick a corpus": "Cochez un corpus",
    "Its documents show here, to browse; the search and the filters narrow them.": "Ses documents s'affichent ici ; la recherche et les filtres les restreignent.",
    "Loading the corpora…": "Chargement des corpus…",
    "Nothing matches": "Aucun résultat",
    "No document of the corpora ticked has “{q}” with these filters.": "Aucun document des corpus cochés ne contient « {q} » avec ces filtres.",
    "No document matches these filters.": "Aucun document ne correspond à ces filtres.",
    "Pages": "Pages",
    "‹ Previous": "‹ Précédente",
    "Page {a} of {b}": "Page {a} sur {b}",
    "Next ›": "Suivante ›",
    "Choose it, to add several to Arvest at once (or ⌘/Ctrl-click the card; Shift-click: all from the last one)":
        "Le choisir, pour en ajouter plusieurs à Arvest d'un coup (ou ⌘/Ctrl-clic sur la carte ; Maj-clic : tous depuis le dernier)",
    "Choose {x}": "Choisir {x}",
    "Choose all on this page": "Tout choisir sur cette page",
    "In Arvest": "Dans Arvest",
    "video": "vidéo",
    "Their finding aids: {ids}. Choose one in the filters, “{label}”.": "Leurs instruments de recherche : {ids}. Choisissez-en un dans les filtres, « {label} ».",

    // ---- one record
    "{x}, image {n}": "{x}, image {n}",
    "Previous image": "Image précédente",
    "Next image": "Image suivante",
    "The next page is asked for when you turn to it": "La page suivante est demandée quand vous y passez",
    "No image online for this record.": "Pas d'image en ligne pour cette notice.",
    "Video": "Vidéo",
    "on {site}": "sur {site}",
    " (the first {n} go to Arvest)": " (les {n} premières vont dans Arvest)",
    "{n} seen so far: the dossier's pages are found when you turn them, or when it is added":
        "{n} vues pour l'instant : les pages du dossier sont trouvées quand vous les tournez, ou quand il est ajouté",
    "Watch on {site} ↗": "Regarder sur {site} ↗",
    "On the site of {src} ↗": "Sur le site {src} ↗",
    "The image on the site of {src} ↗": "L'image sur le site {src} ↗",
    "Adding…": "Ajout…",
    "Add again": "Ajouter à nouveau",
    "Add to Arvest": "Ajouter à Arvest",

    // ---- choosing and adding
    "At most {max} documents at a time: {more}. Add these first.": "Au plus {max} documents à la fois : {more}. Ajoutez d'abord ceux-ci.",
    "{n} more were chosen": "{n} de plus ont été choisis",
    "none more were chosen": "aucun de plus n'a été choisi",
    "Adding {a} of {b} to Arvest…": "Ajout de {a} sur {b} à Arvest…",
    " document chosen": " document choisi",
    " documents chosen": " documents choisis",
    "Clear": "Effacer",
    "Add {n} to Arvest": "Ajouter {n} à Arvest",
    "Download {x}": "Télécharger {x}",
    "Download its images": "Télécharger ses images",
    "Download the image": "Télécharger l'image",
    "Download images": "Télécharger les images",
    "Downloading…": "Téléchargement…",
    "Download the images of the documents chosen, under their own names": "Télécharger les images des documents choisis, sous leur propre nom",
    "{a} of {b} images downloaded: the site of {src} does not let this page save the others.": "{a} images sur {b} téléchargées : le site {src} ne laisse pas cette page enregistrer les autres.",
    "Finding its pages on the site of {src}: {n}…": "Recherche de ses pages sur le site {src} : {n}…",
    "Add {n} documents to your Arvest account?": "Ajouter {n} documents à votre compte Arvest ?",
    "They go to the documents of {name} ({label}), one at a time, in the folder {folders}.": "Ils vont dans les documents de {name} ({label}), un à la fois, dans le dossier {folders}.",
    "{n} of them were already added during this visit: they would be there twice.": "{n} d'entre eux ont déjà été ajoutés pendant cette visite : ils y seraient deux fois.",
    "{n} have more than {max} images: only their first {max} go in.": "{n} ont plus de {max} images : seules leurs {max} premières y vont.",
    "Add {n}": "Ajouter {n}",
    "This record has {n} images.": "Cette notice a {n} images.",
    "The Arvest document gets the first {max}; the others stay on the site of {src}.": "Le document Arvest reçoit les {max} premières ; les autres restent sur le site {src}.",
    "Add it": "L'ajouter",
    "Starting…": "Démarrage…",
    "In your Arvest documents, folder {f}": "Dans vos documents Arvest, dossier {f}",
    "“{x}” is in your Arvest documents, folder {f}": "« {x} » est dans vos documents Arvest, dossier {f}",
    "Something went wrong ({x}).": "Quelque chose s'est mal passé ({x}).",
    "Not added.": "Non ajouté.",
    "{n} documents are in your Arvest documents.": "{n} documents sont dans vos documents Arvest.",
    "{a} of {b} documents were added.": "{a} documents sur {b} ont été ajoutés.",
    "The {n} after it were not sent. Those not added stay chosen.": "Les {n} suivants n'ont pas été envoyés. Ceux qui n'ont pas été ajoutés restent choisis.",
    "Not everything was added": "Tout n'a pas été ajouté",
    "The corpora could not be read": "Les corpus n'ont pas pu être lus",
    "Reload the page.": "Rechargez la page.",
    "A page of Arvest Learn, made with Arvest.": "Une page d'Arvest Learn, faite avec Arvest.",
    // Add a list (import.html)
    "Reading {coll} · {corpus} ({kb})…": "Lecture de {coll} · {corpus} ({kb})…",
    "The collections could not all be read: reload the page.": "Les collections n'ont pas toutes pu être lues : rechargez la page.",
    "No collection or corpus is called “{x}”.": "Aucune collection ni aucun corpus ne s'appelle « {x} ».",
    "{n} records have this {by}: give the identifier their card shows, or add a corpus column.": "{n} notices ont cet {by} : donnez l'identifiant qu'affiche leur fiche, ou ajoutez une colonne corpus.",
    "identifier": "identifiant",
    "call number": "cote",
    "title": "titre",
    "The same record as line {n}: its values join that line's.": "La même notice qu'à la ligne {n} : ses valeurs rejoignent celles de cette ligne.",
    "No image online for this record: it cannot become a document.": "Pas d'image en ligne pour cette notice : elle ne peut pas devenir un document.",
    "Looking in your Arvest documents…": "Recherche dans vos documents Arvest…",
    "Your Arvest documents could not be read ({x}).": "Vos documents Arvest n'ont pas pu être lus ({x}).",
    "Add": "Ajouter",
    "A new document in your Arvest, in its corpus's folder, with these values as its Data": "Un nouveau document dans votre Arvest, dans le dossier de son corpus, avec ces valeurs pour Données",
    "Update": "Mettre à jour",
    "Already in your Arvest: these values go into its Data": "Déjà dans votre Arvest : ces valeurs vont dans ses Données",
    "No change": "Aucun changement",
    "Already in your Arvest, with these values": "Déjà dans votre Arvest, avec ces valeurs",
    "Next time": "La prochaine fois",
    "At most {n} documents are made at a time: send the list again for these": "Au plus {n} documents sont créés à la fois : renvoyez la liste pour ceux-ci",
    "Twice": "En double",
    "Cannot add": "Impossible à ajouter",
    "Ambiguous": "Ambigu",
    "Not found": "Introuvable",
    "No record of the collections has this identifier": "Aucune notice des collections n'a cet identifiant",
    "No identifier": "Sans identifiant",
    "Show these lines alone": "N'afficher que ces lignes",
    "{n} lines": "{n} lignes",
    "Show all": "Tout afficher",
    "number": "nombre",
    "date": "date",
    "list": "liste",
    "text": "texte",
    "Identifier: column “{x}”.": "Identifiant : colonne « {x} ».",
    "Where to look: “{x}”.": "Où chercher : « {x} ».",
    "Data:": "Données :",
    "No other column: no Data, the records are only added.": "Aucune autre colonne : pas de Données, les notices sont seulement ajoutées.",
    "Data value “{x}”, read as a {k}": "Valeur de Données « {x} », lue comme {k}",
    "Identifier": "Identifiant",
    "Record": "Notice",
    "What it will do": "Ce qu'elle fera",
    "found by its {by}": "trouvée par son {by}",
    "Looking…": "Recherche…",
    "to {f}": "dans {f}",
    "its record noted, to find it faster": "sa notice notée, pour le retrouver plus vite",
    "Sending…": "Envoi…",
    "Connect to Arvest to see which records are already in your account: those have their Data updated, the others are added.": "Connectez-vous à Arvest pour voir quelles notices sont déjà dans votre compte : leurs Données sont mises à jour, les autres sont ajoutées.",
    "Sending line {a} of {b}…": "Envoi de la ligne {a} sur {b}…",
    "Done: every line that could be sent is in your Arvest.": "Terminé : toutes les lignes qui pouvaient l'être sont dans votre Arvest.",
    "Nothing to send: no line adds or updates a document.": "Rien à envoyer : aucune ligne n'ajoute ni ne met à jour de document.",
    "Add {a} and update {b}": "Ajouter {a} et mettre à jour {b}",
    "Update {n} in Arvest": "Mettre à jour {n} dans Arvest",
    "In the documents of {name} ({label}):": "Dans les documents de {name} ({label}) :",
    "{n} new documents, one at a time, in {f}": "{n} nouveaux documents, un à la fois, dans {f}",
    "{n} documents already there: their Data updated (other values kept)": "{n} documents déjà présents : leurs Données mises à jour (les autres valeurs gardées)",
    "{n} more to add next time (at most {max} at a time)": "{n} de plus à ajouter la prochaine fois (au plus {max} à la fois)",
    "Data updated": "Données mises à jour",
    "Its record noted": "Sa notice notée",
    "Added": "Ajouté",
    "Added, in {f}": "Ajouté, dans {f}",
    "{n} lines are in your Arvest.": "{n} lignes sont dans votre Arvest.",
    "{a} of {b} lines were sent.": "{a} lignes sur {b} ont été envoyées.",
    "Line {n}: {x}": "Ligne {n} : {x}",
    "The lines after it were not sent: send the list again once Arvest answers.": "Les lignes suivantes n'ont pas été envoyées : renvoyez la liste quand Arvest répondra.",
    "Not everything was sent": "Tout n'a pas été envoyé",
    "Every collection": "Toutes les collections",
    "Download it, to start your own from it": "La télécharger, pour partir d'elle",
    "The collections could not be read: reload the page.": "Les collections n'ont pas pu être lues : rechargez la page.",
    "Arvest did not save its Data ({n}).": "Arvest n'a pas enregistré ses Données ({n}).",
    "Give it in a list to add or update this document (Add a list to Arvest)": "Donnez-le dans une liste pour ajouter ou mettre à jour ce document (Ajouter une liste à Arvest)",
    "Add a list · Arvest Learn": "Ajouter une liste · Arvest Learn",
    "Add a list of records to your Arvest account, with values of your own.": "Ajouter une liste de notices à votre compte Arvest, avec vos propres valeurs.",
    "/ Add a list": "/ Ajouter une liste",
    "Add a list to Arvest": "Ajouter une liste à Arvest",
    "A table of records from the collections, one per line, with values of your own in the other columns. See what will happen to each line, then send them: each record becomes a document of your Arvest in its corpus's folder, your values its Data; a record already there has its Data updated.": "Un tableau de notices des collections, une par ligne, avec vos propres valeurs dans les autres colonnes. Voyez ce qui va arriver à chaque ligne, puis envoyez-les : chaque notice devient un document de votre Arvest dans le dossier de son corpus, vos valeurs ses Données ; une notice déjà présente voit ses Données mises à jour.",
    "Your list": "Votre liste",
    "Drop a CSV file here, or": "Déposez un fichier CSV ici, ou",
    "choose one": "choisissez-en un",
    "From a spreadsheet: Save as CSV (commas or semicolons). The first line names the columns.": "Depuis un tableur : Enregistrer au format CSV (virgules ou points-virgules). La première ligne nomme les colonnes.",
    "The list, as CSV": "La liste, en CSV",
    "id,year,group 2017877351,1941,A FRAN_0198_0002_L-medium.jpg,1809,B": "id,année,groupe 2017877351,1941,A FRAN_0198_0002_L-medium.jpg,1809,B",
    "Or try an example, its values taken from the records' own descriptions:": "Ou essayez un exemple, ses valeurs tirées des descriptions des notices elles-mêmes :",
    "How a line is read": "Comment une ligne est lue",
    "id": "id",
    "(or the first column)": "(ou la première colonne)",
    "collection, corpus": "collection, corpus",
    "(optional)": "(facultatif)",
    "every other column": "toute autre colonne",
    "The record's <b>identifier</b>, as its card in a collection shows it (<code>FRAN_IR_058572/d_1</code>, <code>2017877351</code>, <code>TelAviv1981</code>); or the name of one of its images as you saved it (<code>FRAN_0198_0002_L-medium.jpg</code>, <code>8a19084v.jpg</code>); or its page at the source. Its call number or its title also work, when no other record has the same.": "L'<b>identifiant</b> de la notice, tel que sa fiche dans une collection l'affiche (<code>FRAN_IR_058572/d_1</code>, <code>2017877351</code>, <code>TelAviv1981</code>) ; ou le nom d'une de ses images telle que vous l'avez enregistrée (<code>FRAN_0198_0002_L-medium.jpg</code>, <code>8a19084v.jpg</code>) ; ou sa page à la source. Sa cote ou son titre fonctionnent aussi, quand aucune autre notice n'a les mêmes.",
    "Where to look: <code>pictoria</code>, <code>fsa</code>, <code>avignon</code>, or a corpus's id or title. Needed only when several records share an identifier.": "Où chercher : <code>pictoria</code>, <code>fsa</code>, <code>avignon</code>, ou l'id ou le titre d'un corpus. Utile seulement quand plusieurs notices partagent un identifiant.",
    "A <b>Data</b> value of that name, as Arvest's Data tab shows it: a number, a date (<code>1936-11-02</code>), text, or a list (<code>Paris | Lyon</code>). An empty cell leaves the value as it is.": "Une valeur de <b>Données</b> de ce nom, comme l'onglet Données d'Arvest l'affiche : un nombre, une date (<code>1936-11-02</code>), du texte, ou une liste (<code>Paris | Lyon</code>). Une cellule vide laisse la valeur telle quelle.",
    "The same lists work in a notebook: <a href=\"notebooks.html#add-a-list\">Add a list of records to Arvest</a>.": "Les mêmes listes fonctionnent dans un notebook : <a href=\"notebooks.html#add-a-list\">Ajouter une liste de notices à Arvest</a>.",
    "What will happen": "Ce qui va se passer",
    "Nothing is sent yet. Each line, its record, and what it will do in your Arvest.": "Rien n'est encore envoyé. Chaque ligne, sa notice, et ce qu'elle fera dans votre Arvest.",
    "Into your Arvest": "Dans votre Arvest",
    "Made with <a href=\"https://arvest.app\" target=\"_blank\" rel=\"noopener\">Arvest</a>. Images are read from the collections' own sites, in your browser; each collection says on which terms its documents may be used.": "Fait avec <a href=\"https://arvest.app\" target=\"_blank\" rel=\"noopener\">Arvest</a>. Les images sont lues sur les sites des collections elles-mêmes, dans votre navigateur ; chaque collection dit à quelles conditions ses documents peuvent être utilisés.",
    "Add a list to Arvest…": "Ajouter une liste à Arvest…",
    "A CSV of records from the collections, with values of your own: added to your Arvest, or their Data updated": "Un CSV de notices des collections, avec vos propres valeurs : ajoutées à votre Arvest, ou leurs Données mises à jour",
};

// Once FR is defined: the page's own text, and the switch.
if (typeof document !== "undefined") {
    translate_page();
    draw_switch();
}
