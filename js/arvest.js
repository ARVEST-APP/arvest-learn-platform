// The visitor's Arvest account: logging in, and making Arvest documents from records.
//
// Straight from the visitor's browser to the Arvest API (it answers any site: the backend's
// app.enableCors()). The password goes to Arvest only, once; the token Arvest gives back is
// kept in this tab's sessionStorage (gone when the tab closes), never anywhere else.
//
// Arvest bans an address after too many refused requests: a refused token (401) is dropped at
// once and nothing is retried; documents are made one at a time, with a pause between them.
//
// A document is made as the Arvest playground makes one from images found in IIIF search
// (arvest-playground routes/documents add_image_from_search): POST /manifest/creation with the
// images' addresses (Arvest's server reads each image once, for its size), then the title,
// description and thumbnail (PATCH), then the record's description in the IIIF manifest
// (PATCH /manifest/updateJson).

import { t } from "./i18n.js";

const TARGETS = {
    live: { label: "arvest.app", api: "https://api.arvest.app", resources: "https://resource.arvest.app", app: "https://workspace.arvest.app/playground" },
    local: { label: t("local Arvest"), api: "http://localhost:3100", resources: "http://localhost:9100", app: "http://localhost:3000" },
};

const MAX_FIELD = 255;            // Arvest's title and description columns: longer fails the PATCH
export const MAX_IMAGES = 60;     // images in one document (Arvest's server reads each one)
const PAUSE_MS = 800;             // between two documents

export class ArvestError extends Error {
    constructor(kind, message) {
        super(message);
        this.kind = kind;   // "refused" | "expired" | "network" | "http" | "made-unknown"
    }
}

/** Which Arvest: the live one, or ?arvest=local on a page served from localhost. */
export function arvest_target(location = globalThis.location) {
    const local_page = ["localhost", "127.0.0.1"].includes(location?.hostname);
    const asked = new URLSearchParams(location?.search ?? "").get("arvest");
    return local_page && asked === "local" ? { id: "local", ...TARGETS.local } : { id: "live", ...TARGETS.live };
}

export function clip(text, max = MAX_FIELD) {
    const t = String(text ?? "");
    return t.length > max ? t.slice(0, max - 1).trimEnd() + "…" : t;
}

/** A folder path as Arvest's Documents page writes it: "a / b//c/" -> "a/b/c". */
export function norm_folder(path) {
    return String(path ?? "").split("/").map((p) => p.trim()).filter(Boolean).join("/");
}

/** A stored file's name in an address (Arvest names files encodeURIComponent(title)). */
function path_in_url(path) {
    return String(path ?? "").split("/").map((p) => encodeURIComponent(p)).join("/");
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export class Arvest {
    constructor(target = arvest_target(), storage = globalThis.sessionStorage) {
        this.target = target;
        this.storage = storage;
        this.key = `arvest-learn-token@${target.id}`;   // one login for every collection
        this.token = storage?.getItem(this.key) ?? null;
        this.profile = null;
        this.queue = Promise.resolve();
        this.on_change = () => {};
    }

    get connected() {
        return !!(this.token && this.profile);
    }

    get name() {
        return this.profile?.name || this.profile?.mail || "";
    }

    _forget() {
        this.token = null;
        this.profile = null;
        this.storage?.removeItem(this.key);
        this.on_change();
    }

    async _fetch(path, options = {}, { auth = true } = {}) {
        if (auth && !this.token) throw new ArvestError("expired", t("You are not connected to Arvest."));
        const headers = { ...(options.headers ?? {}) };
        if (auth) headers.Authorization = `Bearer ${this.token}`;
        let response;
        try {
            response = await fetch(path.startsWith("http") ? path : this.target.api + path, { ...options, headers });
        } catch (e) {
            throw new ArvestError("network", t("{x} could not be reached. Check your connection, then try again.", { x: this.target.label }));
        }
        if (auth && response.status === 401) {
            // Never send a refused token again: Arvest bans an address after too many.
            this._forget();
            throw new ArvestError("expired", t("Arvest no longer accepts this session. Connect again."));
        }
        return response;
    }

    async _json(path, options = {}, what = "Arvest") {
        const response = await this._fetch(path, options);
        if (!response.ok) throw new ArvestError("http", t("{x} answered {n}.", { x: what, n: response.status }));
        return response.json();
    }

    /** Checks a token kept from earlier in this tab; forgets it when Arvest refuses it. */
    async restore() {
        if (!this.token) return false;
        try {
            this.profile = await this._json("/auth/profile");
        } catch (e) {
            if (e.kind !== "expired") this.profile = null;
            this.on_change();
            return false;
        }
        this.on_change();
        return true;
    }

    async login(email, password) {
        const response = await this._fetch("/auth/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ mail: email, password }),
        }, { auth: false });
        if (response.status === 401 || response.status === 403 || response.status === 404) {
            throw new ArvestError("refused", t("Arvest did not accept this email and password."));
        }
        if (!response.ok) throw new ArvestError("http", t("Arvest could not log you in ({n}). Try again later.", { n: response.status }));
        const data = await response.json().catch(() => null);
        if (!data?.access_token) throw new ArvestError("http", t("Arvest answered without a session."));
        this.token = data.access_token;
        this.storage?.setItem(this.key, this.token);
        try {
            this.profile = await this._json("/auth/profile");
        } catch (e) {
            this._forget();
            throw e;
        }
        this.on_change();
        return this.profile;
    }

    logout() {
        this._forget();
    }

    async _manifests() {
        return this._json("/link-manifest-group/manifests", {}, t("Arvest's list of documents"));
    }

    /**
     * Makes one Arvest document, waiting for any being made before (Arvest does not say which
     * document it made: it is found as the account's own newest one that was not there before).
     *
     * @param {{ title: string, description: string, images: string[], video?: string, thumbnail: string,
     *           metadata: [string, string][], homepage?: string, attribution?: string,
     *           folder?: string }} doc   folder: a path in the account's Documents ("PictorIA/Plans…": collection/corpus)
     * @param {(step: string) => void} [on_step]
     * @returns {Promise<{ id, title, url }>}
     */
    add_document(doc, on_step = () => {}) {
        const run = this.queue.then(() => this._add_document(doc, on_step));
        this.queue = run.catch(() => {}).then(() => sleep(PAUSE_MS));
        return run;
    }

    async _add_document(doc, on_step) {
        const title = clip(doc.title, 200);
        const images = doc.images.slice(0, MAX_IMAGES);
        on_step(t("Reading your documents…"));
        const before = new Set((await this._manifests()).map((m) => m.id));

        on_step(doc.video ? t("Sending the video's address…") : images.length > 1 ? t("Sending {n} images…", { n: images.length }) : t("Sending the image…"));
        // A video (YouTube, PeerTube): Arvest's server reads its size and length from the site.
        const media = doc.video
            ? [{ title, type: "Video", value: doc.video, thumbnailUrl: doc.thumbnail ?? "" }]
            : images.map((url, n) => ({ title: images.length > 1 ? `${title} (${n + 1})` : title, type: "Image", value: url, thumbnailUrl: url }));
        const response = await this._fetch("/link-manifest-group/manifest/creation", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                idCreator: this.profile.id,
                title,
                manifestThumbnail: doc.thumbnail ?? "",
                manifestMedias: [{ media }],
            }),
        });
        if (response.status !== 201 && !response.ok) {
            throw new ArvestError("http", t("Arvest could not make the document ({n}).", { n: response.status }));
        }

        on_step(t("Finding the new document…"));
        const mine = (m) => !m.shared && String(m.idCreator) === String(this.profile.id);
        const made = (await this._manifests())
            .filter((m) => !before.has(m.id) && mine(m))
            .sort((a, b) => new Date(b.created_at) - new Date(a.created_at))[0];
        if (!made) throw new ArvestError("made-unknown", t("Arvest says it made the document, but it is not in your list. Look in Arvest before adding it again."));

        on_step(doc.folder ? t("Writing its title, description and folder…") : t("Writing its title and description…"));
        // The folder is the document's own: metadata.folder, as Arvest's Documents page keeps it
        // (arvest-playground docs/folders.md). Whatever else its metadata holds is kept.
        let metadata = made.metadata;
        if (typeof metadata === "string") { try { metadata = JSON.parse(metadata); } catch (e) { metadata = {}; } }
        metadata = { ...(metadata && typeof metadata === "object" && !Array.isArray(metadata) ? metadata : {}) };
        if (doc.folder) metadata.folder = norm_folder(doc.folder);
        const saved = await this._fetch("/link-manifest-group/manifest", {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                ...made,
                title,
                description: clip(doc.description),
                thumbnailUrl: doc.thumbnail ?? made.thumbnailUrl,
                metadata,
            }),
        });
        const notes = [];
        if (!saved.ok) notes.push(doc.folder ? t("its description and folder could not be written") : t("its description could not be written"));

        on_step(t("Writing the archival description…"));
        const json_url = `${this.target.resources}/${made.hash}/${path_in_url(made.path)}`;
        try {
            const manifest = await (await fetch(json_url, { cache: "no-cache" })).json();
            manifest.label = { fr: [doc.title] };
            manifest.metadata = doc.metadata
                .filter(([, v]) => v)
                .map(([label, value]) => ({ label: { fr: [label] }, value: { fr: [value] } }));
            if (doc.attribution) manifest.requiredStatement = { label: { fr: ["Attribution"] }, value: { fr: [doc.attribution] } };
            if (doc.homepage) manifest.homepage = [{ id: doc.homepage, type: "Text", format: "text/html", label: { fr: [doc.title] } }];
            const wrote = await this._fetch("/link-manifest-group/manifest/updateJson", {
                method: "PATCH",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ json: manifest, manifestId: made.id, origin: made.origin, path: made.path, hash: made.hash }),
            });
            if (!wrote.ok) notes.push(t("its archival description could not be written"));
        } catch (e) {
            if (e.kind === "expired") throw e;
            notes.push(t("its archival description could not be written"));
        }
        return { id: made.id, title, url: `${this.target.app}/documents`, notes, cut: doc.images.length - images.length };
    }
}
