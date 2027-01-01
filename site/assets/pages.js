// Seiten hinter #/…: Suche, Einheit, Adresse, Gemeinde, Orte, Vorbehalte.
// Daten aus data/ (scripts/build_pages.py), in Teilen geladen.
(async function () {
  const lang = (document.documentElement.lang || "de").slice(0, 2);
  const t = await fetch(`i18n/${lang}.json`).then(r => r.json());
  const nf = new Intl.NumberFormat("de-CH");
  const n = v => nf.format(v);
  const hlsUrl = id => `https://hls-dhs-dss.ch/${lang === "fr" ? "fr" : "de"}/articles/${id}/`;  // HLS: de, fr, it
  const el = (tag, attrs = {}, ...kids) => {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (k === "class") e.className = v;
      else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
      else e.setAttribute(k, v);
    }
    for (const k of kids.flat()) if (k !== null && k !== undefined && k !== false) e.append(k);
    return e;
  };
  const view = document.getElementById("view");
  const overview = document.getElementById("overview");
  const cache = new Map();
  // Teile liegen gzip-gepackt (.json.gz) und werden hier entpackt
  const get = url => {
    if (!cache.has(url)) cache.set(url, fetch(url).then(r => {
      if (!r.ok) throw new Error(url);
      return url.endsWith(".gz") ? new Response(r.body.pipeThrough(new DecompressionStream("gzip"))).json() : r.json();
    }));
    return cache.get(url);
  };

  // gleich gerechnet wie fold() und fnv() in scripts/build_pages.py
  const fold = s => (s || "").replace(/ß/g, "ss").replace(/[æÆ]/g, "ae").replace(/[œŒ]/g, "oe")
    .toLowerCase().normalize("NFD").replace(/\p{M}/gu, "").replace(/[^a-z]/g, "");
  const strip = s => (s || "").trim().replace(/^(von|v\.|de|du|la|le|van|zum|zur)\s+/i, "");
  const shardOf = s => { const k = fold(strip(s)); return k ? (k + "__").slice(0, 2) : "__"; };
  const fnv = (s, mask = 0xff) => {
    let h = 0x811c9dc5;
    for (const b of new TextEncoder().encode(s)) { h ^= b; h = Math.imul(h, 0x01000193) >>> 0; }
    return (h & mask).toString(16).padStart(2, "0");
  };
  const hashArgs = () => {
    const [path, query = ""] = location.hash.slice(2).split("?");
    return [path.split("/").map(decodeURIComponent), new URLSearchParams(query)];
  };
  const link = (href, text, cls) => el("a", cls ? { href, class: cls } : { href }, text);
  const placeHref = m => `#/g/${encodeURIComponent(m)}`;
  const entries = c => (c === 1 ? t.pg_entry_one : t.pg_entries).replace("{n}", n(c));
  const years = y => (y[0] === y[1] ? `${y[0]}` : `${y[0]}–${y[1]}`);
  const tierBadge = tier => tier ? el("span", { class: `pill tier-${tier}` }, t[`tier_${tier}`] || tier) : "";
  const srcBadge = s => el("span", { class: `pill src-${s}` }, s === "ptt" ? t.pg_src_ptt : t.pg_src_ab);

  let places;
  const placeIndex = async () => {
    if (!places) places = new Map((await get("data/places.json")).map(([name, canton, total]) => [name, { canton, total }]));
    return places;
  };

  // Karten der aktuellen Ansicht; beim Wechsel der Ansicht abgebaut, sonst zeichnen sie weiter
  let liveMaps = [];
  const dropMaps = () => { for (const m of liveMaps) { try { m.remove(); } catch { /* schon weg */ } } liveMaps = []; };
  // Karte (Leaflet erst laden, wenn eine Seite sie braucht)
  let leaflet;
  const loadLeaflet = () => leaflet ??= new Promise((res, rej) => {
    document.head.append(el("link", { rel: "stylesheet", href: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css" }));
    const s = el("script", { src: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js" });
    s.onload = () => res(window.L); s.onerror = rej;
    document.head.append(s);
  });
  const map = async (box, geo, label) => {
    if (!geo) { box.remove(); return; }
    try {
      const L = await loadLeaflet();
      const m = L.map(box, { scrollWheelZoom: false }).setView(geo, 12);
      liveMaps.push(m);
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 18, attribution: "© OpenStreetMap",
      }).addTo(m);
      L.circleMarker(geo, { radius: 8 }).addTo(m).bindTooltip(label);
    } catch { box.replaceChildren(el("p", { class: "muted" }, t.pg_map_error)); }
  };

  // ── Ansichten ────────────────────────────────────────────────────────────
  let focusPlace = false;
  const srcSelect = value => {
    const lab = el("label", { class: "ctl" }, el("span", {}, t.pg_src_filter),
      el("select", { name: "src" }, ...[["", t.pg_src_all], ["t", t.pg_src_only_ptt], ["a", t.pg_src_only_ab]].map(([v, txt]) => {
        const o = el("option", { value: v }, txt); if (v === value) o.selected = true; return o;
      })));
    return lab;
  };
  const srcOk = (flag, want) => !want || flag === want || flag === "b";
  const searchTabs = active => el("nav", { class: "tabs", "aria-label": t.pg_search_h },
    el("a", { href: "#/suche", class: active === "name" ? "on" : "", "aria-current": active === "name" ? "page" : "false" }, t.pg_tab_name),
    el("a", { href: "#/suche?b=", class: active === "beruf" ? "on" : "", "aria-current": active === "beruf" ? "page" : "false" }, t.pg_tab_occ),
    el("a", { href: "#/suche?v=ft", class: active === "ft" ? "on" : "", "aria-current": active === "ft" ? "page" : "false" }, t.pg_tab_ft));

  // ── Unscharfer Namensvergleich (M7), gleich gerechnet wie scripts/fuzzy.py ─────
  const OCR_PAIRS = new Set(["bh", "hn", "ce", "il", "lt", "ft", "nu", "ao", "eo", "un", "cg", "bp", "do", "mn", "rn", "ij", "kh", "ec",
    "gc", "hk", "ei", "lr", "fl", "fs"].map(p => [...p].sort().join("")));
  const fkey = s => {
    s = (s || "").toLowerCase().replace(/ß/g, "ss").replace(/œ/g, "oe").replace(/æ/g, "ae")
      .replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue");
    s = s.normalize("NFKD").replace(/[^\x00-\x7f]/g, "").replace(/[^a-z]/g, "");
    for (const [x, y] of [["ae", "a"], ["oe", "o"], ["ue", "u"], ["ss", "s"], ["ck", "k"], ["th", "t"], ["y", "i"], ["dt", "t"],
      ["tz", "z"], ["ph", "f"], ["ff", "f"], ["ll", "l"], ["mm", "m"], ["nn", "n"], ["rr", "r"], ["tt", "t"]]) s = s.split(x).join(y);
    return s;
  };
  const ocrForm = s => s.split("ii").join("u").split("rn").join("m");
  const dist = (a, b, cap = 3) => {
    a = ocrForm(a); b = ocrForm(b);
    if (Math.abs(a.length - b.length) > cap) return cap + 1;
    let prev2 = null, prev = Array.from({ length: b.length + 1 }, (_, j) => j);
    for (let i = 1; i <= a.length; i++) {
      const cur = [i];
      for (let j = 1; j <= b.length; j++) {
        const x = a[i - 1], y = b[j - 1];
        const sub = x === y ? 0 : (OCR_PAIRS.has([x, y].sort().join("")) ? 0.5 : 1);
        cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + sub);
        if (prev2 && i > 1 && j > 1 && x === b[j - 2] && a[i - 2] === y) cur[j] = Math.min(cur[j], prev2[j - 2] + 1);
      }
      if (Math.min(...cur) > cap) return cap + 1;
      prev2 = prev; prev = cur;
    }
    return prev[b.length];
  };
  const threshold = k => (k.length <= 3 ? 0.5 : k.length <= 6 ? 1 : 2);
  const keyOfLabel = (label, kind) => {
    const bare = strip(label || "");
    return fkey(kind === "p" ? bare.split(",")[0].split("-")[0] : (bare.split(/\s+/)[0] || ""));
  };
  let keyList, foreGroups;
  const keys = async () => keyList ??= await get("data/keys.json.gz");
  const forenames = async () => {
    if (!foreGroups) {
      foreGroups = new Map();
      (await get("data/forenames.json")).forEach((g, i) => g.forEach(w => foreGroups.set(fold(w), i)));
    }
    return foreGroups;
  };
  // passt ein Suchwort zum Namen, Vornamen oder Beruf einer Zeile? (Sprachformen: Charles = Carl)
  // Vornamen auch abgekürzt und mit c statt k: «Jakob» findet «Jac.», «Jak.», «Jacob»; «Jac» findet «Jakob»
  const ck = s => s.replace(/ck/g, "k").replace(/c(?=[aouklr]|$)/g, "k");
  const wordOk = (w, label, occ, groups) => {
    if (fold(label).includes(w) || fold(occ).includes(w)) return true;
    const g = groups.get(w), wk = ck(w);
    const comma = (label || "").indexOf(",");
    for (const m of (label || "").matchAll(/([^\s,.;-]+)(\.?)/g)) {
      const x = fold(m[1]), xk = ck(x), fore = comma >= 0 && m.index > comma;  // Abkürzung nur im Vornamen, nicht «& Co.»
      if (g !== undefined && groups.get(x) === g) return true;
      if (xk.startsWith(wk) || (fore && m[2] && x.length >= 2 && wk.startsWith(xk))) return true;
    }
    return false;
  };

  // ── Berufe übersetzt (feine Liste, scripts/occupations_fine.py; data/berufe.json) ──
  // k: [Schlüssel, Gruppe, de, fr, it, en]; v: {Berufswort ohne Akzente: [Index …]}
  let berufe;
  // Berufe stehen überall als Schlüssel («uhrmacher»), nicht als Nummer: alte Dateien aus dem
  // Zwischenspeicher passen so weiter zu neuen (ein neuer Beruf fehlt höchstens kurz)
  const occList = async () => {
    if (!berufe) { berufe = await get("data/berufe.json"); berufe.byKey = new Map(berufe.k.map(r => [r[0], r])); }
    return berufe;
  };
  const occCol = { de: 2, fr: 3, en: 5 }[lang] ?? 2;
  const occLabel = k => berufe?.byKey.get(k)?.[occCol] || "";
  // Berufe zu einem Suchwort: genaues Wort, sonst Wörter, die so beginnen (gewichtet)
  const occKeysOf = w => (occKeysRaw(w) || []).filter(k => typeof k === "string" && berufe.byKey.has(k));  // alte Datei mit Nummern: nichts
  const occKeysRaw = w => {
    if (!berufe || w.length < 3) return [];
    if (berufe.v[w]) return berufe.v[w];
    const c = new Map();
    for (const [x, ks] of Object.entries(berufe.v)) if (x.startsWith(w)) for (const k of ks) c.set(k, (c.get(k) || 0) + 1);
    const top = Math.max(0, ...c.values());
    return [...c].filter(([, v]) => v >= top / 4).map(([k]) => k);
  };
  // Hinweis «≈ Uhrmacher» an einem Treffer: die erkannten Berufe in der Sprache der Seite
  const occPills = keys => (keys || []).filter(k => typeof k === "string" && occLabel(k)).slice(0, 3).map(i => el("span", { class: "pill tr", title: t.pg_tr_title }, `≈ ${occLabel(i)}`));
  // «mitgesucht: Uhrmacher (horloger, orologiaio, watchmaker)»
  const occAlso = keys => el("p", { class: "sub tr-note" }, t.pg_tr_also, " ",
    ...keys.filter(k => berufe.byKey.has(k)).flatMap((i, j) => { const r = berufe.byKey.get(i); return [j ? "; " : "", el("b", {}, r[occCol]), ` (${[2, 3, 4, 5].filter(c => c !== occCol).map(c => r[c]).join(", ")})`]; }));
  const trBox = on => { const c = el("input", { type: "checkbox" }); c.checked = on; return c; };

  async function search(params) {
    if (params.has("b")) return occSearch(params);
    if (params.get("v") === "ft") return fulltext(params);
    const q = params.get("q") || "", m = params.get("m") || "", src = params.get("s") || "";
    const fuzzy = params.get("f") === "1", kind = params.get("k") || "", withAuth = params.get("n") === "1";
    const sort = params.get("o") || "name", ya = +(params.get("a") || 1860), yz = +(params.get("z") || 1914);
    const extra = new Set((params.get("x") || "").split(",").filter(Boolean));
    const job = params.get("j") || "", tr = params.get("u") === "1";
    const srcSel = srcSelect(src);
    const input = el("input", { type: "search", value: q, placeholder: t.pg_search_ph, "aria-label": t.pg_search_ph, class: "q" });
    const muni = el("input", { type: "search", value: m, placeholder: t.pg_search_place, "aria-label": t.pg_search_place, class: "q q-place" });
    const fz = el("input", { type: "checkbox" }); fz.checked = fuzzy;
    const au = el("input", { type: "checkbox" }); au.checked = withAuth;
    const jobIn = el("input", { type: "search", value: job, placeholder: t.pg_job_ph, "aria-label": t.pg_job_ph, class: "q q-job" });
    const trIn = trBox(tr);
    const kindSel = select([["", t.mp_all], ["p", t.pg_kind_person], ["f", t.pg_kind_firma]], kind, t.mp_kind);
    const sortSel = select([["name", t.pg_sort_name], ["ort", t.pg_sort_place], ["jahr", t.pg_sort_year]], sort, t.pg_sort);
    let range = [ya, yz];
    const out = el("div", { class: "results" });
    const state = (upd = {}) => {
      const p = new URLSearchParams({ q: input.value, m: muni.value, s: srcSel.querySelector("select").value,
        f: fz.checked ? "1" : "", k: kindSel.querySelector("select").value, n: au.checked ? "1" : "",
        o: sortSel.querySelector("select").value, a: range[0], z: range[1], x: [...extra].join(","), j: jobIn.value, u: trIn.checked ? "1" : "", ...upd });
      for (const [k, v] of [...p]) if (!v || (k === "a" && v === "1860") || (k === "z" && v === "1914") || (k === "o" && v === "name")) p.delete(k);
      return `#/suche?${p}`;
    };
    const go = upd => location.replace(state(upd));
    let timer;
    const onInput = () => { clearTimeout(timer); timer = setTimeout(() => go({ x: "" }), 300); };
    input.addEventListener("input", onInput);
    muni.addEventListener("input", onInput);
    jobIn.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(() => go(), 300); });
    jobIn.addEventListener("focus", () => { focusPlace = "job"; });
    trIn.addEventListener("change", () => go());
    for (const c of [srcSel, kindSel, sortSel]) c.querySelector("select").addEventListener("change", () => go());
    fz.addEventListener("change", () => go({ x: "" }));
    au.addEventListener("change", () => go());
    const yearCtl = rangeSlider(1860, 1914, ya, yz, (x, y) => { range = [x, y]; go(); });
    const filters = el("details", { class: "filters", ...(job || fuzzy || kind || withAuth || ya !== 1860 || yz !== 1914 || sort !== "name" ? { open: "" } : {}) },
      el("summary", {}, t.pg_more_filters),
      el("div", { class: "controls" }, el("label", { class: "ctl wide" }, el("span", {}, t.pg_job), jobIn),
        el("label", { class: "check" }, trIn, " ", t.pg_tr), yearCtl, kindSel, sortSel,
        el("label", { class: "check" }, au, " ", t.pg_only_auth)));
    view.replaceChildren(el("h1", {}, t.pg_search_h), searchTabs("name"), el("p", { class: "intro" }, t.pg_search_p),
      el("div", { class: "searchbar" }, input, muni, srcSel),
      el("label", { class: "check fuzzy" }, fz, " ", el("b", {}, t.pg_fuzzy), " ", el("span", { class: "muted" }, t.pg_fuzzy_hint)),
      filters, out);
    muni.addEventListener("focus", () => { focusPlace = true; });
    input.addEventListener("focus", () => { focusPlace = false; });
    const fcs = focusPlace === "job" ? jobIn : focusPlace ? muni : input;
    fcs.focus();
    fcs.setSelectionRange(fcs.value.length, fcs.value.length);
    const words = q.split(/[\s,]+/).filter(Boolean);
    // ohne Namen, aber mit Gemeinde: kleine Gemeinden (< 50 Einheiten, build_pages.py SMALL_PLACE) ganz zeigen
    let placeRows = null;
    if (!words.length || fold(strip(q)).length < 2) {
      const pm = m.trim() ? [...(await placeIndex()).keys()].find(k => fold(k) === fold(m)) : null;
      let g = null;
      if (pm) { try { g = (await get(`data/g/${fnv(pm, 0x3f)}.json.gz`))[pm]; } catch { /* fehlt */ } }
      if (!g?.all) {
        out.append(el("p", { class: "muted" }, g ? t.pg_place_big.replace("{p}", g.n)
          .replace("{n}", n((g.ent.person || 0) + (g.ent.firma || 0))) : t.pg_search_hint));
        return;
      }
      placeRows = g.all;
    }
    const firstRaw = strip(q).split(/[\s,]+/)[0];
    const first = fold(firstRaw);
    const rest = words.slice(1).map(fold).filter(Boolean);
    const mf = fold(m);
    // Beruf (Weitere Filter): jedes Wort muss im Beruf oder Zusatz der Einheit stehen
    const jobs = job.split(/[\s,;]+/).map(fold).filter(w => w.length >= 2);
    await occList();
    const jobKeys = jobs.map(w => tr ? occKeysOf(w) : []);
    const groups = await forenames();
    let rows = [], keyset = null, chips = [];
    if (placeRows) {
      rows = placeRows;
    } else if (fuzzy) {
      const qk = fkey(firstRaw);
      const K = await keys();
      const count = new Map(K.map(k => [k[0], k[2]]));
      const qc = count.get(qk) || 0;
      const near = [];
      for (const [k, disp, c, sh] of K) {
        if (Math.abs(k.length - qk.length) > 2) continue;
        const d = k === qk ? 0 : dist(qk, k);
        if (d <= threshold(qk)) near.push({ k, disp, c, sh, d });
      }
      near.sort((x, y) => x.d - y.d || y.c - x.c);
      keyset = new Set([qk, ...extra]);
      chips = near.filter(x => x.k !== qk).slice(0, 40);
      const shards = new Set(near.filter(x => keyset.has(x.k)).flatMap(x => x.sh));
      if (!shards.size) shards.add(shardOf(q));
      for (const sh of shards) { try { rows = rows.concat(await get(`data/names/${sh}.json.gz`)); } catch { /* fehlt */ } }
      out.append(el("div", { class: "chips" },
        el("p", { class: "sub" }, t.pg_fuzzy_exact.replace("{k}", qk).replace("{n}", n(qc))),
        chips.length ? el("p", { class: "sub" }, t.pg_fuzzy_similar) : el("p", { class: "muted" }, t.pg_fuzzy_none),
        ...chips.map(x => {
          const ocrLike = x.d <= 0.5 && x.c <= Math.max(2, 0.1 * qc);
          const on = extra.has(x.k);
          const b = el("button", { type: "button", class: "chip" + (on ? " on" : "") + (ocrLike ? " ocr" : ""), "aria-pressed": on ? "true" : "false",
            title: x.d <= 0.5 ? t.pg_chip_ocr : t.pg_chip_dist.replace("{d}", String(x.d)) }, `${x.disp} (${n(x.c)})`);
          b.addEventListener("click", () => { on ? extra.delete(x.k) : extra.add(x.k); go({ x: [...extra].join(",") }); });
          return b;
        })));
    } else {
      try { rows = await get(`data/names/${shardOf(q)}.json.gz`); } catch { rows = []; }
    }
    const hits = rows.filter(r => {
      const nameOk = keyset ? keyset.has(keyOfLabel(r[1], r[5])) : fold(strip(r[1])).startsWith(first);
      return nameOk && rest.every(w => wordOk(w, r[1], r[8], groups))
        && (!mf || fold(r[2]).includes(mf)) && srcOk(r[9], src)
        && jobs.every((w, i) => fold(r[8]).includes(w) || (r[10] || []).some(k => jobKeys[i].includes(k)))
        && (!kind || r[5] === kind) && (!withAuth || r[7]) && r[3] <= range[1] && r[4] >= range[0];
    });
    const cmp = {
      name: (x, y) => fold(x[1]).localeCompare(fold(y[1])) || x[2].localeCompare(y[2], "de") || x[3] - y[3],
      ort: (x, y) => x[2].localeCompare(y[2], "de") || fold(x[1]).localeCompare(fold(y[1])),
      jahr: (x, y) => x[3] - y[3] || fold(x[1]).localeCompare(fold(y[1])),
    }[sort] || (() => 0);
    hits.sort(cmp);
    const also = [...new Set(jobKeys.flat())];
    if (also.length) out.append(occAlso(also));
    out.append(el("p", { class: "count" }, t.pg_hits.replace("{n}", n(hits.length))
      + (jobs.length ? " " + t.pg_job_active.replace("{b}", job.trim()) : "")
      + (hits.length > 300 ? " " + t.pg_hits_more : "")));
    const qk0 = keyset ? fkey(firstRaw) : "";
    const ul = el("ul", { class: "hitlist" });
    for (const [id, label, place, y0, y1, knd, cnt, tier, occ, , fks] of hits.slice(0, 300)) {
      const why = keyset ? (keyOfLabel(label, knd) === qk0 ? (fold(firstRaw) === fold(keyOfLabel(label, knd)) || fold(strip(label)).startsWith(first) ? "" : t.pg_why_variant) : t.pg_why_similar) : "";
      ul.append(el("li", {},
        link(`#/e/${id}`, label, "hit"),
        el("span", { class: "meta" }, `${place} · ${years([y0, y1])} · ${knd === "f" ? t.pg_kind_firma : t.pg_kind_person} · ${entries(cnt)}`),
        why ? el("span", { class: "pill why" }, why) : "",
        tier ? el("span", { class: "pill tier-" + (tier === "w" ? "wahrscheinlich" : "möglich") }, t.pg_authority) : "",
        occ ? el("span", { class: "occ" }, occ) : "", occPills(fks)));
    }
    out.append(ul);
  }


  // Links zu Wikidata, HLS, GND (auch für Normdaten, die über eine Wanderung mitkommen)
  const esLink = id => link(`https://elitessuisses.unil.ch/p/${id}`, `${t.es_abbr} ${id}`);
  const authLinks = (qid, hls, gnd, es = []) => [
    qid ? link(`https://www.wikidata.org/wiki/${qid}`, `Wikidata ${qid}`) : "",
    hls ? link(hlsUrl(hls), `${t.hls_abbr || "HLS"} ${hls}`) : "",
    gnd ? link(`https://d-nb.info/gnd/${gnd}`, `GND ${gnd}`) : "",
    ...(es || []).map(esLink),
  ].filter(Boolean).flatMap((x, i) => i ? [" · ", x] : [x]);
  const hlsCands = hc => (hc || []).flatMap((h, i) => [i ? ", " : "", link(`#/hls/${h}`, `${t.hls_abbr || "HLS"} ${h}`)]);

  // ── Angaben aus anderen Projekten: Wikidata (live), HLS (eigene Daten), Elites suisses/OBELIS (live) ──
  // Jeder Rahmen nennt, wie sicher die Zuordnung ist (Normdaten der Einheit, HLS-Kandidat, über eine Wanderung).
  const WD = "https://query.wikidata.org/sparql";
  const ES = "https://swiss-elites.lod4hss.cloud/wisski/endpoint/default_wisski_distillery_adapter";
  const sparql = async (endpoint, query) => {
    const r = await fetch(`${endpoint}?query=${encodeURIComponent(query)}`, { headers: { Accept: "application/sparql-results+json" } });
    if (!r.ok) throw new Error(`${r.status}`);
    return (await r.json()).results.bindings;
  };
  const val = (b, k) => b[k]?.value || "";
  const wdDate = v => {
    const m = /^(-?\d{4})-(\d\d)-(\d\d)/.exec(v || "");
    if (!m) return v || "";
    return m[2] === "01" && m[3] === "01" ? m[1] : `${+m[3]}.${+m[2]}.${m[1]}`;
  };
  const yr = v => (/^-?\d{4}/.exec(v || "") || [""])[0];
  const span = (a, b) => a || b ? ` (${yr(a)}–${yr(b)})` : "";
  const frame = (cls, title, live, certainty, ...body) => el("section", { class: `card frame ${cls}` },
    el("h3", {}, title, " ", el("span", { class: "pill frame-src" }, live ? t.fr_live : t.fr_local), " ", certainty),
    ...body);
  const certPill = c => el("span", { class: `pill cert tier-${c.tier}`, title: c.note }, `${t.fr_cert} ${t["tier_" + c.tier] || c.tier}`);
  const certLine = c => el("p", { class: "sub cert-note" }, c.note);
  const factRows = rows => el("table", { class: "facts frame-facts" }, el("tbody", {},
    ...rows.filter(([, v]) => v && (!Array.isArray(v) || v.length)).map(([k, v]) => el("tr", {}, el("td", {}, k), el("td", {}, ...(Array.isArray(v) ? v.flatMap((x, i) => [i ? el("br") : "", x]) : [v]))))));

  async function wikidataFrame(src, box) {
    const lg = `${lang},de,fr,en,it`;
    const item = src.qid ? `VALUES ?item { wd:${src.qid} }` : `?item wdt:P902 "${src.hls}" .`;
    const q = `SELECT ?item ?kind ?v ?vLabel ?start ?end WHERE { ${item}
      { ?item p:P39 ?st . ?st ps:P39 ?v . BIND("pos" AS ?kind) OPTIONAL { ?st pq:P580 ?start } OPTIONAL { ?st pq:P582 ?end } }
      UNION { ?item wdt:P106 ?v . BIND("occ" AS ?kind) } UNION { ?item wdt:P69 ?v . BIND("edu" AS ?kind) }
      UNION { ?item wdt:P463 ?v . BIND("mem" AS ?kind) } UNION { ?item wdt:P102 ?v . BIND("party" AS ?kind) }
      UNION { ?item wdt:P19 ?v . BIND("bp" AS ?kind) } UNION { ?item wdt:P20 ?v . BIND("dp" AS ?kind) }
      UNION { ?item wdt:P569 ?v . BIND("b" AS ?kind) } UNION { ?item wdt:P570 ?v . BIND("d" AS ?kind) }
      UNION { ?item wdt:P902 ?v . BIND("hls" AS ?kind) } UNION { ?item wdt:P227 ?v . BIND("gnd" AS ?kind) }
      UNION { ?item schema:description ?v . FILTER(LANG(?v) IN ("${lang}", "de", "fr", "en")) BIND("desc" AS ?kind) }
      UNION { ?item rdfs:label ?v . FILTER(LANG(?v) IN ("${lang}", "de", "fr", "en")) BIND("label" AS ?kind) }
      SERVICE wikibase:label { bd:serviceParam wikibase:language "${lg}". } }`;
    try {
      const rows = await sparql(WD, q);
      if (!rows.length) { box.replaceChildren(frame("wd", "Wikidata", true, certPill(src), el("p", { class: "muted" }, t.fr_none))); return {}; }
      const qid = val(rows[0], "item").split("/").pop();
      const by = k => rows.filter(r => val(r, "kind") === k);
      const pick = k => { const xs = by(k); return (xs.find(r => r.v["xml:lang"] === lang) || xs.find(r => r.v["xml:lang"] === "de") || xs[0]); };
      const uniq = xs => [...new Set(xs)];
      const labels = k => uniq(by(k).map(r => val(r, "vLabel")).filter(x => x && !/^Q\d+$/.test(x)));
      const pos = uniq(by("pos").map(r => `${val(r, "vLabel")}${span(val(r, "start"), val(r, "end"))}`))
        .sort((x, y) => (yr(x.split("(")[1]) || 0) - (yr(y.split("(")[1]) || 0));
      const hls = by("hls").map(r => val(r, "v"))[0] || "", gnd = by("gnd").map(r => val(r, "v"))[0] || "";
      box.replaceChildren(frame("wd", "Wikidata", true, certPill(src),
        el("p", {}, el("b", {}, pick("label") ? val(pick("label"), "v") : qid), pick("desc") ? ` — ${val(pick("desc"), "v")}` : ""),
        factRows([
          [t.fr_born, [wdDate(val(by("b")[0] || {}, "v")), labels("bp").join(", ")].filter(Boolean).join(", ")],
          [t.fr_died, [wdDate(val(by("d")[0] || {}, "v")), labels("dp").join(", ")].filter(Boolean).join(", ")],
          [t.fr_occ, labels("occ").join(", ")],
          [t.fr_pos, pos.slice(0, 15)],
          [t.fr_edu, labels("edu").join(", ")],
          [t.fr_mem, [...labels("mem"), ...labels("party")].join(", ")],
        ]),
        el("p", { class: "links" }, ...authLinks(qid, hls, gnd)),
        certLine(src), el("p", { class: "sub" }, t.fr_wd_note)));
      return { qid, hls };
    } catch (err) {
      box.replaceChildren(frame("wd", "Wikidata", true, certPill(src), el("p", { class: "muted" }, t.fr_error),
        src.qid ? el("p", { class: "links" }, link(`https://www.wikidata.org/wiki/${src.qid}`, `Wikidata ${src.qid}`)) : ""));
      return { qid: src.qid };
    }
  }

  async function hlsFrame(src, hid, box) {
    let p = null;
    try { p = (await get(`data/hls/${fnv(hid, 0x3f)}.json.gz`))[hid]; } catch { /* nicht in unseren HLS-Daten */ }
    box.replaceChildren(frame("hls", t.fr_hls_h, false, certPill(src),
      p ? el("p", {}, el("b", {}, p.n), ` (${life(p.b, p.d)})`) : "",
      p ? factRows([[t.fr_places, p.p.map(([g, a, z]) => `${g} ${a === z ? a : `${a}–${z}`}`)]]) : el("p", { class: "muted" }, t.fr_hls_none),
      el("p", { class: "links" }, link(hlsUrl(hid), `${t.hls_abbr || "HLS"} ${hid}`), p ? [" · ", link(`#/hls/${hid}`, t.fr_hls_check)] : ""),
      certLine(src), el("p", { class: "sub" }, t.fr_hls_note)));
  }

  async function elitesFrame(src, qid, box, esId = "") {
    const q = `PREFIX owl: <http://www.w3.org/2002/07/owl#> PREFIX sdh-short: <https://sdhss.org/ontology/shortcuts/>
      PREFIX sdh-slc: <https://sdhss.org/ontology/social-life-core/>
      SELECT ?s ?name ?b ?d ?gender ?group ?onb ?role ?type ?start ?end WHERE {
        ${esId ? `VALUES ?s { <https://elites-suisses.lod4hss.org/resource/p${esId}> }` : `?s owl:sameAs <http://www.wikidata.org/entity/${qid}> .`}
        ?s sdh-short:P9 ?name .
        OPTIONAL { ?s sdh-short:P2 ?b } OPTIONAL { ?s sdh-short:P13 ?d } OPTIONAL { ?s sdh-slc:P23/sdh-short:P9 ?gender }
        OPTIONAL { ?m sdh-slc:P1 ?s ; a sdh-slc:C5 .
          OPTIONAL { ?m sdh-slc:P2/sdh-short:P9 ?group } OPTIONAL { ?m sdh-slc:P81/sdh-short:P9 ?onb }
          OPTIONAL { ?m sdh-slc:P63/sdh-short:P9 ?role } OPTIONAL { ?m sdh-slc:P3/sdh-short:P9 ?type }
          OPTIONAL { ?m sdh-short:P4 ?start } OPTIONAL { ?m sdh-short:P7 ?end } } }`;
    const title = "Elites suisses (OBELIS)";
    try {
      const rows = await sparql(ES, q);
      if (!rows.length) { box.replaceChildren(frame("es", title, true, certPill(src), el("p", { class: "muted" }, t.fr_es_none))); return; }
      const id = val(rows[0], "s").split("/p").pop();
      const mem = [...new Set(rows.filter(r => val(r, "group") || val(r, "role")).map(r =>
        [val(r, "role"), val(r, "group"), val(r, "onb") ? `(${val(r, "onb")})` : "", val(r, "type") ? `· ${val(r, "type")}` : ""].filter(Boolean).join(" ")
        + span(val(r, "start"), val(r, "end"))))].sort((x, y) => (yr(x.split("(").pop()) || 0) - (yr(y.split("(").pop()) || 0));
      box.replaceChildren(frame("es", title, true, certPill(src),
        el("p", {}, el("b", {}, val(rows[0], "name")), ` (${life(val(rows[0], "b"), val(rows[0], "d"))})`),
        factRows([[t.fr_es_mem, mem]]),
        el("p", { class: "links" }, esLink(id)),
        certLine({ ...src, note: esId ? src.note : `${src.note} ${t.fr_es_via}` }), el("p", { class: "sub" }, t.fr_es_note, " ",
          link("https://github.com/thodel/vernetzte-schweiz/blob/main/docs/elites_suisses.md", t.fr_doc))));
      return id;
    } catch {
      box.replaceChildren(frame("es", title, true, certPill(src), el("p", { class: "muted" }, t.fr_error)));
    }
  }

  // Quellen der Zuordnung einer Einheit, sicherste zuerst
  const frameSources = e => {
    const out = [];
    if (e.au) out.push({ qid: e.au.qid, hls: e.au.hls_id, tier: e.au.tier,
      note: t.fr_cert_direct.replace("{t}", t["tier_" + e.au.tier] || e.au.tier).replace("{e}", e.au.evidence || "") });
    for (const [hid, , , , why] of e.hk || []) if (!out.some(s => s.hls === hid))
      out.push({ hls: hid, tier: "wahrscheinlich", note: t.fr_cert_hls.replace("{w}", why) });
    // Elites suisses über Name und Lebensjahre (ohne Wikidata), nur «wahrscheinlich» und «möglich»
    for (const [esId, name, b, d, tier, why, qid] of e.esc || []) if (!(e.au?.es || []).includes(esId))
      out.push({ es: esId, qid: qid && !out.some(s => s.qid === qid) ? qid : "", tier,
        note: t.fr_cert_esname.replace("{n}", `${name} (${b}–${d})`).replace("{t}", t["tier_" + tier] || tier)
          .replace("{w}", why.split("+").map(x => t["es_why_" + x.replace(":", "_")] || x).join(", ")) });
    for (const m of e.mv || []) if (m.au && !out.some(s => s.qid === m.au.qid))
      out.push({ qid: m.au.qid, hls: m.au.hls_id, tier: "möglich",
        note: t.fr_cert_mv.replace("{g}", `${m.m} ${m.y}`).replace("{s}", t[`mw_tier_${["stark", "mittel", "schwach"].indexOf(m.t)}`]).replace("{t}", t["tier_" + m.au.auth_tier] || m.au.auth_tier) });
    return out;
  };

  function personFrames(e) {
    const srcs = frameSources(e);
    if (!srcs.length) return "";
    const sec = el("section", { class: "frames" }, el("h2", {}, t.fr_h), el("p", { class: "intro" }, t.fr_p));
    // Gruppen nacheinander: führen zwei Quellen zur selben Person (gleiche Wikidata- oder
    // Elites-Nummer), bleibt nur die erste, sicherste Gruppe stehen
    const shownQ = new Set(), shownEs = new Set();
    const groups = srcs.map(src => {
      const wd = el("div", { class: "frame-slot" }, el("p", { class: "muted" }, t.fr_loading.replace("{p}", "Wikidata")));
      const hl = el("div", { class: "frame-slot" });
      const es = el("div", { class: "frame-slot" }, el("p", { class: "muted" }, t.fr_loading.replace("{p}", "Elites suisses")));
      const g = el("div", { class: "frame-group" }, wd, hl, es);
      sec.append(g);
      return { src, g, wd, hl, es };
    });
    (async () => {
      for (const { src, g, wd, hl, es } of groups) {
        if ((src.qid && shownQ.has(src.qid)) || (src.es && shownEs.has(src.es))) { g.remove(); continue; }
        const got = src.qid || src.hls ? await wikidataFrame(src, wd) : (wd.remove(), {});
        const qid = src.qid || got.qid;
        if (qid && shownQ.has(qid)) { g.remove(); continue; }
        if (qid) shownQ.add(qid);
        const hid = src.hls || got.hls;
        if (hid) hlsFrame(src, hid, hl); else hl.remove();
        if (src.es || qid) {
          const esId = await elitesFrame(src, qid, es, src.es || "");
          if (esId) shownEs.add(esId);
        } else es.replaceChildren(frame("es", "Elites suisses (OBELIS)", true, certPill(src), el("p", { class: "muted" }, t.fr_es_noqid)));
      }
    })();
    return sec;
  }

  async function entity([id]) {
    let shard;
    try { shard = await get(`data/e/${id.slice(1, 3)}.json.gz`); } catch { shard = {}; }
    const e = shard[id];
    if (!e) { view.replaceChildren(el("h1", {}, t.pg_not_found)); return; }
    document.title = `${e.n} · Vernetzte Schweiz`;
    const head = el("header", { class: "ent-head" },
      el("p", { class: "kicker" }, e.k === "firma" ? t.pg_kind_firma : t.pg_kind_person),
      el("h1", {}, e.n),
      el("p", { class: "lead" }, link(placeHref(e.m), e.m), e.c ? ` (${e.c})` : "", ` · ${years(e.y)}`,
        e.ph ? ` · ${t.pg_phone} ${e.ph}` : ""));
    const parts = [head];
    if (e.au) {
      const a = e.au;
      const ids = authLinks(a.qid, a.hls_id, a.gnd, a.es);
      parts.push(el("section", { class: "card auth" },
        el("h2", {}, t.pg_auth_h, " ", tierBadge(a.tier)),
        el("p", {}, el("b", {}, a.label || a.qid), a.birth ? ` (${a.birth.slice(0, 4)}–${(a.death || "").slice(0, 4)})` : ""),
        el("p", {}, ...ids),
        el("p", { class: "sub" }, `${a.source === "stadt" ? t.pg_auth_city : t.pg_auth_ptt} ${t.pg_auth_evidence} ${a.evidence}`),
        a.hls_check && a.hls_check !== "ungeprüft" ? el("p", { class: "sub" }, `${t.pg_auth_check} ${a.hls_check}`) : "",
        el("p", { class: "sub note" }, t.pg_auth_note)));
    }
    if (e.hk) {
      parts.push(el("section", { class: "card hl-hint" },
        el("h2", {}, t.hl_hint_h, " ", hlBadge("wahrscheinlich")),
        ...e.hk.map(([hid, name, b, d, why]) => el("p", {}, el("b", {}, name), ` (${life(b, d)}) · `,
          link(`#/hls/${hid}`, t.hl_hint_check), " · ", link(hlsUrl(hid), `${t.hls_abbr || "HLS"} ${hid}`),
          el("span", { class: "muted" }, ` — ${why.split(" ").map(x => x.split("+").map(y => t["hl_why_" + y] || y).join(" + ")).join("; ")}`))),
        el("p", { class: "sub note" }, t.hl_hint_note)));
    }
    if (e.mv) {
      // M10: dieselbe Person vermutlich an einem anderen Ort; Normdaten der anderen Seite mitgenommen
      parts.push(el("section", { class: "card mv" },
        el("h2", {}, t.mv_h),
        ...e.mv.map(m => el("div", { class: "mv-row" },
          el("p", {}, t[m.d === "nach" ? "mv_to" : "mv_from"], " ", link(`#/e/${m.e}`, `${m.m} ${m.y}`), " ",
            el("span", { class: `pill mw-tier-${["stark", "mittel", "schwach"].indexOf(m.t)}` }, t[`mw_tier_${["stark", "mittel", "schwach"].indexOf(m.t)}`])),
          m.au ? el("p", {}, el("b", {}, m.au.label || m.au.qid), " · ", ...authLinks(m.au.qid, m.au.hls_id, m.au.gnd, m.au.es),
            " ", tierBadge(m.au.auth_tier),
            el("span", { class: "muted" }, ` — ${m.au.auth_side === "beide" ? t.mv_auth_both : (m.au.auth_side === (m.d === "nach" ? "von" : "nach") ? t.mv_auth_here : t.mv_auth_there)}`)) : "",
          m.ck ? el("p", { class: "sub" }, t.mv_checked, m.rk ? " " + t.mv_return : "") : "",
          m.hc && m.hc.length ? el("p", { class: "sub" }, t.mv_hls_cand, " ", ...hlsCands(m.hc)) : "")),
        el("p", { class: "sub note" }, e.mv.every(m => m.ck) ? "" : t.mv_note + " ", link("#/wanderungen", t.mv_link))));
    }
    if (e.zw) {
      // M10b: Zivilstand (Versuch) — dieselbe Frau früher/später unter anderem Namen, oder ihr Mann
      parts.push(el("section", { class: "card zw" }, el("h2", {}, t.zw_h),
        ...e.zw.map(z => el("p", {}, t[`zw_${z.typ.replace("→", "_").replace("?", "")}_${z.d}`] || z.typ, " ",
          z.e[0] ? link(`#/e/${z.e[0]}`, z.n) : el("b", {}, z.n), ` · ${z.m} ${z.y} `, tierBadge(z.t),
          z.typ.startsWith("ledig") ? el("span", { class: "muted" }, ` — ${t.zw_unverified}`) : "",
          el("span", { class: "muted" }, ` (${z.b.split("+").map(x => t["zw_ev_" + x.replace(/[:.]/g, "_")] || x).join(", ")})`))),
        el("p", { class: "sub note" }, t.zw_note, " ", link("https://github.com/thodel/vernetzte-schweiz/blob/main/docs/frauen_wege.md", t.mw_doc))));
    }
    if (e.eos) {
      // Historisches Grundbuch Basel (EOS, ca. 1400–1700): dasselbe Haus, nicht dieselbe Person
      const EOS = "https://thodel.github.io/eos_persons/";
      const surname = (e.n || "").split(",")[0].split("-")[0].trim();
      parts.push(el("section", { class: "card eos" }, el("h2", {}, t.eos_h),
        ...e.eos.map(([dos, addr, yrs, np, tier, how, fam, vy, vaddr]) => el("p", {},
          link(`${EOS}map.html?dossier=${encodeURIComponent(dos)}`, addr), ` · ${t.eos_years.replace("{y}", yrs)} · `,
          t.eos_persons.replace("{n}", n(np)), " ", tierBadge(tier),
          el("span", { class: "muted" }, ` — ${t["eos_how_" + how.replace("+", "_")] || how} (${vaddr}, ${vy})`),
          fam ? el("span", { class: "pill fam" }, " ", link(`${EOS}index.html?q=${encodeURIComponent(surname)}`, t.eos_family)) : "")),
        el("p", { class: "sub note" }, t.eos_note, " ", link("https://github.com/thodel/vernetzte-schweiz/blob/main/docs/eos.md", t.mw_doc))));
    }
    if (e.kb) {
      // Kirchenbücher (Staatsarchive Bern und Luzern): vermutlich dieselbe Person, mit Beleg
      const KB = { trub: ["trub", "Trub"], kallnach: ["kallnach", "Kallnach"], luthern: ["luzern", "Luthern"] };
      parts.push(el("section", { class: "card kb" }, el("h2", {}, t.kb_h),
        ...e.kb.map(([id, name, partner, year, tier, how, par]) => el("p", {},
          link(`https://thodel.github.io/${KB[par][0]}-kirchenbuecher-data/#/person/${encodeURIComponent(id)}`, name), ` · ${KB[par][1]}`,
          partner && year ? ` · ${t.kb_married.replace("{p}", partner).replace("{y}", year)}` : "", " ", tierBadge(tier),
          el("span", { class: "muted" }, ` — ${how}`))),
        el("p", { class: "sub note" }, t.kb_note, " ", link("https://github.com/thodel/vernetzte-schweiz/blob/main/docs/kirchenbuecher.md", t.mw_doc))));
    }
    parts.push(personFrames(e));
    parts.push(timeline(e.r));
    // gleiche Zeile im selben Jahr (mehrere Ausgaben, Haupt- und Nachtrag) nur einmal, mit allen Fundstellen
    const rows = new Map();
    for (const r of e.r) {
      const k = [r.y, r.s, r.t, r.a, r.ph].join("\u0001");
      if (!rows.has(k)) rows.set(k, { ...r, cites: [] });
      rows.get(k).cites.push(r);
    }
    const tbody = el("tbody");
    for (const r of rows.values()) {
      tbody.append(el("tr", {},
        el("td", { class: "yr" }, String(r.y)),
        el("td", {}, srcBadge(r.s)),
        el("td", {}, r.t),
        el("td", {}, r.ak ? link(`#/a/${encodeURIComponent(r.ak)}`, r.a) : (r.a || "")),
        el("td", { class: "ph" }, r.ph || ""),
        el("td", { class: "cite" }, ...r.cites.flatMap((c, i) => [i ? el("br") : "", c.u ? link(c.u, c.c) : c.c]))));
    }
    parts.push(el("h2", {}, t.pg_entries_h.replace("{n}", n(e.r.length))),
      rows.size < e.r.length ? el("p", { class: "intro" }, t.pg_entries_merged.replace("{n}", n(rows.size))) : "",
      el("div", { class: "grid-scroll" }, el("table", { class: "entries" },
        el("thead", {}, el("tr", {}, ...[t.pg_col_year, t.pg_col_src, t.pg_col_text, t.pg_col_addr, t.pg_col_phone, t.pg_col_cite].map(h => el("th", {}, h)))),
        tbody)));
    if (e.mb) {
      parts.push(el("h2", {}, t.pg_maybe_h), el("p", { class: "intro" }, t.pg_maybe_p),
        el("ul", { class: "maybe" }, ...e.mb.map(m => el("li", {}, el("b", {}, String(m.y)), " ", tierBadge(m.tier), " ", m.t))));
    }
    const box = el("div", { class: "map" });
    parts.push(el("h2", {}, t.pg_map_h), box, el("p", { class: "sub note" }, t.pg_map_note));
    view.replaceChildren(...parts);
    const idx = await placeIndex();
    const p = idx.get(e.m);
    const g = p ? (await get(`data/g/${fnv(e.m, 0x3f)}.json.gz`))[e.m] : null;
    map(box, g && g.geo, e.m);
  }

  function timeline(rs) {
    const y0 = 1860, y1 = 1914, w = 100 / (y1 - y0 + 1);
    const bar = el("div", { class: "tl", role: "img", "aria-label": t.pg_timeline_label });
    const seen = new Set();
    for (const r of rs) {
      const k = `${r.y}-${r.s}`;
      if (seen.has(k)) continue;
      seen.add(k);
      bar.append(el("span", { class: `tl-dot src-${r.s}`, style: `left:${(r.y - y0) * w}%;width:${w}%`, title: `${r.y} · ${r.s === "ptt" ? t.pg_src_ptt : t.pg_src_ab}` }));
    }
    const ticks = el("div", { class: "tl-ticks" }, ...[1860, 1870, 1880, 1890, 1900, 1910].map(y => el("span", { style: `left:${(y - y0) * w}%` }, String(y))));
    return el("section", { class: "tl-box" }, el("h2", {}, t.pg_timeline_h), bar, ticks,
      el("ul", { class: "legend" }, el("li", {}, el("span", { class: "sw src-ptt" }), t.pg_src_ptt), el("li", {}, el("span", { class: "sw src-ab" }), t.pg_src_ab)));
  }

  async function address([key]) {
    let shard;
    try { shard = await get(`data/a/${fnv(key)}.json.gz`); } catch { shard = {}; }
    const a = shard[key];
    if (!a) { view.replaceChildren(el("h1", {}, t.pg_not_found)); return; }
    document.title = `${a.n}, ${a.m} · Vernetzte Schweiz`;
    const tbody = el("tbody");
    for (const r of a.r) {
      tbody.append(el("tr", {}, el("td", { class: "yr" }, String(r.y)), el("td", {}, srcBadge(r.s)), el("td", {}, link(`#/e/${r.e}`, r.t))));
    }
    view.replaceChildren(
      el("p", { class: "kicker" }, t.pg_address),
      el("h1", {}, a.n),
      el("p", { class: "lead" }, link(placeHref(a.m), a.m), ` · ${entries(a.r.length)}`),
      el("p", { class: "intro" }, t.pg_address_p),
      el("div", { class: "grid-scroll" }, el("table", { class: "entries" },
        el("thead", {}, el("tr", {}, el("th", {}, t.pg_col_year), el("th", {}, t.pg_col_src), el("th", {}, t.pg_col_text))), tbody)));
  }

  async function place([name]) {
    const idx = await placeIndex();
    const p = idx.get(name);
    if (!p) { view.replaceChildren(el("h1", {}, t.pg_not_found)); return; }
    const g = (await get(`data/g/${fnv(name, 0x3f)}.json.gz`))[name];
    document.title = `${g.n} · Vernetzte Schweiz`;
    const ys = Object.entries(g.years).map(([y, c]) => [+y, c]);
    const max = Math.max(1, ...ys.map(x => x[1]));
    const chart = el("div", { class: "bars", role: "img", "aria-label": t.pg_place_years },
      ...ys.map(([y, c]) => el("div", { class: "bar", title: `${y}: ${n(c)}` },
        el("span", { class: "fill", style: `height:${Math.max(2, (c / max) * 100)}%` }),
        y % 5 === 0 || y === ys[0][0] || y === ys[ys.length - 1][0] ? el("span", { class: "lbl" }, String(y)) : "")));
    const top = el("ol", { class: "top" }, ...g.top.map(([s, c]) =>
      el("li", {}, link(`#/suche?q=${encodeURIComponent(s)}&m=${encodeURIComponent(g.n)}`, s), ` ${t.pg_top_count.replace("{n}", n(c))}`)));
    const box = el("div", { class: "map" });
    view.replaceChildren(
      el("p", { class: "kicker" }, t.pg_place),
      el("h1", {}, g.n),
      el("p", { class: "lead" }, [g.c, g.bfs ? `BFS ${g.bfs}` : "", t.pg_place_entities.replace("{p}", n(g.ent.person || 0)).replace("{f}", n(g.ent.firma || 0))].filter(Boolean).join(" · ")),
      el("h2", {}, t.pg_place_years), el("p", { class: "intro" }, t.pg_place_years_p), ys.length ? chart : el("p", { class: "muted" }, "–"),
      el("h2", {}, t.pg_place_top), el("p", { class: "intro" }, t.pg_place_top_p), top,
      el("p", {}, link(`#/suche?m=${encodeURIComponent(g.n)}`, t.pg_place_search)),
      el("h2", {}, t.pg_map_h), box);
    map(box, g.geo, g.n);
  }

  async function placeList(params) {
    const idx = await placeIndex();
    const q = params.get("q") || "";
    const input = el("input", { type: "search", value: q, placeholder: t.pg_places_ph, "aria-label": t.pg_places_ph, class: "q" });
    const list = el("ul", { class: "hitlist cols" });
    const render = () => {
      const f = fold(input.value);
      const rows = [...idx.entries()].filter(([name]) => !f || fold(name).includes(f)).sort((a, b) => b[1].total - a[1].total);
      list.replaceChildren(...rows.slice(0, 400).map(([name, p]) =>
        el("li", {}, link(placeHref(name), name), el("span", { class: "meta" }, ` ${p.canton} · ${n(p.total)}`))));
    };
    input.addEventListener("input", render);
    view.replaceChildren(el("h1", {}, t.pg_places_h), el("p", { class: "intro" }, t.pg_places_p),
      el("div", { class: "searchbar" }, input), list);
    render();
  }

  function caveats() {
    view.replaceChildren(el("h1", {}, t.pg_caveats_h),
      ...t.pg_caveats.map(([h, p]) => el("section", { class: "caveat" }, el("h2", {}, h), el("p", {}, p))));
  }


  // ── Karten (M6) ──────────────────────────────────────────────────────────
  const CH = [[45.78, 5.9], [47.86, 10.55]];
  let mapsData;
  const maps = async () => mapsData ??= await get("data/maps.json.gz");
  let heatLoaded;
  const loadHeat = async () => {
    const L = await loadLeaflet();
    heatLoaded ??= new Promise((res, rej) => {
      const s = el("script", { src: "https://cdnjs.cloudflare.com/ajax/libs/leaflet.heat/0.2.0/leaflet-heat.js" });
      s.onload = () => res(L); s.onerror = rej;
      document.head.append(s);
    });
    return heatLoaded;
  };
  const chMap = async box => {
    const L = await loadHeat();
    const m = L.map(box, { scrollWheelZoom: false, zoomSnap: 0.25 }).fitBounds(CH);
    liveMaps.push(m);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 16, attribution: "© OpenStreetMap" }).addTo(m);
    return [L, m];
  };
  // Kreise nach Anzahl (Fläche ∝ Anzahl)
  const circles = (L, counts, places, color, label) => L.layerGroup([...counts].map(([p, c]) => {
    const [name, , lat, lon] = places[p];
    return L.circleMarker([lat, lon], { radius: Math.max(3, Math.sqrt(c) * 1.6), color, weight: 1, fillOpacity: 0.45 })
      .bindTooltip(`${name}: ${label(c)}`);
  }));
  const heat = (L, counts, places) => {
    const vals = [...counts.values()].sort((a, b) => a - b);
    const max = vals.length ? vals[Math.floor(vals.length * 0.97)] || vals[vals.length - 1] : 1;
    return L.heatLayer([...counts].map(([p, c]) => [places[p][2], places[p][3], c]), { radius: 22, blur: 18, maxZoom: 11, max: Math.max(1, max) });
  };
  const select = (opts, value, label) => el("label", { class: "ctl" }, el("span", {}, label),
    el("select", {}, ...opts.map(([v, txt]) => { const o = el("option", { value: v }, txt); if (String(v) === String(value)) o.selected = true; return o; })));
  const yearBars = (counts, y0, y1, current, onPick, range) => {
    const max = Math.max(1, ...counts);
    return el("div", { class: "bars small", role: "img", "aria-label": t.mp_bars_label },
      ...counts.map((c, i) => {
        const y = y0 + i;
        const on = y === current || (range && y >= range[0] && y <= range[1]);
        const b = el("div", { class: "bar" + (on ? " on" : ""), title: `${y}: ${n(c)}` },
          el("span", { class: "fill", style: `height:${Math.max(c ? 2 : 0, (c / max) * 100)}%` }),
          y % 5 === 0 || y === y0 || y === y1 ? el("span", { class: "lbl" }, String(y)) : "");
        if (onPick) b.addEventListener("click", () => onPick(y));
        return b;
      }));
  };

  // Übersicht unten auf der Berufssuche: die häufigsten Berufe der feinen Liste (berufe.json `n` = Einheiten je Beruf),
  // in der Sprache der Seite; ein Klick sucht den Beruf mit Übersetzungen (u=1)
  // Suchwort für einen Beruf: ein Wort seiner Bezeichnungen, das in der Liste nur diesen Beruf meint («Privat, Rentier»
  // → «Rentier»; «Privat» fände auch Privatlehrer); sonst das erste Wort der Bezeichnung in der Sprache der Seite
  const occWord = (B, k) => {
    const r = B.byKey.get(k), own = occLabel(k);
    const words = [own, ...[2, 3, 4, 5].map(c => r[c])].flatMap(x => (x || "").split(/[,\s/()]+/)).filter(w => w.length >= 4);
    return words.find(w => { const v = B.v[fold(w)]; return v && v.length === 1 && v[0] === k; }) || own.split(/[,\s]+/)[0];
  };
  // Verlauf der Berufe: Anteil an allen Personen und Firmen eines Jahres (berufe.json `t`), Berufe per Klick ein- und aus-
  // blenden. Farben werden beim Einblenden vergeben und bleiben beim Beruf, solange er gezeigt wird (höchstens 10).
  const occTimeline = (B, keys) => {
    const T = B.t, chart = el("div", { class: "chart" }), legend = el("div", { class: "chips" });
    const color = new Map();
    keys.slice(0, 5).forEach((k, i) => color.set(k, LINE_COLORS[i]));
    const draw = () => {
      const series = keys.filter(k => color.has(k) && T.k[k]).map(k => ({
        name: occLabel(k), color: color.get(k), key: k,
        pts: T.k[k].map((c, i) => [T.y0 + i, T.all[i] >= MIN_YEAR ? c / T.all[i] : 0]).filter(p => T.all[p[0] - T.y0] >= MIN_YEAR) }));
      const first = T.all.findIndex(c => c >= MIN_YEAR);
      lineChart(chart, series, { share: true, x0: T.y0 + Math.max(0, first), x1: T.y0 + T.all.length - 1, label: t.pg_occ_time_h,
        fmt: v => `${(v * 100).toLocaleString(lang, { maximumFractionDigits: 1 })} %`,
        href: (sr, pt) => `#/suche?b=${encodeURIComponent(occWord(B, sr.key))}&a=${pt[0]}&z=${pt[0]}&u=1` });
      legend.replaceChildren(...keys.map(k => {
        const on = color.has(k);
        const a = el("a", { href: "#", class: "chip" + (on ? " on" : ""), "aria-pressed": on ? "true" : "false",
          style: on ? `--chip:${color.get(k)}` : "", title: on ? t.pg_occ_time_off : t.pg_occ_time_on }, el("span", { class: "sw" }), occLabel(k));
        a.addEventListener("click", e => {
          e.preventDefault();
          if (color.has(k)) color.delete(k);
          else {
            const free = LINE_COLORS.find(c => ![...color.values()].includes(c));
            if (!free) { a.title = t.pg_occ_time_max; return; }
            color.set(k, free);
          }
          draw();
        });
        return a;
      }));
    };
    requestAnimationFrame(draw);                   // erst zeichnen, wenn der Behälter eine Breite hat
    return [el("h2", {}, t.pg_occ_time_h), el("p", { class: "sub" }, t.pg_occ_time_p), chart, legend];
  };
  const MIN_YEAR = 20000;                          // dünn belegte Jahre (vor 1875 je nach Stadt 6 000–20 000) lassen den Anteil springen

  const occOverview = () => {
    const box = el("section", { class: "occ-overview" });
    occList().then(B => {
      if (!B.n) return;
      const rows = Object.entries(B.n).filter(([k]) => B.byKey.has(k) && occLabel(k)).sort((x, y) => y[1] - x[1]).slice(0, 40);
      if (!rows.length) return;
      box.append(el("h2", {}, t.pg_occ_top_h), el("p", { class: "sub" }, t.pg_occ_top_p),
        hbars(rows.map(([k, c]) => [occLabel(k), c, "", `#/suche?b=${encodeURIComponent(occWord(B, k))}&u=1`])));
      box.querySelectorAll("a.hbar").forEach(a => { a.title = t.pg_occ_top_click; });
      if (B.t) box.append(...occTimeline(B, rows.map(([k]) => k)));
    }).catch(() => {});
    return box;
  };

  async function occSearch(params) {
    const b = params.get("b") || "", m = params.get("m") || "", src = params.get("s") || "", nm = params.get("q") || "";
    const tr = params.get("u") === "1";
    const trIn = trBox(tr);
    const a0 = +(params.get("a") || 1860), a1 = +(params.get("z") || 1914);
    const srcSel = srcSelect(src);
    const input = el("input", { type: "search", value: b, placeholder: t.pg_occ_ph, "aria-label": t.pg_occ_ph, class: "q" });
    const muni = el("input", { type: "search", value: m, placeholder: t.pg_search_place, "aria-label": t.pg_search_place, class: "q q-place" });
    const nameIn = el("input", { type: "search", value: nm, placeholder: t.pg_name_ph, "aria-label": t.pg_name_ph, class: "q q-job" });
    const D = await maps();
    let range = [a0, a1];
    const go = () => location.replace(`#/suche?b=${encodeURIComponent(input.value)}&m=${encodeURIComponent(muni.value)}&a=${range[0]}&z=${range[1]}&s=${srcSel.querySelector("select").value}`
      + (nameIn.value ? `&q=${encodeURIComponent(nameIn.value)}` : "") + (trIn.checked ? "&u=1" : ""));
    const perSel = rangeSlider(1860, 1914, a0, a1, (x, y) => { range = [x, y]; go(); });
    let timer;
    const onInput = () => { clearTimeout(timer); timer = setTimeout(go, 350); };
    input.addEventListener("input", onInput);
    muni.addEventListener("input", onInput);
    nameIn.addEventListener("input", onInput);
    srcSel.querySelector("select").addEventListener("change", go);
    trIn.addEventListener("change", go);
    muni.addEventListener("focus", () => { focusPlace = true; });
    nameIn.addEventListener("focus", () => { focusPlace = "job"; });
    input.addEventListener("focus", () => { focusPlace = false; });
    const out = el("div", { class: "results" });
    view.replaceChildren(el("h1", {}, t.pg_search_h), searchTabs("beruf"), el("p", { class: "intro" }, t.pg_occ_p, " ",
        link("https://github.com/thodel/vernetzte-schweiz/blob/main/docs/berufssuche.md", t.pg_occ_doc)),
      el("div", { class: "searchbar" }, input, muni, perSel, srcSel),
      el("label", { class: "check fuzzy" }, trIn, " ", el("b", {}, t.pg_tr), " ", el("span", { class: "muted" }, t.pg_tr_hint)),
      el("details", { class: "filters", ...(nm ? { open: "" } : {}) }, el("summary", {}, t.pg_more_filters_occ),
        el("div", { class: "controls" }, el("label", { class: "ctl wide" }, el("span", {}, t.pg_name), nameIn))), out,
      occOverview());
    const f = focusPlace === "job" ? nameIn : focusPlace ? muni : input;
    f.focus(); f.setSelectionRange(f.value.length, f.value.length);
    const toks = b.split(/[\s,;]+/).map(fold).filter(w => w.length >= 3);
    if (!toks.length) { out.append(el("p", { class: "muted" }, t.pg_occ_hint)); return; }
    let shard;
    try { shard = await get(`data/ow/${toks[0].slice(0, 1)}.json.gz`); } catch { shard = { w: {}, e: {} }; }
    const ids = new Set();
    for (const [w, list] of Object.entries(shard.w)) if (w.startsWith(toks[0])) list.forEach(id => ids.add(id));
    // übersetzte Berufe mitsuchen: alle Einheiten der erkannten Berufe (data/fk/<Schlüssel>.json.gz)
    const rowOf = new Map(Object.entries(shard.e));
    await occList();
    const keys = tr ? occKeysOf(toks[0]) : [];
    for (const k of keys) {
      let part = {};
      try { part = await get(`data/fk/${fold(k)}.json.gz`); } catch { /* fehlt */ }
      for (const [id, row] of Object.entries(part)) { ids.add(id); rowOf.set(id, row); }
    }
    const mf = fold(m);
    // Name (Weitere Filter): jedes Wort im Namen der Einheit (Familienname, Vorname)
    const names = nm.split(/[\s,]+/).map(fold).filter(Boolean);
    const hits = [...ids].map(id => [id, ...rowOf.get(id)]).filter(([, label, p, y0, y1, occ, flag]) =>
      toks.slice(1).every(w => fold(occ).includes(w)) && names.every(w => fold(label).includes(w)) && (!mf || fold(D.places[p][0]).includes(mf)) && y0 <= a1 && y1 >= a0
      && srcOk(flag, src));
    hits.sort((x, y) => D.places[x[2]][0].localeCompare(D.places[y[2]][0], "de") || x[1].localeCompare(y[1], "de"));
    const byPlace = new Map();
    for (const h of hits) byPlace.set(h[2], (byPlace.get(h[2]) || 0) + 1);
    out.replaceChildren(...(keys.length ? [occAlso(keys)] : tr ? [el("p", { class: "muted" }, t.pg_tr_none)] : []),
      el("p", { class: "count" }, t.pg_occ_hits.replace("{n}", n(hits.length)).replace("{g}", n(byPlace.size))));
    if (!hits.length) return;
    const box = el("div", { class: "map tall" });
    out.append(box, el("p", { class: "sub note" }, t.pg_occ_map_note));
    const top = [...byPlace].sort((x, y) => y[1] - x[1]).slice(0, 12);
    out.append(el("p", { class: "intro" }, t.pg_occ_top, " ", ...top.flatMap(([p, c], i) => [i ? ", " : "", link(placeHref(D.places[p][0]), D.places[p][0]), ` (${n(c)})`])));
    const ul = el("ul", { class: "hitlist" });
    for (const [id, label, p, y0, y1, occ, , fks] of hits.slice(0, 300)) {
      ul.append(el("li", {}, link(`#/e/${id}`, label, "hit"), el("span", { class: "meta" }, `${D.places[p][0]} · ${years([y0, y1])}`), el("span", { class: "occ" }, occ), occPills(fks)));
    }
    out.append(el("h2", {}, t.pg_occ_list), hits.length > 300 ? el("p", { class: "muted" }, t.pg_hits_more) : "", ul);
    try {
      const [L, mp] = await chMap(box);
      circles(L, byPlace, D.places, "#9e323c", c => t.pg_occ_place_hits.replace("{n}", n(c))).addTo(mp);
    } catch { box.replaceChildren(el("p", { class: "muted" }, t.pg_map_error)); }
  }

  // Jahresbereich mit zwei Griffen: ein Jahr oder mehrere
  const rangeSlider = (min, max, a, b, onChange) => {
    const lo = el("input", { type: "range", min, max, step: 1, value: a, "aria-label": t.mp_from });
    const hi = el("input", { type: "range", min, max, step: 1, value: b, "aria-label": t.mp_to });
    const lab = el("b", { class: "yr-label" });
    const fill = el("span", { class: "rs-fill" });
    const show = () => {
      const x = Math.min(+lo.value, +hi.value), y = Math.max(+lo.value, +hi.value);
      lab.textContent = x === y ? String(x) : `${x}–${y}`;
      const w = max - min || 1;
      fill.style.left = `${(x - min) / w * 100}%`; fill.style.width = `${(y - x) / w * 100}%`;
    };
    const done = () => { const x = Math.min(+lo.value, +hi.value), y = Math.max(+lo.value, +hi.value); onChange(x, y); };
    for (const i of [lo, hi]) { i.addEventListener("input", show); i.addEventListener("change", done); }
    show();
    return el("div", { class: "ctl wide" }, el("span", {}, t.mp_years), el("div", { class: "rs" }, el("span", { class: "rs-track" }), fill, lo, hi), lab);
  };
  const srcSel = (value, withAll = true) => select([["t", t.mp_src_ptt], ...(withAll ? [["ta", t.mp_src_both]] : []), ["a", t.mp_src_ab]], value, t.pg_src_filter);
  // ist eine Einheit (Zeile aus maps.ent) im Bereich a–b in der gewählten Quelle belegt?
  const present = (e, a, b, src) => (src !== "a" && e[1] && e[1] <= b && e[2] >= a) || (src !== "t" && e[3] && e[3] <= b && e[4] >= a);
  const rowIn = (r, a, b, src, off = 0) => (src === "ta" || (src === "t" ? r[off + 2] === 0 : r[off + 2] === 1)) && r[off] <= b && r[off + 1] >= a;

  const mapTabs = v => el("nav", { class: "tabs" }, ...[["telefon", t.mp_tab_phone], ["berufe", t.mp_tab_occ], ["namen", t.mp_tab_names]].map(([k, txt]) =>
    el("a", { href: `#/karten?v=${k}`, class: v === k ? "on" : "", "aria-current": v === k ? "page" : "false" }, txt)));

  // ── Wanderungen (M10, experimentell; scripts/migration.py) ──────────────
  // moves: [von, nach, letztes Jahr alt, erstes Jahr neu, Klasse, Stufe 0–2, km, Name, Beruf alt, Beruf neu, entity alt, entity neu, beide vorliegend]
  const migTabs = v => el("nav", { class: "tabs" }, ...[["orte", "#/wanderungen", t.zz_tab_moves], ["zuzug", "#/wanderungen?v=zuzug", t.zz_tab],
    ["frauen", "#/wanderungen?v=frauen", t.mw_sub_women], ["nach1914", "#/wanderungen?v=nach1914", t.n14_tab]]
    .map(([k, href, txt]) => el("a", { href, class: v === k ? "on" : "", "aria-current": v === k ? "page" : "false" }, txt)));
  // Balken der Seitenleiste. Zeile: [Beschriftung, Zahl, Zusatz, Link, aktiv]; mit Link ist der Balken ein Filter
  // (aktiv: nochmals klicken hebt ihn auf)
  const hbars = rows => {
    const max = Math.max(1, ...rows.map(r => r[1]));
    return el("div", { class: "hbars" }, ...rows.map(([lab, c, extra, href, on]) => (href = c || on ? href : "", el(href ? "a" : "div",
      href ? { class: "hbar" + (on ? " on" : ""), href, title: on ? t.mw_click_bar_off : t.mw_click_bar, "aria-current": on ? "true" : "false" } : { class: "hbar" },
      el("span", { class: "lab", title: lab }, lab), el("span", { class: "track" }, el("span", { class: "fill", style: `width:${c / max * 100}%` })),
      el("span", { class: "num" }, n(c), extra ? el("span", { class: "muted" }, ` · ${extra}`) : "")))));
  };
  let migData;
  // ── Wege von Frauen (M10b, scripts/frauen_wege.py; data/frauen_wege.json.gz) ──
  let fwData;
  async function frauenWege(params) {
    const D = fwData ??= await get("data/frauen_wege.json.gz");
    const typ = params.get("typ") ?? "", tier = params.get("t") || "wm", muni = params.get("m") || "";
    const set = upd => {
      const p = new URLSearchParams(params);
      for (const [k, val] of Object.entries(upd)) val === "" ? p.delete(k) : p.set(k, val);
      p.set("v", "frauen");
      location.replace(`#/wanderungen?${p}`);
    };
    const typName = i => t[`fw_t_${D.types[i].replace("→", "_")}`] || D.types[i];
    const tierNames = ["wahrscheinlich", "möglich", "schwach"];
    const mf = fold(muni);
    const okTier = st => tier === "all" || (tier === "w" ? st === 0 : st <= 1);
    const okMuni = (a, b) => !mf || fold(a[1]).includes(mf) || fold(b[1]).includes(mf);
    const rows = D.pairs.filter(([ti, st, , a, b]) => (typ === "" || ti === +typ) && okTier(st) && okMuni(a, b))
      .sort((x, y) => x[0] - y[0] || x[1] - y[1]);  // Ehemann → Witwe zuerst, sicherste Stufe zuerst
    const byTyp = D.types.map((_, i) => D.pairs.filter(([ti, st, , a, b]) => ti === i && okTier(st) && okMuni(a, b)).length);
    const muniIn = el("input", { type: "search", value: muni, placeholder: t.fw_place_ph, "aria-label": t.fw_place_ph, class: "q q-place" });
    let timer;
    muniIn.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(() => set({ m: muniIn.value }), 350); });
    const ctl = el("div", { class: "controls" },
      select([["", t.fw_all], ...D.types.map((_, i) => [String(i), typName(i)])], typ, t.fw_typ),
      select([["wm", t.fw_tier_wm], ["w", t.fw_tier_w], ["all", t.fw_tier_all]], tier, t.fw_tier),
      el("label", { class: "ctl wide" }, el("span", {}, t.fw_place), muniIn));
    ctl.querySelectorAll("select").forEach((sel, i) => sel.addEventListener("change", () => set({ [["typ", "t"][i]]: sel.value })));
    const side = p => el("span", {}, p[3] ? link(`#/e/${p[3]}`, p[0]) : el("b", {}, p[0]), ` · ${p[1]} ${p[2]}`);
    const list = el("ul", { class: "hitlist fw" }, ...rows.slice(0, 300).map(([ti, st, ev, a, b]) => el("li", {},
      el("span", { class: "fw-typ" }, typName(ti)), " ", tierBadge(tierNames[st]),
      D.types[ti].startsWith("ledig") ? el("span", { class: "muted" }, ` ${t.fw_unverified}`) : "",
      el("div", { class: "fw-pair" }, side(a), " → ", side(b)),
      el("span", { class: "meta" }, ev.split("+").map(x => t["zw_ev_" + x.replace(/[:.]/g, "_")] || x).join(", ")),
      el("details", { class: "fw-text" }, el("summary", {}, t.fw_show_text), el("p", { class: "sub" }, a[4]), el("p", { class: "sub" }, b[4])))));
    view.replaceChildren(el("h1", {}, t.mw_h), migTabs("frauen"), el("p", { class: "intro" }, t.fw_p), ctl,
      el("p", { class: "count" }, t.fw_count.replace("{n}", n(rows.length)), " · ",
        ...D.types.flatMap((_, i) => [i ? " · " : "", `${typName(i)} ${n(byTyp[i])}`])),
      list, rows.length > 300 ? el("p", { class: "muted" }, t.fw_more.replace("{n}", n(rows.length - 300))) : "",
      el("p", { class: "sub note" }, t.fw_measure, " ", link("https://github.com/thodel/vernetzte-schweiz/blob/main/docs/frauen_wege.md", t.mw_doc)));
  }

  // ── Migration nach 1914 (M11, in Vorbereitung; scripts/ptt_abdeckung.py, docs/migration_1950.md) ──
  // nach1914.json: band[quelle][jahr][band] = Einträge, orte[quelle][jahr] = Orte mit ≥ 3 Einträgen, luecken: [fehlende Jahre, Übergänge]
  async function nach1914() {
    const D = await get("data/nach1914.json");
    const years = Array.from({ length: 1950 - 1911 + 1 }, (_, i) => String(1911 + i));
    const bands = ["1", "2", "2a", "2b", "2c", "3", "3a", "3b"].filter(b => years.some(y => D.band.b[y]?.[b] || D.band.vlm[y]?.[b]));
    const cell = (y, b) => {
      const x = D.band.b[y]?.[b], v = D.band.vlm[y]?.[b];
      if (!x && !v) return el("td", { class: "num muted" }, "–");
      return el("td", { class: "num" + (v ? "" : " n14-ocr") }, n(v || x));
    };
    const missing = (y, b) => !D.band.b[y]?.[b] && !D.band.vlm[y]?.[b] && years.filter(z => Math.abs(+z - +y) === 1).every(z => D.band.b[z]?.[b] || D.band.vlm[z]?.[b]);
    const table = el("div", { class: "grid-scroll" }, el("table", { class: "hl-groups n14" },
      el("thead", {}, el("tr", {}, el("th", {}, t.n14_year), ...bands.map(b => el("th", { class: "num" }, `${t.n14_band} ${b}`)),
        el("th", { class: "num" }, t.n14_places), el("th", {}, t.n14_source))),
      el("tbody", {}, ...years.map(y => el("tr", {}, el("td", {}, y),
        ...bands.map(b => missing(y, b) ? el("td", { class: "num n14-gap", title: t.n14_gap_tip }, t.n14_gap) : cell(y, b)),
        el("td", { class: "num" }, n((D.orte.vlm[y] ?? D.orte.b[y]) || 0)),
        el("td", { class: "muted" }, D.band.vlm[y] ? t.n14_src_vlm : t.n14_src_b))))));
    const total = D.luecken.reduce((s, [, c]) => s + c, 0);
    const gapRows = [[0, t.n14_g0], [1, t.n14_g1], [2, t.n14_g2]].map(([k, lab]) => {
      const c = D.luecken.filter(([g]) => k === 2 ? g >= 2 : g === k).reduce((s, [, x]) => s + x, 0);
      return [lab, c, `${(100 * c / total).toFixed(1)} %`];
    });
    // Umzüge 1938–1950 (scripts/ptt_migration_b.py vlm): belegte Wechsel, eine Untergrenze
    const M = D.migration;
    const pct = x => `${x} %`;
    const fill = (s, map) => Object.entries(map).reduce((a, [k, v]) => a.replaceAll(`{${k}}`, v), s);
    const flowTable = (rows, head) => el("table", { class: "hl-groups n14-flows" },
      el("thead", {}, el("tr", {}, ...head.map((h, i) => el("th", i === head.length - 1 ? { class: "num" } : {}, h)))),
      el("tbody", {}, ...rows.map(r => el("tr", {}, ...r.map((c, i) => el("td", i === r.length - 1 ? { class: "num" } : {}, typeof c === "number" ? n(c) : c))))));
    const migSection = M ? [
      el("h2", {}, t.n14_h_mig),
      el("p", { class: "sub" }, fill(t.n14_mig_p, { u: n(M.personen.mit_umzug), p: n(M.personen.mit_beobachtbarem_uebergang),
        s: pct(M.personen.anteil_prozent), ok: M.stichprobe.plausibel, k: M.stichprobe.gezogen })),
      el("h3", {}, t.n14_h_year),
      hbars(Object.entries(M.je_jahr).map(([y, c]) => [y, c.umzuege, `${c.rate_promille} ‰`])),
      el("h3", {}, t.n14_h_dist),
      hbars(Object.entries(M.distanz.klassen).map(([k, c]) => [k.replace("über", t.n14_over), c])),
      el("p", { class: "sub" }, fill(t.n14_who, { m: M.distanz.median_km, k: pct(M.kantonswechsel_prozent),
        f1: pct(M.frauen_prozent.beobachtbar), f2: pct(M.frauen_prozent.umzuege),
        d1: pct(M.dr_prof_prozent.beobachtbar), d2: pct(M.dr_prof_prozent.umzuege) })),
      el("h3", {}, t.n14_h_flows),
      el("div", { class: "grid-scroll" }, flowTable(M.stroeme.slice(0, 15), [t.n14_from, t.n14_to, t.n14_moves])),
      el("div", { class: "n14-pair" },
        el("div", {}, el("h3", {}, t.n14_h_gain), flowTable(M.gewinn.slice(0, 10), [t.n14_place, t.n14_net])),
        el("div", {}, el("h3", {}, t.n14_h_loss), flowTable(M.verlust.slice(0, 10), [t.n14_place, t.n14_net]))),
      el("p", { class: "sub note" }, t.n14_mig_caveat),
    ] : [];
    view.replaceChildren(el("h1", {}, t.mw_h), migTabs("nach1914"),
      el("p", { class: "intro" }, t.n14_p),
      ...migSection,
      el("h2", {}, t.n14_h_cov), el("p", { class: "sub" }, t.n14_cov_p), table,
      el("h2", {}, t.n14_h_gaps), el("p", { class: "sub" }, t.n14_gaps_p.replace("{n}", n(D.reihen)).replace("{t}", n(total))), hbars(gapRows),
      el("h2", {}, t.n14_h_next), el("ol", {}, ...[1, 2, 3, 4].map(i => el("li", {}, t[`n14_step${i}`]))),
      el("p", { class: "sub note" }, t.n14_note.replace("{d}", D.stand), " ", link("https://github.com/thodel/vernetzte-schweiz/blob/main/docs/migration_1950.md", t.mw_doc)));
  }

  async function wanderungen(params) {
    if (params.get("v") === "nach1914") return nach1914();
    if (params.get("v") === "frauen") return frauenWege(params);
    if (params.get("v") === "zuzug") return zuzuege(params);
    const D = migData ??= await get("data/wanderungen.json.gz");
    const set = upd => {
      const p = new URLSearchParams(params);
      for (const [k, val] of Object.entries(upd)) p.set(k, val);
      p.delete("v");
      location.replace(`#/wanderungen?${p}`);
    };
    const a = +(params.get("a") || 1860), b = +(params.get("b") || 1914);
    const tier = +(params.get("t") ?? 1), cls = params.get("c") || "alle", dir = params.get("d") || "linien";
    const near = params.get("n") || "ohne", seen = params.get("g") || "alle";
    // Ortsfilter aus einem Klick auf der Karte: vo = von, na = nach, ort = von oder nach
    const vo = params.get("vo") || "", na = params.get("na") || "", ort = params.get("ort") || "";
    // Entfernungsklasse aus einem Klick auf die Balken «Nach Entfernung»
    const bins = [[0, 5], [5, 20], [20, 50], [50, 100], [100, 999]];
    const kb = params.has("k") ? bins[+params.get("k")] : null;
    const binName = ([x, y]) => y > 500 ? `≥ ${x} km` : `${x}–${y} km`;
    // Link auf diese Seite mit geänderten Filtern (null löscht einen Filter), für die Balken der Seitenleiste
    const here = upd => {
      const p = new URLSearchParams(params);
      p.delete("v");
      for (const [k, val] of Object.entries(upd)) val === null ? p.delete(k) : p.set(k, val);
      return `#/wanderungen?${p}`;
    };
    const pn = i => D.places[i][0];
    // gleiche Filter, dazu ein Ort oder Ortspaar; öffnet in einem neuen Tab
    const tabUrl = upd => {
      const p = new URLSearchParams(params);
      for (const k of ["v", "vo", "na", "ort"]) p.delete(k);
      for (const [k, val] of Object.entries(upd)) p.set(k, val);
      return `${location.pathname}${location.search}#/wanderungen?${p}`;
    };
    const openTab = upd => window.open(tabUrl(upd), "_blank", "noopener");
    const tierNames = [t.mw_tier_0, t.mw_tier_1, t.mw_tier_2];
    const clsName = i => i < 0 ? t.mw_no_class : (t[`occ_${D.classes[i][0]}`] || D.classes[i][1]);
    const moves = D.moves.filter(m => m[3] >= a && m[3] <= b && m[5] <= tier && (cls === "alle" || m[4] === +cls)
      && (near === "mit" || m[6] >= 5 || vo || na || ort || (kb && kb[0] === 0)) && (seen === "alle" || m[12] === 1)
      && (!kb || (m[6] >= kb[0] && m[6] < kb[1]))
      && (!vo || pn(m[0]) === vo) && (!na || pn(m[1]) === na) && (!ort || pn(m[0]) === ort || pn(m[1]) === ort));
    const box = el("div", { class: "map tall" });
    const side = el("div", { class: "map-side" });
    const ctl = el("div", { class: "controls" });
    const placeFilter = vo || na || ort ? el("p", { class: "flow-filter" },
      el("b", {}, vo && na ? `${vo} → ${na}` : vo ? t.mw_from_place.replace("{g}", vo) : na ? t.mw_to_place.replace("{g}", na) : t.mw_at_place.replace("{g}", ort)),
      " · ", ...[vo, na, ort].filter(Boolean).filter((g, i, xs) => xs.indexOf(g) === i).flatMap(g => [link(placeHref(g), g), " · "]),
      link(tabUrl({}).replace(/^[^#]*/, ""), t.mw_clear_place)) : "";
    const kmFilter = kb ? el("p", { class: "flow-filter" }, el("b", {}, t.mw_km_filter.replace("{k}", binName(kb))), " · ",
      link(here({ k: null }), t.mw_clear_km)) : "";
    view.replaceChildren(el("h1", {}, t.mw_h), migTabs("orte"), el("p", { class: "intro" }, t.mw_p), placeFilter, kmFilter, ctl, box, side,
      el("p", { class: "sub note" }, t.mw_note, " ", link("https://github.com/thodel/vernetzte-schweiz/blob/main/docs/wanderungen.md", t.mw_doc)));
    ctl.append(rangeSlider(1860, 1914, a, b, (x, y) => set({ a: x, b: y })),
      select([[0, tierNames[0]], [1, `${tierNames[0]} + ${tierNames[1]}`], [2, t.mp_all]], tier, t.mw_tier),
      select([["alle", t.mp_all], ...D.classes.map((_, i) => [i, clsName(i)]), ...(D.moves.some(m => m[4] < 0) ? [[-1, clsName(-1)]] : [])], cls, t.mp_class),
      select([["linien", t.mw_view_lines], ["saldo", t.mw_view_net]], dir, t.mp_metric),
      select([["ohne", t.mw_near_without], ["mit", t.mw_near_with]], near, t.mw_near),
      select([["alle", t.mw_seen_all], ["ja", t.mw_seen_yes]], seen, t.mw_seen));
    ctl.querySelectorAll("select").forEach((s, i) => s.addEventListener("change", () => set({ [["t", "c", "d", "n", "g"][i]]: s.value })));

    let L, mp;
    try { [L, mp] = await chMap(box); } catch { box.replaceChildren(el("p", { class: "muted" }, t.pg_map_error)); return; }
    const P = D.places;
    const flows = new Map();
    for (const m of moves) {
      const k = `${m[0]}>${m[1]}`;
      if (!flows.has(k)) flows.set(k, []);
      flows.get(k).push(m);
    }
    if (dir === "linien") {
      // Bogen von alt nach neu (rechts gekrümmt, damit Hin und Zurück getrennt bleiben), Punkt am Ziel
      const arc = (p, q) => {
        const [la1, lo1] = [P[p][2], P[p][3]], [la2, lo2] = [P[q][2], P[q][3]];
        const mx = (la1 + la2) / 2 + (lo2 - lo1) * 0.15, my = (lo1 + lo2) / 2 - (la2 - la1) * 0.15;
        return Array.from({ length: 17 }, (_, i) => { const u = i / 16; return [(1 - u) ** 2 * la1 + 2 * (1 - u) * u * mx + u * u * la2, (1 - u) ** 2 * lo1 + 2 * (1 - u) * u * my + u * u * lo2]; });
      };
      // Linie: die Fälle dieses Ortspaars; Startpunkt (blau): Wegzüge von dort; Endpunkt (rot): Zuzüge dorthin.
      // Ein Klick öffnet die gefilterte Liste in einem neuen Tab.
      const layer = [], away = new Map(), arrive = new Map();
      for (const [k, ms] of [...flows].sort((x, y) => x[1].length - y[1].length)) {
        const [p, q] = k.split(">").map(Number);
        away.set(p, (away.get(p) || 0) + ms.length); arrive.set(q, (arrive.get(q) || 0) + ms.length);
        const tip = `${P[p][0]} → ${P[q][0]}: ${ms.length === 1 ? ms[0][7] : t.mw_persons.replace("{n}", n(ms.length))}<br><i>${t.mw_click_line}</i>`;
        const pts = arc(p, q), w = 1 + Math.sqrt(ms.length) * 1.5;
        layer.push(L.polyline(pts, { color: "#175b5b", weight: w, opacity: 0.55, interactive: false }));
        // unsichtbarer, breiterer Streifen: dünne Linien sind sonst kaum zu treffen
        layer.push(L.polyline(pts, { color: "#175b5b", weight: Math.max(10, w + 6), opacity: 0 }).bindTooltip(tip, { sticky: true })
          .on("click", () => openTab({ vo: P[p][0], na: P[q][0] })));
      }
      for (const [p, c] of away) {
        layer.push(L.circleMarker([P[p][2], P[p][3]], { radius: 2 + Math.sqrt(c), color: "#1f4e9c", weight: 1, fillOpacity: 0.75 })
          .bindTooltip(`${t.mw_from_place.replace("{g}", P[p][0])}: ${t.mw_persons.replace("{n}", n(c))}<br><i>${t.mw_click_point}</i>`)
          .on("click", () => openTab({ vo: P[p][0] })));
      }
      for (const [q, c] of arrive) {
        layer.push(L.circleMarker([P[q][2], P[q][3]], { radius: 2 + Math.sqrt(c), color: "#d21938", weight: 1, fillOpacity: 0.8 })
          .bindTooltip(`${t.mw_to_place.replace("{g}", P[q][0])}: ${t.mw_persons.replace("{n}", n(c))}<br><i>${t.mw_click_point}</i>`)
          .on("click", () => openTab({ na: P[q][0] })));
      }
      L.layerGroup(layer).addTo(mp);
    } else {
      const net = new Map(), gross = new Map();
      for (const m of moves) {
        net.set(m[0], (net.get(m[0]) || 0) - 1); net.set(m[1], (net.get(m[1]) || 0) + 1);
        gross.set(m[0], (gross.get(m[0]) || 0) + 1); gross.set(m[1], (gross.get(m[1]) || 0) + 1);
      }
      L.layerGroup([...gross].map(([p, g]) => {
        const v = net.get(p) || 0;
        return L.circleMarker([P[p][2], P[p][3]], { radius: Math.max(3, Math.sqrt(g) * 2.2), weight: 1, fillOpacity: 0.55,
          color: v > 0 ? "#175b5b" : v < 0 ? "#d21938" : "#888" })
          .bindTooltip(t.mw_net_tip.replace("{g}", P[p][0]).replace("{in}", n((g + v) / 2)).replace("{out}", n((g - v) / 2)) + `<br><i>${t.mw_click_point}</i>`)
          .on("click", () => openTab({ ort: P[p][0] }));
      })).addTo(mp);
    }

    // Seitenleiste: Zahl, nach Berufsklasse, nach Entfernung, häufigste Ortspaare, Fälle
    const med = xs => { const s2 = [...xs].sort((x, y) => x - y); return s2.length ? s2[Math.floor((s2.length - 1) / 2)] : 0; };
    const byCls = new Map();
    for (const m of moves) { if (!byCls.has(m[4])) byCls.set(m[4], []); byCls.get(m[4]).push(m[6]); }
    const span = a === b ? String(a) : `${a}–${b}`;
    side.append(el("p", { class: "count" }, t.mw_count.replace("{n}", n(moves.length)).replace("{y}", span).replace("{f}", n(flows.size))),
      el("h2", {}, t.mw_by_class),
      hbars([...byCls].sort((x, y) => y[1].length - x[1].length).map(([c, ks]) => [clsName(c), ks.length, t.mw_median_km.replace("{k}", n(Math.round(med(ks)))),
        here({ c: cls === String(c) ? "alle" : c }), cls === String(c)])),
      el("h2", {}, t.mw_by_km),
      hbars(bins.map(([x, y], i) => [binName([x, y]), moves.filter(m => m[6] >= x && m[6] < y).length, "",
        here({ k: kb === bins[i] ? null : i }), kb === bins[i]])),
      el("h2", {}, t.mw_by_year),
      yearBars(Array.from({ length: 55 }, (_, i) => moves.filter(m => m[3] === 1860 + i).length), 1860, 1914, null, y => set({ a: y, b: y }), [a, b]),
      el("h2", {}, t.mw_top_flows),
      hbars([...flows].sort((x, y) => y[1].length - x[1].length).slice(0, 12).map(([k, ms]) => {
        const [p, q] = k.split(">").map(Number);
        const on = vo === P[p][0] && na === P[q][0];
        return [`${P[p][0]} → ${P[q][0]}`, ms.length, "", here(on ? { vo: null, na: null } : { vo: P[p][0], na: P[q][0], ort: null }), on];
      })),
      el("h2", {}, t.mw_cases),
      el("ul", { class: "hitlist" }, ...moves.slice().sort((x, y) => x[5] - y[5] || x[3] - y[3]).slice(0, 300).map(m => el("li", {},
        el("b", {}, m[7]), el("span", { class: `pill mw-tier-${m[5]}` }, tierNames[m[5]]),
        el("span", { class: "meta" }, link(`#/e/${m[10]}`, `${P[m[0]][0]} ${m[2]}`), " → ", link(`#/e/${m[11]}`, `${P[m[1]][0]} ${m[3]}`), ` · ${n(Math.round(m[6]))} km`),
        el("span", { class: "occ" }, m[8] === m[9] || !m[9] ? m[8] : `${m[8] || "–"} → ${m[9]}`),
        m[13] ? el("span", { class: "meta auth-mv" }, ...authLinks(m[13][0], m[13][2], m[13][3], m[13][6])) : "",
        m[14] && m[14].length ? el("span", { class: "meta" }, t.mv_hls_cand, " ", ...hlsCands(m[14])) : ""))),
      moves.length > 300 ? el("p", { class: "muted" }, t.mw_more.replace("{n}", n(moves.length - 300))) : "");
  }

  // ── Zuzüge mit Heimatort (scripts/zuzuege.py) ──────────────────────────
  // rows: [Stadt, Band, Status (0 neu, 1 Name schon in der Stadt), Name, Beruf, Berufsklasse (-1 keine), Heimatort wie gelesen,
  //        Ort, Klasse (0 CH, 1 CH?, 2 Ausland, 3 offen, 4 keiner), Kanton oder Land, Breite, Länge, entity]
  let zzData;
  const regionNames = (() => { try { return new Intl.DisplayNames([lang], { type: "region" }); } catch { return null; } })();
  const countryName = c => c.split("/").map(x => (regionNames && regionNames.of(x)) || x).join(" / ");
  const pf = new Intl.NumberFormat(lang === "en" ? "en" : `${lang}-CH`, { style: "percent" });
  // unter einem halben Prozent «< 1 %» statt «0 %»
  const pct = (a, b) => !b ? "–" : a && a / b < 0.005 ? `< ${pf.format(0.01)}` : pf.format(a / b);
  async function zuzuege(params) {
    const D = zzData ??= await get("data/zuzuege.json.gz");
    const cities = Object.keys(D.stats);
    const city = cities.includes(params.get("s")) ? params.get("s") : cities[0];
    const vol = params.get("b") || "alle", oc = params.get("o") || "alle", st = params.get("z") || "alle";
    const reg = params.get("r") || "", hp = params.get("h") || "";
    const here = upd => {
      const p = new URLSearchParams(params);
      p.set("v", "zuzug");
      for (const [k, val] of Object.entries(upd)) val === null || val === "alle" ? p.delete(k) : p.set(k, val);
      return `#/wanderungen?${p}`;
    };
    const set = upd => location.replace(here(upd));
    const S = D.stats[city];
    const vols = Object.keys(S).map(Number).sort((x, y) => x - y);
    // Herkunftsfilter «x:FR» (Frankreich) oder «ch:FR» (Kanton Freiburg): die Kürzel überschneiden sich
    const rkey = r => `${r[8] === 2 ? "x" : "ch"}:${r[9]}`;
    const ocOK = r => oc === "alle" || (oc === "ausland" ? r[8] === 2 : oc === "schweiz" ? r[8] <= 1 : r[8] >= 3);
    const rows = D.rows.filter(r => r[0] === city && (vol === "alle" || r[1] === +vol) && (st === "alle" || r[2] === 0)
      && ocOK(r) && (!reg || rkey(r) === reg) && (!hp || r[7] === hp));
    const clsName = i => i < 0 ? t.mw_no_class : (t[`occ_${D.classes[i][0]}`] || D.classes[i][1]);
    const regName = r => r[8] === 2 ? countryName(r[9]) : r[9];

    // Heimatort nur, wo die Bände ihn nennen (Aarau); sonst nur Zuzüge, ohne Herkunft und Karte. Bern 1900 hat 74
    // Zuzüge mit gelesenem Heimatort unter 10 439: zu wenig, darum auch ein Anteil von mindestens 10 %
    const hasOrigin = vols.some(v => S[v].zuzug_mit_heimatort >= 50
      && S[v].zuzug_mit_heimatort >= 0.1 * ((S[v].neu || 0) + (S[v].neu_familie || 0)));
    const hasArea = vols.some(v => S[v].gebiet);
    const table = el("div", { class: "grid-scroll" }, el("table", { class: "entries zz-table" },
      el("thead", {}, el("tr", {}, ...[t.zz_vol, t.zz_col_prev, t.zz_col_persons, t.zz_col_arr, t.zz_col_new,
        ...(hasOrigin ? [t.zz_col_origin, t.zz_col_abroad, t.zz_col_stay] : []), ...(hasArea ? [t.zz_col_area] : [])].map(h => el("th", {}, h)))),
      el("tbody", {}, ...vols.slice(1).map((v, i) => {
        const s = S[v], z = (s.neu || 0) + (s.neu_familie || 0);
        return el("tr", { class: String(v) === vol ? "on" : "" },
          el("td", { class: "yr" }, link(here({ b: String(v) === vol ? null : v }), String(v))), el("td", {}, String(vols[i])),
          el("td", {}, n(s.personen)), el("td", {}, `${n(z)} (${pct(z, s.personen)})`), el("td", {}, n(s.neu || 0)),
          ...(hasOrigin ? [el("td", {}, n(s.zuzug_mit_heimatort)),
            el("td", {}, `${n(s.zuzug_ausland)} (${pct(s.zuzug_ausland, s.zuzug_mit_heimatort)})`),
            el("td", {}, `${n(s.bleibt_ausland)} / ${n(s.bleibt_mit_heimatort)} (${pct(s.bleibt_ausland, s.bleibt_mit_heimatort)})`)] : []),
          ...(hasArea ? [el("td", { title: (s.nicht_erfasst || []).join(", ") }, s.gebiet ? n(s.gebiet) : "")] : []));
      }))));
    const ctl = el("div", { class: "controls" });
    const keys = [];
    if (cities.length > 1) { ctl.append(select(cities.map(c => [c, c]), city, t.zz_city)); keys.push("s"); }
    ctl.append(select([["alle", t.mp_all], ...vols.slice(1).map(v => [v, String(v)])], vol, t.zz_vol));
    keys.push("b");
    if (hasOrigin) {
      ctl.append(select([["alle", t.mp_all], ["ausland", t.zz_o_abroad], ["schweiz", t.zz_o_ch], ["offen", t.zz_o_none]], oc, t.zz_origin));
      keys.push("o");
    }
    ctl.append(select([["alle", t.zz_st_all], ["neu", t.zz_st_new]], st, t.zz_status));
    keys.push("z");
    ctl.querySelectorAll("select").forEach((s, i) => s.addEventListener("change", () => set({ [keys[i]]: s.value })));
    const filt = reg || hp ? el("p", { class: "flow-filter" }, el("b", {}, hp ? t.zz_place_filter.replace("{g}", hp)
      : t.zz_region_filter.replace("{g}", reg.startsWith("x:") ? countryName(reg.slice(2)) : reg.slice(3))),
      " · ", link(here({ r: null, h: null }), t.zz_clear)) : "";
    const box = hasOrigin ? el("div", { class: "map tall" }) : "";
    const side = el("div", { class: "map-side" });
    const span = vol === "alle" ? `${vols[1]}–${vols[vols.length - 1]}` : vol;
    view.replaceChildren(el("h1", {}, t.mw_h), migTabs("zuzug"), el("p", { class: "intro" }, (hasOrigin ? t.zz_p : t.zz_p_names).replace("{c}", city)),
      table, filt, ctl, box, side,
      el("p", { class: "sub note" }, t[`zz_note_${city.toLowerCase()}`] ?? (hasOrigin ? t.zz_note : t.zz_note_names), " ", link("https://github.com/thodel/vernetzte-schweiz/blob/main/docs/wanderungen.md#zuzüge-mit-heimatort", t.mw_doc)));

    // Karte: je Heimatort ein Kreis (Fläche ∝ Zuzüge), rot Ausland, grün Schweiz; Klick filtert auf den Ort
    const pts = new Map();
    for (const r of rows) {
      if (r[10] === null || r[8] > 2) continue;
      const k = `${r[7]}|${r[10]}|${r[11]}`;
      if (!pts.has(k)) pts.set(k, { r, c: 0 });
      pts.get(k).c++;
    }
    let L, mp;
    if (box) try { [L, mp] = await chMap(box); } catch { box.replaceChildren(el("p", { class: "muted" }, t.pg_map_error)); }
    if (mp) {
      const layer = [...pts.values()].sort((x, y) => y.c - x.c).map(({ r, c }) =>
        L.circleMarker([r[10], r[11]], { radius: Math.max(3, Math.sqrt(c) * 2.2), weight: 1, fillOpacity: 0.6, color: r[8] === 2 ? "#d21938" : "#175b5b" })
          .bindTooltip(`${t.zz_map_tip.replace("{g}", `${r[7]} (${regName(r)})`).replace("{n}", n(c))}<br><i>${t.zz_click_point}</i>`)
          .on("click", () => set({ h: r[7], r: null })));
      L.layerGroup(layer).addTo(mp);
      if (layer.length) mp.fitBounds(L.latLngBounds([...pts.values()].map(({ r }) => [r[10], r[11]])), { padding: [20, 20], maxZoom: 10 });
    }

    const count = (f, xs) => { const m = new Map(); for (const x of xs) { const k = f(x); if (k !== null) m.set(k, (m.get(k) || 0) + 1); } return [...m].sort((a, b) => b[1] - a[1]); };
    const byCountry = hasOrigin ? count(r => r[8] === 2 ? r[9] : null, rows) : [];
    const byCanton = hasOrigin ? count(r => r[8] <= 1 && r[9] ? r[9] : null, rows) : [];
    const byCls = count(r => r[5], rows);
    // Anteile: Länder an den Zuzügen aus dem Ausland, Kantone an denen aus der Schweiz, Berufsklassen an allen gezeigten
    const sum = xs => xs.reduce((a, [, k]) => a + k, 0);
    const totC = sum(byCountry), totK = sum(byCanton);
    const shareNote = txt => el("p", { class: "hbars-note muted" }, txt);
    side.append(el("p", { class: "count" }, t.zz_count.replace("{n}", n(rows.length)).replace("{y}", span)),
      byCountry.length ? el("h2", {}, t.zz_by_country) : "",
      byCountry.length ? shareNote(t.zz_share_country.replace("{n}", n(totC))) : "",
      byCountry.length ? hbars(byCountry.slice(0, 12).map(([c, k]) => [countryName(c), k, pct(k, totC), here({ r: reg === `x:${c}` ? null : `x:${c}`, h: null }), reg === `x:${c}`])) : "",
      byCanton.length ? el("h2", {}, t.zz_by_canton) : "",
      byCanton.length ? shareNote(t.zz_share_canton.replace("{n}", n(totK))) : "",
      byCanton.length ? hbars(byCanton.slice(0, 12).map(([c, k]) => [c, k, pct(k, totK), here({ r: reg === `ch:${c}` ? null : `ch:${c}`, h: null }), reg === `ch:${c}`])) : "",
      el("h2", {}, t.mw_by_class), shareNote(t.zz_share_all.replace("{n}", n(rows.length))),
      hbars(byCls.map(([c, k]) => [clsName(c), k, pct(k, rows.length), "", false])),
      el("h2", {}, t.mw_cases),
      el("ul", { class: "hitlist" }, ...rows.slice(0, 300).map(r => el("li", {},
        el("b", {}, r[3]), r[2] === 1 ? el("span", { class: "pill why", title: t.zz_family_tip }, t.zz_family) : "",
        el("span", { class: "meta" }, r[12] ? link(`#/e/${r[12]}`, `${r[0]} ${r[1]}`) : `${r[0]} ${r[1]}`,
          r[6] ? ` · ${t.zz_origin}: ${r[6]}` : "", r[8] <= 2 ? ` → ${r[7]} (${regName(r)})` : ""),
        r[4] ? el("span", { class: "occ" }, r[4]) : ""))),
      rows.length > 300 ? el("p", { class: "muted" }, t.mw_more.replace("{n}", n(rows.length - 300))) : "");
  }

  // ── Infrastruktur (scripts/infrastruktur.py) ──────────────────────────────
  // Linien als SVG, Breite nach dem Behälter (Schrift bleibt auch auf dem Telefon lesbar)
  const SVGNS = "http://www.w3.org/2000/svg";
  const sv = (tag, attrs = {}, ...kids) => {
    const e = document.createElementNS(SVGNS, tag);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    for (const k of kids) e.append(k);
    return e;
  };
  const LINE_COLORS = ["#175b5b", "#d21938", "#1f4e9c", "#b07a10", "#6b3fa0", "#5a8f29", "#9e323c", "#2a9d8f", "#555555", "#c2185b"];
  function lineChart(box, series, { log = false, share = false, x0 = 1880, x1 = 1914, label = "", href = null, fmt = null }) {
    const W = Math.max(300, box.clientWidth || 700), H = W < 500 ? 240 : 300, L = share ? 44 : 56, R = 10, T = 10, B = 26;
    const ys = series.flatMap(s => s.pts.map(p => p[1])).filter(v => v > 0);
    if (!ys.length) { box.replaceChildren(); return; }
    let y0, y1;
    if (log) { y0 = 10 ** Math.floor(Math.log10(Math.min(...ys))); y1 = 10 ** Math.ceil(Math.log10(Math.max(...ys))); }
    else if (share) { y0 = 0; y1 = Math.min(1, Math.ceil(Math.max(...ys) * 50) / 50); }
    else { y0 = 0; y1 = Math.max(...ys); }
    const fx = x => L + (x - x0) / (x1 - x0) * (W - L - R);
    const fy = y => T + (1 - (log ? (Math.log10(y) - Math.log10(y0)) / (Math.log10(y1) - Math.log10(y0)) : (y - y0) / ((y1 - y0) || 1))) * (H - T - B);
    const svg = sv("svg", { viewBox: `0 0 ${W} ${H}`, width: W, height: H, class: "linechart", role: "img", "aria-label": label });
    const yt = [];
    if (log) for (let d = y0; d <= y1; d *= 10) yt.push(d);
    else if (share) { const st = y1 > 0.3 ? 0.1 : y1 > 0.1 ? 0.05 : 0.02; for (let v = 0; v <= y1 + 1e-9; v += st) yt.push(Math.round(v * 100) / 100); }
    else { const m = 10 ** Math.floor(Math.log10(y1 / 4)), st = [1, 2, 5, 10].map(k => k * m).find(k => y1 / k <= 5); for (let v = 0; v <= y1; v += st) yt.push(v); }
    for (const v of yt) {
      svg.append(sv("line", { x1: L, x2: W - R, y1: fy(v), y2: fy(v), class: "grid" }),
        sv("text", { x: L - 6, y: fy(v) + 4, "text-anchor": "end", class: "tick" }, fmt ? fmt(v) : share ? pf.format(v) : n(v)));
    }
    for (let x = Math.ceil(x0 / 5) * 5; x <= x1; x += 5) {
      svg.append(sv("line", { x1: fx(x), x2: fx(x), y1: H - B, y2: H - B + 4, class: "axis" }),
        sv("text", { x: fx(x), y: H - 6, "text-anchor": "middle", class: "tick" }, String(x)));
    }
    svg.append(sv("line", { x1: L, x2: W - R, y1: H - B, y2: H - B, class: "axis" }));
    for (const s of series) {
      const pts = s.pts.filter(p => p[1] > 0 || !log);
      svg.append(sv("path", { d: pts.map((p, i) => `${i ? "L" : "M"}${fx(p[0]).toFixed(1)},${fy(p[1]).toFixed(1)}`).join(""), stroke: s.color, class: "series" }));
      for (const p of pts) {
        const dot = sv("circle", { cx: fx(p[0]), cy: fy(p[1]), r: 3, fill: s.color },
          sv("title", {}, `${s.name} ${p[0]}: ${fmt ? fmt(p[1]) : share ? pf.format(p[1]) : n(p[1])}`));
        const to = href && href(s, p);
        svg.append(to ? sv("a", { href: to, class: "pt" }, dot) : dot);
      }
    }
    box.replaceChildren(svg);
  }

  let infData;
  async function infrastruktur(params) {
    const D = infData ??= await get("data/infrastruktur.json.gz");
    const T = D.telefon, SP = D.spuren, V = D.verlauf;
    const geo = new Map(T.places.map(p => [p[0], p]));
    // das Telefonbuch einer Gemeinde in einem Jahr, wahlweise auf ein Wort gefiltert
    const bookHref = (m, y, q = "") => geo.has(m) && geo.get(m)[1]
      ? `#/buch?kt=${encodeURIComponent(geo.get(m)[1])}&y=${y}&g=${encodeURIComponent(m)}${q ? `&q=${encodeURIComponent(q)}` : ""}` : null;
    const at = (k, y) => V[k][y - V.years[0]];
    const here = upd => {
      const p = new URLSearchParams(params);
      for (const [k, val] of Object.entries(upd)) val === null ? p.delete(k) : p.set(k, val);
      return `#/infrastruktur?${p}`;
    };
    const set = upd => location.replace(here(upd));
    const gName = g => t[`inf_g_${g}`] || g;

    // A1/A2: Stadtreihen
    const cities = Object.keys(T.series).sort((a, b) => T.series[b].at(-1)[1] - T.series[a].at(-1)[1]);
    const defCities = ["Basel", "Bern", "St. Gallen", "Biel (BE)", "Lugano", "Thun", "Chur", "Aarau"].filter(c => cities.includes(c));
    const chosen = (params.get("st") ? params.get("st").split("|") : defCities).filter(c => cities.includes(c));
    const color = c => LINE_COLORS[cities.indexOf(c) % LINE_COLORS.length];
    const toggle = c => { const s = chosen.includes(c) ? chosen.filter(x => x !== c) : [...chosen, c]; return here({ st: s.join("|") }); };
    const legend = el("div", { class: "chips" }, ...cities.map(c => el("a", { href: toggle(c), class: "chip" + (chosen.includes(c) ? " on" : ""),
      "aria-pressed": chosen.includes(c) ? "true" : "false", style: chosen.includes(c) ? `--chip:${color(c)}` : "" },
      el("span", { class: "sw" }), c)));
    const chart1 = el("div", { class: "chart" }), chart2 = el("div", { class: "chart" });

    // A3: Karte und Kantone
    const view_ = params.get("k") || "telefon";
    const layers = [["telefon", t.inf_map_phone], ["sprech", t.inf_map_call], ["dichte", t.inf_map_density], ...D.groups.map(g => [g, gName(g)]),
      ["bahnhofstrasse", t.inf_map_station], ...["strom", "gas", "wasser"].map(k => [`werk_${k}`, t[`inf_werk_${k}`]]),
      ...["gemeinde", "bahnhof", "post"].map(k => [`amt_${k}`, t[`inf_amt_${k}`]])];
    const box = el("div", { class: "map tall" });
    const mapCtl = el("div", { class: "controls" }, select(layers, view_, t.inf_map_show));
    mapCtl.querySelector("select").addEventListener("change", e => set({ k: e.target.value }));
    const cats = [[1880, "1880–1889", "#3b1f5e"], [1890, "1890–1899", "#1f4e9c"], [1900, "1900–1910", "#2a9d8f"], [1911, "1911–1914", "#d98c00"]];
    const catOf = y => y < 1890 ? 0 : y < 1900 ? 1 : y < 1911 ? 2 : 3;
    let firstOf;  // Gemeinde → erstes Jahr für die gewählte Ebene
    if (view_ === "telefon") firstOf = new Map(T.places.map(p => [p[0], p[4]]));
    else if (view_ === "sprech") firstOf = new Map(T.places.filter(p => p[6]).map(p => [p[0], p[6]]));
    else if (view_ === "bahnhofstrasse") firstOf = new Map(Object.entries(D.bahnhofstrasse.first));
    else if (view_.startsWith("werk_")) firstOf = new Map(Object.entries(SP.werke.first[view_.slice(5)] || {}).map(([m, v]) => [m, v[0]]));
    else if (view_.startsWith("amt_")) firstOf = new Map(Object.entries(SP.aemter.first[view_.slice(4)] || {}).map(([m, v]) => [m, v[0]]));
    else if (view_ === "dichte") firstOf = new Map();
    else firstOf = new Map(Object.entries(D.berufe.first[view_] || {}));
    const catCount = [0, 0, 0, 0];
    for (const [m, y] of firstOf) if (geo.has(m) && y <= 1914) catCount[catOf(y)]++;
    // Einträge je 1000 Einwohner (1911 / Volkszählung 1910)
    const dens = [[0, "< 5", "#e8d9c4"], [5, "5–20", "#e7aeb2"], [20, "20–50", "#b54a54"], [50, "≥ 50", "#5c1620"]];
    const densOf = v => dens.filter(d => v >= d[0]).length - 1;
    const mapLegend = view_ === "dichte" ? el("div", { class: "inf-legend" }, ...dens.map(([, lab, col], i) =>
      el("span", {}, el("span", { class: "dot", style: `background:${col}` }), `${lab} (${n(SP.einwohner.places.filter(r => densOf(r[6]) === i).length)})`)))
      : el("div", { class: "inf-legend" }, ...cats.map(([, lab, col], i) =>
      el("span", {}, el("span", { class: "dot", style: `background:${col}` }), `${lab} (${n(catCount[i])})`)));
    const exampleList = D.groups.includes(view_) && D.berufe.examples[view_]
      ? el("details", { class: "inf-examples" }, el("summary", {}, t.inf_examples.replace("{g}", gName(view_))),
        el("ul", {}, ...D.berufe.examples[view_].slice(0, 60).map(([m, nm, occ]) => el("li", {}, el("b", {}, nm), " · ", m ? link(bookHref(m, 1914, nm.split(/[ ,.(]/)[0]) || placeHref(m), m) : "", occ ? el("span", { class: "muted" }, ` · ${occ}`) : ""))))
      : "";

    const cy = [1890, 1900, 1910, 1914];
    const sumC = Object.values(T.cantons).reduce((a, c) => ({ g: a.g + c.gemeinden, s: a.s + c.sprechstellen_1914, y: a.y.map((v, i) => v + c[`bis_${cy[i]}`]) }), { g: 0, s: 0, y: [0, 0, 0, 0] });
    const cantonRows = Object.entries(T.cantons).filter(([c]) => c.length === 2 && T.cantons[c].gemeinden);
    const cantonTable = el("div", { class: "grid-scroll" }, el("table", { class: "entries inf-table" },
      el("thead", {}, el("tr", {}, ...[t.inf_col_canton, t.inf_col_munis, ...cy.map(y => t.inf_col_by.replace("{y}", y)), t.inf_col_call].map(h => el("th", {}, h)))),
      el("tbody", {}, ...cantonRows.map(([c, v]) => el("tr", {}, el("td", {}, link(`#/karten?v=telefon&kt=${c}&a=1880&b=1914`, c)), el("td", {}, n(v.gemeinden)),
        ...cy.map(y => el("td", {}, v[`bis_${y}`] ? `${n(v[`bis_${y}`])} (${pct(v[`bis_${y}`], v.gemeinden)})` : "–")),
        el("td", {}, `${n(v.sprechstellen_1914)} (${pct(v.sprechstellen_1914, v.gemeinden)})`))),
        el("tr", { class: "sum" }, el("td", {}, t.inf_total), el("td", {}, n(sumC.g)), ...sumC.y.map(v => el("td", {}, `${n(v)} (${pct(v, sumC.g)})`)),
          el("td", {}, `${n(sumC.s)} (${pct(sumC.s, sumC.g)})`)))));
    // Bestand der Quelle
    const chartCov = el("div", { class: "chart" });
    const covSeries = [{ name: t.inf_col_entries, color: "#8c8c8c", pts: T.coverage.map(r => [r[0], r[2]]) },
      { name: t.inf_cov_munis, color: "#175b5b", pts: T.coverage.map(r => [r[0], r[3]]) },
      { name: t.inf_cov_cum, color: "#d21938", pts: V.years.map((y, i) => [y, V.telefon[i]]) }];
    const swatches = list => el("div", { class: "inf-legend" }, ...list.map(([lab, col]) => el("span", {}, el("span", { class: "dot", style: `background:${col}` }), lab)));

    // B: Berufe
    const abCities = Object.keys(D.berufe.ab);
    const abCity = abCities.includes(params.get("ab")) ? params.get("ab") : (abCities.includes("Zürich") ? "Zürich" : abCities[0]);
    const abCtl = el("div", { class: "controls" }, select(abCities.map(c => [c, c]), abCity, t.zz_city));
    abCtl.querySelector("select").addEventListener("change", e => set({ ab: e.target.value }));
    const S = D.berufe.ab[abCity];
    const maxPer = Math.max(...D.groups.flatMap(g => S.map(([, nn, gg]) => gg[g] / nn * 1000)));
    const abTable = el("div", { class: "grid-scroll" }, el("table", { class: "entries inf-table" },
      el("thead", {}, el("tr", {}, el("th", {}, t.inf_col_group), ...S.map(([v]) => el("th", {}, String(v))))),
      el("tbody", {}, ...D.groups.map(g => el("tr", {}, el("td", {}, gName(g)), ...S.map(([, nn, gg]) => {
        const v = gg[g] / nn * 1000;
        return el("td", { class: "heat", style: `--h:${(v / (maxPer || 1)).toFixed(2)}`, title: `${n(gg[g])} / ${n(nn)}` }, v ? v.toFixed(1) : "–");
      }))), el("tr", { class: "sum" }, el("td", {}, t.inf_col_entries), ...S.map(([, nn]) => el("td", {}, n(nn)))))));
    const occCities = Object.keys(D.berufe.cities).filter(c => D.berufe.cities[c].length >= 5);
    const occCity = occCities.includes(params.get("bt")) ? params.get("bt") : (occCities.includes("Basel") ? "Basel" : occCities[0]);
    const occCtl = el("div", { class: "controls" }, select(occCities.map(c => [c, c]), occCity, t.zz_city));
    occCtl.querySelector("select").addEventListener("change", e => set({ bt: e.target.value }));
    const chartOcc = el("div", { class: "chart" });
    const occSeries = D.groups.map((g, i) => ({ name: gName(g), color: LINE_COLORS[i], pts: D.berufe.cities[occCity].map(([y, nn, gg]) => [y, gg[g] / nn * 1000]) }));
    const years = Object.keys(D.berufe.national);
    const natTable = el("div", { class: "grid-scroll" }, el("table", { class: "entries inf-table" },
      el("thead", {}, el("tr", {}, el("th", {}, t.inf_col_group), ...years.map(y => el("th", {}, y)), el("th", {}, t.inf_col_growth))),
      el("tbody", {}, ...D.groups.map(g => {
        const a = D.berufe.national[years[0]][g], b = D.berufe.national[years.at(-1)][g];
        return el("tr", {}, el("td", {}, link(here({ k: g }) + "#inf-karte", gName(g))),
          ...years.map(y => { const [e, m] = D.berufe.national[y][g]; return el("td", {}, `${n(e)} `, el("span", { class: "muted" }, `(${n(m)})`)); }),
          el("td", {}, `${b[0] >= a[0] ? "+" : ""}${pct(b[0] - a[0], a[0])}`));
      }), el("tr", { class: "sum" }, el("td", {}, t.inf_col_entries), ...years.map(y => el("td", {}, n(D.berufe.national[y].eintraege))),
        el("td", {}, `+${pct(D.berufe.national[years.at(-1)].eintraege - D.berufe.national[years[0]].eintraege, D.berufe.national[years[0]].eintraege)}`)))));

    // C: weitere Spuren
    const table = (heads, rows, sum) => el("div", { class: "grid-scroll" }, el("table", { class: "entries inf-table" },
      el("thead", {}, el("tr", {}, ...heads.map(h => el("th", {}, h)))),
      el("tbody", {}, ...rows.map(r => el("tr", {}, ...r.map(c => el("td", {}, c)))), ...(sum ? [el("tr", { class: "sum" }, ...sum.map(c => el("td", {}, c)))] : []))));
    const numCities = Object.keys(SP.numbers);
    const numCity = numCities.includes(params.get("nr")) ? params.get("nr") : numCities[0];
    const numCtl = el("div", { class: "controls" }, select(numCities.map(c => [c, c]), numCity, t.zz_city));
    numCtl.querySelector("select").addEventListener("change", e => set({ nr: e.target.value }));
    const chart3 = el("div", { class: "chart" });
    const NR = SP.numbers[numCity];
    const numTable = table([t.inf_col_year, t.inf_col_entries, t.inf_num_n, t.inf_num_top, t.inf_num_use],
      NR.map(([y, e, k, top]) => [String(y), n(e), n(k), n(top), pct(k, top)]));
    const W = SP.werke, A = SP.aemter;
    const trend = [["sprech", t.inf_map_call, "#d21938"], ["amt_gemeinde", t.inf_amt_gemeinde, "#1f4e9c"], ["amt_post", t.inf_amt_post, "#b07a10"],
      ["amt_bahnhof", t.inf_amt_bahnhof, "#555555"], ["werk_strom", t.inf_werk_strom, "#6b3fa0"], ["werk_gas", t.inf_werk_gas, "#5a8f29"],
      ["werk_wasser", t.inf_werk_wasser, "#2a9d8f"], ["bahnhofstrasse", t.inf_map_station, "#c2185b"]];
    const chartTrend = el("div", { class: "chart" });
    const trendSeries = [{ name: t.inf_map_phone, color: "#8c8c8c", pts: V.years.map((y, i) => [y, V.telefon[i]]) },
      ...trend.map(([k, lab, col]) => ({ name: lab, color: col, pts: V.years.map((y, i) => [y, V[k][i]]) }))];
    const trendTable = table([t.inf_col_kind, ...cy.map(y => t.inf_col_by.replace("{y}", y))],
      trend.map(([k, lab]) => [link(here({ k }) + "#inf-karte", lab), ...cy.map(y => `${n(at(k, y))} (${pct(at(k, y), at("telefon", y))})`)]),
      [t.inf_map_phone, ...cy.map(y => n(at("telefon", y)))]);
    // Städte mit langer Reihe: in welchem Jahr was zum ersten Mal im Buch steht
    const cityCols = [["sprech", t.inf_rail_call, m => geo.get(m)?.[6] ? [geo.get(m)[6], ""] : null],
      ...["gemeinde", "bahnhof", "post"].map(k => [`amt_${k}`, t[`inf_amt_${k}`], m => A.first[k][m]]),
      ...["strom", "gas", "wasser"].map(k => [`werk_${k}`, t[`inf_werk_${k}`], m => W.first[k][m]])];
    const cityTable = table([t.zz_city, t.inf_city_first, ...cityCols.map(c => c[1])],
      cities.map(m => [link(placeHref(m), m), link(bookHref(m, T.series[m][0][0]), String(T.series[m][0][0])),
        ...cityCols.map(([, , f]) => { const v = f(m); return v ? link(bookHref(m, v[0], v[1]), String(v[0])) : "–"; })]));
    const TS = SP.tourismus;
    const tourShare = table([t.inf_tour_period, t.inf_tour_places, t.inf_tour_hotels, t.inf_tour_with],
      Object.entries(TS.share).map(([k, [m, h, e, w]]) => [k.replace(/^(\d+)-\1$/, "$1").replace("-", "–"), n(m), `${n(h)} / ${n(e)} (${pct(h, e)})`, `${n(w)} (${pct(w, m)})`]));
    const tourList = el("ul", { class: "hitlist cols" }, ...TS.places.map(([m, y, e, h]) =>
      el("li", {}, el("b", {}, String(y)), " ", link(placeHref(m), m), el("span", { class: "muted" }, ` ${n(h)}/${n(e)}`))));
    const E = SP.einwohner;
    // Durchdringung: Einträge je 100 Einwohner, Personen mit Eintrag je 100 Haushalte
    const DU = D.durchdringung;
    const p1 = v => v.toLocaleString(lang, { minimumFractionDigits: 1, maximumFractionDigits: 1 });
    const p2 = v => v.toLocaleString(lang, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    const duNat = table([t.inf_col_year, t.inf_du_pop, t.inf_col_entries, t.inf_num_n, t.inf_du_persons, t.inf_du_per100, t.inf_du_hh],
      DU.national.map(([y, p, e, k, ps, hh]) => [String(y), n(p), n(e), n(k), n(ps), p2(100 * e / p), `${p1(100 * ps / hh)} %`]));
    const duClass = table([t.inf_rail_size, t.inf_tour_places, t.inf_du_with, t.inf_du_per100, t.inf_du_hh],
      DU.classes.map(([lo, hi, u, w, , rate, share]) => [hi > 1e6 ? `≥ ${n(lo)}` : `${n(lo)}–${n(hi)}`, n(u), `${n(w)} (${pct(w, u)})`, p2(rate), `${p1(share)} %`]));
    const duCities = chosen.filter(c => DU.cities[c]?.length);
    const chartDu = el("div", { class: "chart" });
    const duSeries = duCities.map(c => ({ name: c, color: color(c), pts: DU.cities[c].map(r => [r[0], r[4] / r[5]]) }));
    const duTop = el("ul", { class: "hitlist cols" }, ...DU.top.map(r =>
      el("li", {}, el("b", {}, `${p1(100 * r[6] / r[7])} %`), " ", r[8] ? link(placeHref(r[0]), r[0]) : r[0],
        el("span", { class: "muted" }, ` ${r[2]} · ${t.inf_du_tip.replace("{e}", n(r[6])).replace("{h}", n(r[7]))}`))));
    // Kanton Bern gegen BERNHIST (scripts/durchdringung_bern.py): Grösse × Erwerbsstruktur, Stadt Bern nach Gruppen
    let BE = null;
    try { BE = await get("data/durchdringung_bern.json.gz"); } catch { /* Abschnitt fällt weg */ }
    const beBlock = !BE ? [] : [
      el("h3", { id: "inf-bern" }, t.inf_be_h), el("p", { class: "intro" }, t.inf_be_p),
      table([t.inf_rail_size, ...BE.gruppen.map(g => t[`inf_be_g_${g}`])],
        BE.kreuz.map(([k, cells]) => [k.replace(/^ab (\d+)$/, "≥ $1"), ...cells.map(([m, c]) => c >= 5 ? `${p2(m)} (${n(c)})` : `– (${n(c)})`)])),
      el("p", { class: "intro" }, t.inf_be_city_p),
      table([t.inf_be_col_group, ...BE.jahre.map(String)],
        BE.stadt.map(([key, vals]) => [t[`inf_be_r_${key}`], ...vals.map(([z, nn, art]) => `${(100 * z / nn < 1 ? p2 : p1)(100 * z / nn)}${art === "direkt" ? "" : " *"} (${n(z)})`)])),
      el("p", { class: "sub note" }, t.inf_be_note.replace("{n}", n(BE.n)).replace("{a}", n(BE.stichprobe[0])).replace("{b}", n(BE.stichprobe[1])), " ",
        link("https://github.com/thodel/vernetzte-schweiz/blob/main/docs/durchdringung_bern.md", t.inf_be_doc))];
    const B = SP.bahn;
    const rateTd = (k, all) => `${pct(k, all)}`;
    const railTable = table([t.inf_rail_size, t.inf_rail_with, t.inf_rail_phone, t.inf_rail_call, t.inf_rail_without, t.inf_rail_phone, t.inf_rail_call],
      B.classes.map(([lo, hi, a, ap, ac, b, bp, bc]) => [hi > 1e6 ? `≥ ${n(lo)}` : `${n(lo)}–${n(hi)}`, n(a), rateTd(ap, a), rateTd(ac, a), n(b), rateTd(bp, b), rateTd(bc, b)]));

    view.replaceChildren(el("h1", {}, t.inf_h), el("p", { class: "intro" }, t.inf_p),
      el("h2", {}, t.inf_phone_h), el("p", { class: "intro" }, t.inf_series_p), legend, chart1,
      el("p", { class: "sub note" }, t.inf_series_note),
      el("h3", {}, t.inf_home_h), el("p", { class: "intro" }, t.inf_home_p), chart2,
      el("h3", { id: "inf-karte" }, t.inf_map_h), el("p", { class: "intro" }, t.inf_map_p), mapCtl, mapLegend, box, exampleList,
      el("p", { class: "sub note" }, t.inf_map_note),
      el("h3", {}, t.inf_cantons_h), cantonTable,
      el("p", { class: "sub note" }, t.inf_cantons_note),
      el("h3", {}, t.inf_cov_h), el("p", { class: "intro" }, t.inf_cov_p), swatches(covSeries.map(x => [x.name, x.color])), chartCov,
      el("p", { class: "sub note" }, t.inf_cov_note),
      el("h2", {}, t.inf_occ_h), el("p", { class: "intro" }, t.inf_occ_p),
      el("h3", {}, t.inf_ab_h), abCtl, abTable, el("p", { class: "sub note" }, t.inf_ab_note),
      el("h3", {}, t.inf_occ_tel_h), el("p", { class: "intro" }, t.inf_occ_tel_p), occCtl, swatches(occSeries.map(x => [x.name, x.color])), chartOcc,
      el("p", { class: "sub note" }, t.inf_occ_tel_note),
      el("h3", {}, t.inf_nat_h), natTable, el("p", { class: "sub note" }, t.inf_nat_note),
      el("h2", {}, t.inf_more_h),
      el("h3", {}, t.inf_trend_h), el("p", { class: "intro" }, t.inf_trend_p), swatches(trendSeries.map(x => [x.name, x.color])), chartTrend, trendTable,
      el("p", { class: "sub note" }, t.inf_trend_note),
      el("p", { class: "sub note" }, t.inf_werk_note), el("p", { class: "sub note" }, t.inf_amt_note),
      el("h3", {}, t.inf_city_h), el("p", { class: "intro" }, t.inf_city_p), cityTable, el("p", { class: "sub note" }, t.inf_city_note),
      el("h3", {}, t.inf_num_h), el("p", { class: "intro" }, t.inf_num_p), numCtl, el("div", { class: "inf-legend" }, ...[[t.inf_num_top, "#d21938"], [t.inf_num_n, "#175b5b"], [t.inf_col_entries, "#8c8c8c"]].map(([lab, col]) =>
        el("span", {}, el("span", { class: "dot", style: `background:${col}` }), lab))), chart3, numTable, el("p", { class: "sub note" }, t.inf_num_note),
      el("h3", {}, t.inf_tour_h), el("p", { class: "intro" }, t.inf_tour_p), tourShare,
      el("p", { class: "intro" }, t.inf_tour_list.replace("{n}", n(TS.places.length))), tourList, el("p", { class: "sub note" }, t.inf_tour_note),
      el("h3", {}, t.inf_pop_h), el("p", { class: "intro" }, t.inf_pop_p), duNat,
      el("p", { class: "sub note" }, t.inf_du_nat_note),
      el("p", { class: "intro" }, t.inf_du_city_p), swatches(duSeries.map(x => [x.name, x.color])), chartDu,
      el("p", { class: "intro" }, t.inf_du_class_p, " ", link(here({ k: "dichte" }) + "#inf-karte", t.inf_station_link)), duClass,
      el("p", { class: "intro" }, t.inf_du_top_p), duTop,
      el("p", { class: "sub note" }, t.inf_du_src.replace("{h}", n(DU.sources.hls)).replace("{b}", n(DU.sources.bfs)).replace("{i}", n(DU.sources.identical)).replace("{c}", n(DU.sources.compared))),
      el("p", { class: "sub note" }, t.inf_pop_note.replace("{n}", n(E.implausible.length)).replace("{x}", E.implausible.slice(0, 4).map(r => r[0]).join(", "))),
      ...beBlock,
      el("h3", {}, t.inf_rail_h), el("p", { class: "intro" }, t.inf_rail_p.replace("{s}", n(B.stations)).replace("{m}", n(B.dated_municipalities))), railTable,
      el("p", { class: "sub note" }, t.inf_rail_note),
      el("p", { class: "sub note" }, link("https://github.com/thodel/vernetzte-schweiz/blob/main/docs/infrastruktur.md", t.mw_doc)));

    const draw = () => {
      lineChart(chart1, chosen.map(c => ({ name: c, color: color(c), pts: T.series[c] })), { log: true, label: t.inf_phone_h, href: (s, p) => bookHref(s.name, p[0]) });
      lineChart(chartCov, covSeries, { log: true, label: t.inf_cov_h });
      lineChart(chartOcc, occSeries, { label: t.inf_occ_tel_h, fmt: v => v.toLocaleString(lang, { maximumFractionDigits: 1 }), href: (s, p) => bookHref(occCity, p[0]) });
      lineChart(chartTrend, trendSeries, { log: true, label: t.inf_trend_h });
      lineChart(chartDu, duSeries, { share: true, label: t.inf_pop_h, href: (s, p) => bookHref(s.name, p[0]) });
      lineChart(chart2, chosen.filter(c => T.home[c]).map(c => ({ name: c, color: color(c), pts: T.home[c] })), { share: true, label: t.inf_home_h, href: (s, p) => bookHref(s.name, p[0], "Wohnung") });
      lineChart(chart3, [{ name: t.inf_num_top, color: "#d21938", pts: NR.map(r => [r[0], r[3]]) }, { name: t.inf_num_n, color: "#175b5b", pts: NR.map(r => [r[0], r[2]]) },
        { name: t.inf_col_entries, color: "#8c8c8c", pts: NR.map(r => [r[0], r[1]]) }], { label: t.inf_num_h });
    };
    draw();
    let rt;
    const onResize = () => { clearTimeout(rt); rt = setTimeout(() => { if (chart1.isConnected) draw(); else window.removeEventListener("resize", onResize); }, 150); };
    window.addEventListener("resize", onResize);

    let L, mp;
    try { [L, mp] = await chMap(box); } catch { box.replaceChildren(el("p", { class: "muted" }, t.pg_map_error)); return; }
    if (view_ === "dichte") {
      L.layerGroup([...E.places].sort((a, b) => b[3] - a[3]).map(([m, lat, lon, p, e1911, , d]) =>
        L.circleMarker([lat, lon], { radius: Math.min(16, Math.max(2.5, Math.sqrt(p) / 25)), color: "#555", weight: 0.5, fillColor: dens[densOf(d)][2], fillOpacity: 0.85 })
          .bindTooltip(`${m}: ${t.inf_pop_tip.replace("{d}", d.toFixed(1)).replace("{e}", n(e1911)).replace("{p}", n(p))}`)
          .on("click", () => { if (geo.has(m)) location.hash = placeHref(m); }))).addTo(mp);
      return;
    }
    const big = view_ === "telefon";
    // grosse Kreise zuerst, kleine darüber; bei gleicher Grösse die späteren (farbigen) oben
    const pts = [...firstOf].filter(([m, y]) => geo.has(m) && y <= 1914)
      .sort((a, b) => (big ? (geo.get(b[0])[5] || 0) - (geo.get(a[0])[5] || 0) : 0) || b[1] - a[1]);
    L.layerGroup(pts.map(([m, y]) => {
      const p = geo.get(m), [, lab, col] = cats[catOf(y)];
      const r = big ? Math.max(2.5, Math.sqrt(p[5] || 1) * 0.55) : 4;
      return L.circleMarker([p[2], p[3]], { radius: Math.min(r, 16), color: col, weight: 1, fillColor: col, fillOpacity: 0.7 })
        .bindTooltip(`${m} (${p[1]}): ${t.inf_first_seen} ${y}${big ? ` · ${t.inf_entries_1914.replace("{n}", n(p[5]))}` : ""}`)
        .on("click", () => { location.hash = placeHref(m); });
    })).addTo(mp);
  }

  async function karten(params) {
    const v = params.get("v") || "telefon";
    if (v === "wanderungen") { params.delete("v"); location.replace(`#/wanderungen?${params}`); return; }
    const D = await maps();
    const tabs = mapTabs(v);
    const set = upd => {
      const p = new URLSearchParams(params);
      for (const [k, val] of Object.entries(upd)) p.set(k, val);
      location.replace(`#/karten?${p}`);
    };
    const box = el("div", { class: "map tall" });
    const side = el("div", { class: "map-side" });
    const ctl = el("div", { class: "controls" });
    view.replaceChildren(el("h1", {}, t.mp_h), tabs, el("p", { class: "intro" }, t[`mp_${v}_p`]), ctl, box, side,
      el("p", { class: "sub note" }, t[`mp_${v}_note`]));
    let L, mp;
    try { [L, mp] = await chMap(box); } catch { box.replaceChildren(el("p", { class: "muted" }, t.pg_map_error)); return; }
    const wire = (names) => ctl.querySelectorAll("select").forEach((s, i) => s.addEventListener("change", () => set({ [names[i]]: s.value })));

    if (v === "telefon") {
      const a = +(params.get("a") || 1914), b = +(params.get("b") || a);
      const kind = params.get("k") || "alle", cls = params.get("c") || "alle", can = params.get("kt") || "alle";
      const cantons = [...new Set(D.places.map(p => p[1]).filter(Boolean))].sort();
      const ents = D.ent.filter(e => e[1] && (kind === "alle" || e[5] === (kind === "firma" ? 1 : 0))
        && (cls === "alle" || e[6] === +cls) && (can === "alle" || D.places[e[0]][1] === can));
      const counts = new Map();
      for (const e of ents) if (e[1] >= a && e[1] <= b) counts.set(e[0], (counts.get(e[0]) || 0) + 1);
      const perYear = Array.from({ length: 35 }, (_, i) => ents.filter(e => e[1] === 1880 + i).length);
      ctl.append(rangeSlider(1880, 1914, a, b, (x, y) => set({ a: x, b: y })),
        select([["alle", t.mp_all], ["person", t.pg_kind_person], ["firma", t.pg_kind_firma]], kind, t.mp_kind),
        select([["alle", t.mp_all], ...D.classes.map(([k, lab], i) => [i, t[`occ_${k}`] || lab])], cls, t.mp_class),
        select([["alle", t.mp_all], ...cantons.map(c => [c, c])], can, t.mp_canton));
      wire(["k", "c", "kt"]);
      heat(L, counts, D.places).addTo(mp);
      const total = [...counts.values()].reduce((x, y) => x + y, 0);
      const span = a === b ? String(a) : `${a}–${b}`;
      const eds = D.editions.filter(e => e.some(y => y >= a && y <= b)).length;
      side.append(el("p", { class: "count" }, t.mp_new_count.replace("{n}", n(total)).replace("{y}", span).replace("{g}", n(counts.size))),
        el("p", { class: "sub" }, t.mp_editions.replace("{n}", n(eds)).replace("{y}", span)),
        el("h2", {}, t.mp_first_year_h), yearBars(perYear, 1880, 1914, null, y => set({ a: y, b: y }), [a, b]));
    } else if (v === "berufe") {
      const cls = +(params.get("c") ?? 1), metric = params.get("m") || "anzahl", src = params.get("s") || "t";
      const a = +(params.get("a") || (src === "t" ? 1880 : 1860)), b = +(params.get("b") || 1914);
      const all = new Map(), hit = new Map();
      for (const e of D.ent) {
        if (!present(e, a, b, src)) continue;
        all.set(e[0], (all.get(e[0]) || 0) + 1);
        if (e[6] === cls) hit.set(e[0], (hit.get(e[0]) || 0) + 1);
      }
      ctl.append(rangeSlider(1860, 1914, a, b, (x, y) => set({ a: x, b: y })),
        select(D.classes.map(([k, lab], i) => [i, t[`occ_${k}`] || lab]), cls, t.mp_class), srcSel(src),
        select([["anzahl", t.mp_metric_count], ["anteil", t.mp_metric_share]], metric, t.mp_metric));
      wire(["c", "s", "m"]);
      if (metric === "anzahl") heat(L, hit, D.places).addTo(mp);
      else {
        const steps = ["#f3d9da", "#e7aeb2", "#d47b82", "#b54a54", "#7d1f28"];
        const rows = [...all].filter(([, c]) => c >= 20).map(([p, c]) => [p, c, (hit.get(p) || 0) / c]);
        // Stufen: 0 % für sich, darüber Quartile der Gemeinden mit Anteil > 0
        const shares = rows.map(r => r[2]).filter(x => x > 0).sort((x, y) => x - y);
        const q = k => shares[Math.floor((shares.length - 1) * k)] ?? 0;
        const cuts = [0, q(0.25), q(0.5), q(0.75)];
        const pct = x => `${Math.round(x * 1000) / 10} %`;
        L.layerGroup(rows.map(([p, c, sh]) => {
          const [name, , lat, lon] = D.places[p];
          const col = sh === 0 ? steps[0] : steps[1 + cuts.slice(1).filter(x => sh > x).length];
          return L.circleMarker([lat, lon], { radius: 3 + Math.min(12, Math.sqrt(c) / 3), color: "#555", weight: 0.5, fillColor: col, fillOpacity: 0.85 })
            .bindTooltip(`${name}: ${pct(sh)} (${n(hit.get(p) || 0)} / ${n(c)})`);
        })).addTo(mp);
        const labels = ["0 %", t.mp_upto.replace("{p}", pct(cuts[1])), `${pct(cuts[1])}–${pct(cuts[2])}`, `${pct(cuts[2])}–${pct(cuts[3])}`, t.mp_over.replace("{p}", pct(cuts[3]))];
        side.append(el("ul", { class: "legend" }, ...steps.map((c, i) => el("li", {}, el("span", { class: "sw", style: `background:${c}` }), labels[i]))),
          el("p", { class: "sub" }, t.mp_share_size));
      }
      const tot = [...hit.values()].reduce((x, y) => x + y, 0);
      const ranked = [...hit].filter(([p]) => (all.get(p) || 0) >= 20).sort((x, y) => y[1] / all.get(y[0]) - x[1] / all.get(x[0])).slice(0, 10);
      side.prepend(el("p", { class: "count" }, t.mp_occ_count.replace("{n}", n(tot)).replace("{c}", t[`occ_${D.classes[cls][0]}`] || D.classes[cls][1]).replace("{g}", n(hit.size))));
      side.append(el("h2", {}, t.mp_occ_top), el("ol", { class: "top" }, ...ranked.map(([p, c]) =>
        el("li", {}, link(placeHref(D.places[p][0]), D.places[p][0]), ` ${Math.round(c / all.get(p) * 1000) / 10} % (${n(c)} / ${n(all.get(p))})`))),
        el("p", {}, link(`#/suche?b=`, t.mp_occ_free)));
    } else {
      const src = params.get("s") || "t", name = params.get("n") || "";
      const a = +(params.get("a") || (src === "t" ? 1880 : 1860)), b = +(params.get("b") || 1914);
      const inp = el("input", { type: "search", value: name, placeholder: t.mp_name_ph, "aria-label": t.mp_name_ph, class: "q" });
      const form = el("form", { class: "searchbar" }, inp, el("button", { type: "submit" }, t.mp_name_go));
      form.addEventListener("submit", ev => { ev.preventDefault(); set({ n: inp.value }); });
      ctl.append(rangeSlider(1860, 1914, a, b, (x, y) => set({ a: x, b: y })), srcSel(src), form);
      wire(["s"]);
      const span = a === b ? String(a) : `${a}–${b}`;
      if (!name) {
        // Personen je Gemeinde im Bereich; Klick zeigt die fünf häufigsten Namen
        const per = new Map();
        for (const e of D.ent) if (e[5] === 0 && present(e, a, b, src)) per.set(e[0], (per.get(e[0]) || 0) + 1);
        L.layerGroup([...per].map(([p, c]) => {
          const [nm, , lat, lon] = D.places[p];
          return L.circleMarker([lat, lon], { radius: 3 + Math.min(9, Math.sqrt(c) / 2), color: "#175b5b", weight: 1, fillOpacity: 0.5 })
            .bindTooltip(`${nm}: ${t.mp_persons.replace("{n}", n(c))}`)
            .on("click", async () => {
              const rows = (await get(`data/pl/${fnv(nm, 0x3f)}.json.gz`))[nm] || [];
              const c5 = new Map();
              for (const r of rows) if (rowIn(r, a, b, src, 1)) c5.set(r[0], (c5.get(r[0]) || 0) + 1);
              const top = [...c5].sort((x, y) => y[1] - x[1] || x[0].localeCompare(y[0], "de")).slice(0, 5);
              side.replaceChildren(el("h2", {}, link(placeHref(nm), nm)), el("p", { class: "sub" }, t.mp_top5_p.replace("{p}", span)),
                el("ol", { class: "top one" }, ...top.map(([s2, c2]) => el("li", {},
                  link(`#/karten?v=namen&n=${encodeURIComponent(s2)}&s=${src}&a=${a}&b=${b}`, s2), ` (${n(c2)})`))));
            });
        })).addTo(mp);
        side.append(el("p", { class: "muted" }, t.mp_top5_hint));
      } else {
        let all = null;
        try { const sh = await get(`data/nm/${fnv(fold(name), 0x3f)}.json.gz`); all = sh[Object.keys(sh).find(k => fold(k) === fold(name))]; } catch { /* kein Teil */ }
        const rows = (all || []).filter(r => src === "ta" || r[3] === (src === "t" ? 0 : 1));
        if (!rows.length) { side.append(el("p", {}, t.mp_name_none)); return; }
        const at = new Map();
        for (const r of rows) if (r[1] <= b && r[2] >= a) at.set(r[0], (at.get(r[0]) || 0) + 1);
        circles(L, at, D.places, "#175b5b", c => t.mp_persons.replace("{n}", n(c))).addTo(mp);
        // Schwerpunkt je Jahr (Personen, die das Jahr umspannen)
        const y0 = Math.min(...rows.map(r => r[1])), y1 = Math.max(...rows.map(r => r[2]));
        const cent = [];
        for (let y = y0; y <= y1; y++) {
          const rs = rows.filter(r => r[1] <= y && r[2] >= y);
          if (!rs.length) continue;
          cent.push([y, rs.reduce((s2, r) => s2 + D.places[r[0]][2], 0) / rs.length, rs.reduce((s2, r) => s2 + D.places[r[0]][3], 0) / rs.length]);
        }
        L.polyline(cent.map(c => [c[1], c[2]]), { color: "#d21938", weight: 2, dashArray: "4 4" }).addTo(mp);
        cent.forEach(c => L.circleMarker([c[1], c[2]], { radius: c[0] >= a && c[0] <= b ? 5 : 2, color: "#d21938", fillOpacity: 1 }).bindTooltip(`${t.mp_centroid} ${c[0]}`).addTo(mp));
        const firstAt = new Map();
        for (const r of rows) if (!firstAt.has(r[0]) || r[1] < firstAt.get(r[0])) firstAt.set(r[0], r[1]);
        const tot = [...at.values()].reduce((x, y) => x + y, 0);
        side.append(el("p", { class: "count" }, t.mp_name_count.replace("{s}", name).replace("{y}", span).replace("{n}", n(tot)).replace("{g}", n(at.size))),
          el("h2", {}, t.mp_name_first),
          el("ul", { class: "hitlist cols" }, ...[...firstAt].sort((x, y) => x[1] - y[1] || D.places[x[0]][0].localeCompare(D.places[y[0]][0], "de"))
            .slice(0, 60).map(([p, y]) => el("li", {}, el("b", {}, String(y)), " ", link(placeHref(D.places[p][0]), D.places[p][0])))),
          el("p", {}, link(`#/suche?q=${encodeURIComponent(name)}`, t.mp_name_search)));
      }
    }
  }


  // ── Telefonbücher und Volltext (M8) ───────────────────────────────────────
  let booksData;
  const books = async () => booksData ??= await get("data/books.json");
  const cellFile = c => `data/r/${encodeURIComponent(c.kt)}-${c.y}.json.gz`;
  const iiif = (ref, img, size = "max") => `https://iiif.ptt-archiv.ch/iiif/3/${ref}_${String(img).padStart(4, "0")}.jp2/full/${size}/0/default.jpg`;
  // ein Eintrag als Zeile; `marks` = gefundene Wörter (hervorgehoben)
  const mark = (text, marks) => {
    if (!marks || !marks.size || !text) return text || "";
    const parts = String(text).split(/([A-Za-zÀ-ÿ0-9]+)/);
    return el("span", {}, ...parts.map(p => (marks.has(fold(p)) || marks.has(p.replace(/\D/g, ""))) && p ? el("mark", {}, p) : p));
  };
  const entryRow = (r, B, marks) => {
    const [ref, page, img, n1, n2, sup, street, phone, muni, eid] = r;
    const refName = B.refs[ref];
    return el("li", { class: "entry" },
      el("span", { class: "e-name" }, mark(n1, marks), n2 ? ", " : "", mark(n2, marks)),
      sup ? el("span", { class: "e-sup" }, mark(sup, marks)) : "",
      street ? el("span", { class: "e-st" }, mark(street, marks)) : "",
      phone ? el("span", { class: "e-ph" }, `${t.pg_phone} `, mark(phone, marks)) : "",
      el("span", { class: "meta" }, muni ? link(placeHref(muni), muni) : "", muni ? " · " : "", refName,
        page ? ` · ${t.ft_page} ${page}` : "",
        img ? [" · ", link(iiif(refName, img), t.ft_image)] : "",
        eid ? [" · ", link(`#/e/${eid}`, t.ft_entity)] : ""));
  };

  async function phonebook(params) {
    const kt = params.get("kt") || "", y = +(params.get("y") || 0);
    const q = params.get("q") || "", gm = params.get("g") || "", ref = params.get("r") || "", page = +(params.get("p") || 0);
    const B = await books();
    const cell = B.cells.find(c => c.kt === kt && c.y === y);
    if (!cell) { view.replaceChildren(el("h1", {}, t.pg_not_found)); return; }
    document.title = `${t.ft_book} ${kt} ${y} · Vernetzte Schweiz`;
    const rows = await get(cellFile(cell));
    const input = el("input", { type: "search", value: q, placeholder: t.ft_filter_ph, "aria-label": t.ft_filter_ph, class: "q" });
    const muniSel = select([["", t.mp_all], ...cell.munis.map(m => [m, m])], gm, t.ft_muni);
    const refSel = select([["", t.mp_all], ...cell.refs.map(i => [String(i), B.refs[i]])], ref, t.ft_book);
    const go = upd => {
      const p = new URLSearchParams({ kt, y, q: input.value, g: muniSel.querySelector("select").value, r: refSel.querySelector("select").value, ...upd });
      for (const [k, v] of [...p]) if (!v || v === "0") p.delete(k);
      location.replace(`#/buch?${p}`);
    };
    let timer;
    input.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(() => go({ p: 0 }), 300); });
    for (const c of [muniSel, refSel]) c.querySelector("select").addEventListener("change", () => go({ p: 0 }));
    const toks = q.split(/\s+/).map(w => (/^\d/.test(w) ? w.replace(/\D/g, "") : fold(w))).filter(Boolean);
    const hits = rows.filter(r => (!gm || r[8] === gm) && (!ref || String(r[0]) === ref)
      && toks.every(w => [r[3], r[4], r[5], r[6], r[8]].some(x => fold(x).includes(w)) || String(r[7]).replace(/\D/g, "").includes(w)));
    const per = 200, pages = Math.max(1, Math.ceil(hits.length / per)), cur = Math.min(page, pages - 1);
    const marks = new Set(toks);
    const nav = () => pages > 1 ? el("nav", { class: "pager" },
      cur > 0 ? el("a", { href: "#", onclick: e => { e.preventDefault(); go({ p: cur - 1 }); } }, `← ${t.ft_prev}`) : "",
      el("span", {}, t.ft_page_of.replace("{a}", cur + 1).replace("{b}", pages)),
      cur < pages - 1 ? el("a", { href: "#", onclick: e => { e.preventDefault(); go({ p: cur + 1 }); } }, `${t.ft_next} →`) : "") : "";
    const others = B.cells.filter(c => c.kt === kt).map(c => c.y);
    view.replaceChildren(
      el("p", { class: "kicker" }, t.ft_book),
      el("h1", {}, `${kt === "–" ? t.ft_no_canton : kt} ${y}`),
      el("p", { class: "lead" }, t.ft_book_lead.replace("{n}", n(cell.n)).replace("{b}", n(cell.refs.length)).replace("{g}", n(cell.munis.length))),
      el("p", { class: "years-nav" }, `${t.ft_other_years} `, ...others.flatMap((oy, i) => [i ? " · " : "", oy === y ? el("b", {}, String(oy)) : link(`#/buch?kt=${encodeURIComponent(kt)}&y=${oy}`, String(oy))])),
      el("div", { class: "searchbar" }, input, muniSel, refSel),
      el("p", { class: "count" }, (hits.length === 1 ? t.pg_hit_one : t.pg_hits).replace("{n}", n(hits.length))), nav(),
      el("ul", { class: "entries-list" }, ...hits.slice(cur * per, cur * per + per).map(r => entryRow(r, B, marks))), nav(),
      el("p", { class: "sub note" }, t.ft_image_note));
    const fcs = input; fcs.focus(); fcs.setSelectionRange(q.length, q.length);
  }

  // Volltext über alle Einträge: Wörter je Feld, genau oder ungefähr, Treffer nach Jahr
  let vocabList;
  const vocab = async () => vocabList ??= await get("data/vocab.json.gz");
  const FT_FIELDS = ["n", "v", "b", "s", "o", "t"];
  async function fulltext(params) {
    const B = await books();
    const vals = Object.fromEntries(["q", ...FT_FIELDS].map(k => [k, params.get(k === "q" ? "q" : `f${k}`) || ""]));
    const approx = params.get("u") === "1", ya = +(params.get("a") || 1880), yz = +(params.get("z") || 1914);
    const shown = +(params.get("j") || 3);
    const inputs = Object.fromEntries(Object.keys(vals).map(k => [k, el("input", { type: "search", value: vals[k], class: "q",
      placeholder: k === "q" ? t.ft_all_ph : t[`ft_f_${k}`], "aria-label": k === "q" ? t.ft_all_ph : t[`ft_f_${k}`] })]));
    const modeSel = select([["0", t.ft_exact], ["1", t.ft_approx]], approx ? "1" : "0", t.ft_mode);
    let range = [ya, yz];
    const go = upd => {
      const p = new URLSearchParams({ v: "ft", q: inputs.q.value, u: modeSel.querySelector("select").value === "1" ? "1" : "",
        a: range[0], z: range[1], ...Object.fromEntries(FT_FIELDS.map(k => [`f${k}`, inputs[k].value])), ...upd });
      for (const [k, v] of [...p]) if (!v || (k === "a" && v === "1880") || (k === "z" && v === "1914")) p.delete(k);
      location.replace(`#/suche?${p}`);
    };
    const form = el("form", { class: "ft-form" });
    form.addEventListener("submit", ev => { ev.preventDefault(); go({ j: "" }); });
    modeSel.querySelector("select").addEventListener("change", () => go({ j: "" }));
    const fieldsOpen = FT_FIELDS.some(k => vals[k]);
    form.append(el("div", { class: "searchbar" }, inputs.q, el("button", { type: "submit" }, t.pg_search_go)),
      el("div", { class: "controls" }, rangeSlider(1880, 1914, ya, yz, (x, y) => { range = [x, y]; go({ j: "" }); }), modeSel),
      el("details", { class: "filters", ...(fieldsOpen ? { open: "" } : {}) }, el("summary", {}, t.ft_fields),
        el("div", { class: "field-grid" }, ...FT_FIELDS.map(k => el("label", { class: "ctl" }, el("span", {}, t[`ft_f_${k}`]), inputs[k]))),
        el("p", { class: "sub" }, t.ft_fields_note)));
    const out = el("div", { class: "results" });
    view.replaceChildren(el("h1", {}, t.pg_search_h), searchTabs("ft"), el("p", { class: "intro" }, t.ft_p), form, out);
    inputs.q.focus();
    // Suchbegriffe: [Feld oder null, Wort]
    const terms = [];
    const tok = (s, f) => s.split(/\s+/).filter(Boolean).forEach(w => {
      const k = (f === "t" || (/^\d/.test(w) && !f)) ? w.replace(/\D/g, "") : fold(w);
      if (k.length >= (f === "t" || /^\d+$/.test(k) ? 1 : 2)) terms.push([/^\d+$/.test(k) && !f ? "t" : f, k]);
    });
    tok(vals.q, null);
    FT_FIELDS.forEach(f => tok(vals[f], f));
    if (!terms.length) { out.append(el("p", { class: "muted" }, t.ft_hint)); return; }
    out.append(el("p", { class: "muted" }, t.loading));
    const V = approx ? await vocab() : null;
    const marks = new Set();
    let result = null;
    for (const [f, w] of terms) {
      let forms = [w];
      if (approx && !/^\d+$/.test(w)) {
        const qk = fkey(w);
        forms = V.filter(([x, fs]) => (!f || fs.includes(f)) && Math.abs(x.length - w.length) <= 2 && (x === w || dist(qk, fkey(x)) <= threshold(qk))).map(x => x[0]);
      }
      const ids = new Set();
      for (const form of forms) {
        let sh;
        try { sh = await get(`data/ft/${fnv(form, 0x3f)}.json.gz`); } catch { continue; }
        for (const fld of f ? [f] : FT_FIELDS) for (const id of sh[`${fld}:${form}`] || []) ids.add(id);
        marks.add(form);
      }
      result = result === null ? ids : new Set([...result].filter(id => ids.has(id)));
      if (!result.size) break;
    }
    const byYear = new Map();
    for (const id of result) {
      const c = B.cells[Math.floor(id / 100000)];
      if (c.y < range[0] || c.y > range[1]) continue;
      if (!byYear.has(c.y)) byYear.set(c.y, []);
      byYear.get(c.y).push(id);
    }
    const yearsSorted = [...byYear.keys()].sort((x, y) => x - y);
    const total = [...byYear.values()].reduce((a, b) => a + b.length, 0);
    const parts = [el("p", { class: "count" }, (total === 1 ? t.ft_hits_one : t.ft_hits).replace("{n}", n(total))
      .replace("{j}", n(yearsSorted.length)).replace("{jj}", yearsSorted.length === 1 ? t.ft_year1 : t.ft_yearN)),
      approx ? el("p", { class: "sub" }, t.ft_approx_forms.replace("{w}", [...marks].slice(0, 30).join(", "))) : ""];
    for (const y of yearsSorted.slice(0, shown)) {
      const ids = byYear.get(y).sort((a, b) => a - b);
      const list = el("ul", { class: "entries-list" });
      for (const id of ids.slice(0, 100)) {
        const c = B.cells[Math.floor(id / 100000)];
        const rows = await get(cellFile(c));
        list.append(entryRow(rows[id % 100000], B, marks));
      }
      parts.push(el("h2", { class: "year-h" }, String(y), " ", el("span", { class: "muted" }, `(${n(ids.length)})`)), list,
        ids.length > 100 ? el("p", { class: "muted" }, t.ft_year_more.replace("{n}", n(ids.length - 100))) : "");
    }
    if (yearsSorted.length > shown) {
      const more = el("button", { type: "button", class: "more" }, t.ft_more_years);
      more.addEventListener("click", () => go({ j: shown + 3 }));
      parts.push(more);
    }
    out.replaceChildren(...parts);
  }

  // ── M9: vom HLS zum Eintrag (scripts/build_hls.py, docs/hls_abdeckung.md) ──────
  const HL_TIERS = ["normdaten", "wahrscheinlich", "möglich", "schwach", "nicht_gefunden"];
  const fieldName = f => (t.hl_fields || {})[f] || f;  // Fachgebiet des HLS in der Sprache der Seite
  const hlBadge = f => el("span", { class: `pill hl-${f}` }, t[`hl_t_${f}`] || f);
  const life = (b, d) => `${b}–${d || ""}`;
  let hlsIndex;
  const hlsData = async () => hlsIndex ??= await get("data/hls.json.gz");

  async function hls(args, params) {
    if (args[0]) return hlsPerson(args[0]);
    const H = await hlsData();
    const q = params.get("q") || "", tf = params.get("t") || "", kt = params.get("k") || "", ff = params.get("f") || "";
    const by = params.get("g") || "kt", page = +(params.get("p") || 0);
    const go = upd => {
      const p = new URLSearchParams({ q, t: tf, k: kt, f: ff, g: by, ...upd });
      for (const [k, v] of [...p]) if (!v || (k === "g" && v === "kt")) p.delete(k);
      location.replace(`#/hls?${p}`);
    };
    // Übersicht
    const count = rows => { const c = Object.fromEntries(HL_TIERS.map(x => [x, 0])); for (const r of rows) c[r[5]]++; return c; };
    const bar = c => {
      const tot = HL_TIERS.reduce((s, x) => s + c[x], 0) || 1;
      return el("div", { class: "hl-bar", role: "img", "aria-label": HL_TIERS.map(x => `${t["hl_t_" + x]} ${c[x]}`).join(", ") },
        ...HL_TIERS.map(x => el("span", { class: `hl-${x}`, style: `width:${100 * c[x] / tot}%`, title: `${t["hl_t_" + x]}: ${n(c[x])}` })));
    };
    const share = c => { const tot = HL_TIERS.reduce((s, x) => s + c[x], 0); return tot ? Math.round(100 * (c.normdaten + c.wahrscheinlich) / tot) : 0; };
    const all = count(H.rows);
    const groupKey = {
      kt: r => r[7] || "–",
      jz: r => `${Math.floor(r[2] / 10) * 10}er`,
      g: r => (r[4] === "f" ? t.hl_women : t.hl_men),
      s: r => t["hl_s_" + r[6]] || r[6],
      fg: r => r[10].length ? r[10].map(i => fieldName(H.fields[i])) : ["–"],
    }[by] || (r => r[7]);
    const groups = new Map();
    for (const r of H.rows) for (const k of [groupKey(r)].flat()) { if (!groups.has(k)) groups.set(k, []); groups.get(k).push(r); }
    const gsel = select([["kt", t.hl_by_kt], ["jz", t.hl_by_jz], ["g", t.hl_by_g], ["s", t.hl_by_s], ["fg", t.hl_by_fg]], by, t.hl_group);
    gsel.querySelector("select").addEventListener("change", ev => go({ g: ev.target.value }));
    const gtab = el("tbody");
    for (const [k, rs] of [...groups].sort((a, b) => (by === "kt" || by === "fg" ? b[1].length - a[1].length : String(a[0]).localeCompare(String(b[0]), "de")))) {
      const c = count(rs);
      gtab.append(el("tr", {}, el("td", {}, k), el("td", { class: "num" }, n(rs.length)), el("td", { class: "barcell" }, bar(c)),
        el("td", { class: "num" }, `${share(c)} %`)));
    }
    const legend = el("ul", { class: "legend" }, ...HL_TIERS.map(x => el("li", {}, el("span", { class: `sw hl-${x}` }), `${t["hl_t_" + x]} (${n(all[x])})`)));
    // Liste
    const input = el("input", { type: "search", value: q, placeholder: t.hl_search_ph, "aria-label": t.hl_search_ph, class: "q" });
    let timer;
    input.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(() => go({ q: input.value, p: "" }), 300); });
    const tsel = select([["", t.mp_all], ...HL_TIERS.map(x => [x, t["hl_t_" + x]])], tf, t.hl_tier);
    tsel.querySelector("select").addEventListener("change", ev => go({ t: ev.target.value, p: "" }));
    const kts = [...new Set(H.rows.map(r => r[7]).filter(Boolean))].sort();
    const ksel = select([["", t.mp_all], ...kts.map(k => [k, k])], kt, t.hl_canton);
    ksel.querySelector("select").addEventListener("change", ev => go({ k: ev.target.value, p: "" }));
    const fsel = select([["", t.mp_all], ...H.fields.map((f, i) => [String(i), fieldName(f)])], ff, t.hl_field);
    fsel.querySelector("select").addEventListener("change", ev => go({ f: ev.target.value, p: "" }));
    const qf = fold(q), qn = q.replace(/\D/g, "");
    const hits = H.rows.filter(r => (!q || (qn && r[0].includes(qn)) || (qf && fold(r[1]).includes(qf)))
      && (!tf || r[5] === tf) && (!kt || r[7] === kt) && (!ff || r[10].includes(+ff)));
    const PER = 100;
    const ul = el("ul", { class: "hitlist" });
    for (const r of hits.slice(page * PER, page * PER + PER)) {
      ul.append(el("li", {}, link(`#/hls/${r[0]}`, r[1], "hit"),
        el("span", { class: "meta" }, `${life(r[2], r[3])} · ${r[8]}${r[7] ? ` (${r[7]})` : ""}`), hlBadge(r[5]),
        r[9] && r[5] !== "normdaten" ? el("span", { class: "muted" }, ` ${r[9] === 1 ? t.hl_cand1 : t.hl_cands.replace("{n}", n(r[9]))}`) : ""));
    }
    const pager = el("p", { class: "pager" },
      page > 0 ? el("button", { type: "button", onclick: () => go({ p: page - 1 }) }, t.hl_prev) : "",
      ` ${n(page * PER + 1)}–${n(Math.min(hits.length, page * PER + PER))} / ${n(hits.length)} `,
      (page + 1) * PER < hits.length ? el("button", { type: "button", onclick: () => go({ p: page + 1 }) }, t.hl_next) : "");
    view.replaceChildren(el("h1", {}, t.hl_h), el("p", { class: "intro" }, t.hl_intro),
      el("section", { class: "card hl-sum" },
        el("p", { class: "big" }, t.hl_sum.replace("{e}", n(H.rows.length)).replace("{s}", n(all.normdaten + all.wahrscheinlich))
          .replace("{c}", n(all.möglich + all.schwach))),
        bar(all), legend, el("p", { class: "sub" }, t.hl_sum_note, " ", link("https://github.com/thodel/vernetzte-schweiz/blob/main/docs/hls_abdeckung.md", t.hl_method))),
      el("h2", {}, t.hl_groups_h), el("div", { class: "controls" }, gsel),
      el("div", { class: "grid-scroll" }, el("table", { class: "hl-groups" },
        el("thead", {}, el("tr", {}, ...[t.hl_col_group, t.hl_col_expected, t.hl_col_tiers, t.hl_col_share].map(h => el("th", {}, h)))), gtab)),
      el("h2", {}, t.hl_list_h),
      el("div", { class: "searchbar" }, input), el("div", { class: "controls" }, tsel, ksel, fsel),
      el("p", { class: "count" }, t.pg_hits.replace("{n}", n(hits.length))), ul, hits.length > PER ? pager : "");
    if (q) { input.focus(); input.setSelectionRange(q.length, q.length); }
  }

  async function hlsPerson(id) {
    let shard;
    try { shard = await get(`data/hls/${fnv(id, 0x3f)}.json.gz`); } catch { shard = {}; }
    const p = shard[id];
    if (!p) { view.replaceChildren(el("h1", {}, t.pg_not_found)); return; }
    document.title = `${p.n} · ${t.hls_abbr || "HLS"} · Vernetzte Schweiz`;
    const here = p.c.filter(c => c[7] === "ort"), far = p.c.filter(c => c[7] === "anderswo");
    const parts = [el("header", { class: "ent-head" },
      el("p", { class: "kicker" }, t.hl_kicker),
      el("h1", {}, p.n),
      el("p", { class: "lead" }, `${life(p.b, p.d)} · `, link(hlsUrl(id), `${t.hls_abbr || "HLS"} ${id}`), " ", hlBadge(p.f))),
      el("p", { class: "intro" }, t.hl_expected.replace("{a}", p.a[0]).replace("{z}", p.a[1]), " ", t["hl_s_long_" + p.s] || "")];
    // Raster: Orte × Jahre
    const [y0, y1] = p.a, w = 100 / (y1 - y0 + 1);
    const grid = el("div", { class: "hl-grid" });
    for (const [muni, a, z, srcs, yrs] of p.p) {
      const got = new Map();
      for (const c of here) if (c[2] === muni) for (const y of c[3]) {
        if (!got.has(y) || HL_TIERS.indexOf(c[4]) < HL_TIERS.indexOf(got.get(y))) got.set(y, c[4]);
      }
      const row = el("div", { class: "hl-row" });
      for (let y = y0; y <= y1; y++) {
        const inSpan = y >= a && y <= z, book = yrs.includes(y), hit = got.get(y);
        row.append(el("span", { class: `hl-cell${inSpan ? " span" : ""}${book ? " book" : ""}${hit ? " hit hl-" + hit : ""}`,
          style: `left:${(y - y0) * w}%;width:${w}%`,
          title: `${muni} ${y}: ${hit ? t["hl_t_" + hit] : book ? t.hl_cell_book : inSpan ? t.hl_cell_nobook : t.hl_cell_out}` }));
      }
      grid.append(el("div", { class: "hl-line" },
        el("div", { class: "hl-place" }, link(placeHref(muni), muni), el("span", { class: "muted" },
          ` ${years([a, z])} · ${srcs.split("+").map(s => t["hl_src_" + s] || s).filter((v, i, xs) => xs.indexOf(v) === i).join(", ")}`)),
        row));
    }
    const ticks = el("div", { class: "tl-ticks" }, ...[...new Set([y0, ...[1880, 1890, 1900, 1910].filter(y => y > y0 && y < y1), y1])]
      .map(y => el("span", { style: `left:${(y - y0) * w}%` }, String(y))));
    parts.push(el("h2", {}, t.hl_grid_h), grid, el("div", { class: "hl-line" }, el("div"), ticks),
      el("ul", { class: "legend" },
        el("li", {}, el("span", { class: "sw hl-span" }), t.hl_cell_nobook),
        el("li", {}, el("span", { class: "sw hl-book" }), t.hl_cell_book),
        ...["normdaten", "wahrscheinlich", "möglich", "schwach"].map(x => el("li", {}, el("span", { class: `sw hl-${x}` }), t["hl_t_" + x]))));
    // Kandidaten
    const candList = cs => el("ul", { class: "hitlist" }, ...cs.map(([eid, label, muni, ys, tier, why, occ]) => el("li", {},
      link(`#/e/${eid}`, label, "hit"),
      el("span", { class: "meta" }, `${muni} · ${ys.length ? years([ys[0], ys[ys.length - 1]]) : ""}`),
      tier !== "anderswo" ? hlBadge(tier) : "",
      el("span", { class: "pill why" }, why.split(" ").map(x => x.split("+").map(y => t["hl_why_" + y] || y).join(" + ")).join("; ")),
      occ ? el("span", { class: "occ" }, occ) : "")));
    if (here.length) {
      parts.push(el("h2", {}, t.hl_cands_h.replace("{n}", n(here.length))), el("p", { class: "intro" }, t.hl_cands_p), candList(here));
    } else {
      parts.push(el("h2", {}, t.hl_none_h), el("p", { class: "intro" }, t["hl_r_" + p.r] || ""));
    }
    if (far.length) parts.push(el("h2", {}, t.hl_far_h), el("p", { class: "intro" }, t.hl_far_p), candList(far));
    parts.push(el("p", { class: "sub note" }, t.hl_note, " ", link("#/hls", t.hl_back)));
    view.replaceChildren(...parts);
  }

  // ── Quellen & Qualität: die Abschnitte der Startseite (app.js) mit Unternavigation ──
  const SQ = [["quellen", "nav_sources"], ["telefon", "nav_phone"], ["ortsqualitaet", "nav_quality"],
    ["verknuepfung", "nav_links"], ["einheiten", "nav_entities"], ["vorgehen", "nav_plan"]];
  const sqSections = new Map(SQ.map(([id]) => [id, document.getElementById(id)]));
  const sqStore = document.getElementById("sq-store");
  const sqBack = () => { for (const sec of sqSections.values()) if (sec.parentNode !== sqStore) sqStore.append(sec); };
  function sources([sub]) {
    const cur = sqSections.has(sub) ? sub : "quellen";
    const sec = sqSections.get(cur);
    view.replaceChildren(el("h1", {}, t.nav_sq),
      el("nav", { class: "tabs", "aria-label": t.nav_sq }, ...SQ.map(([id, key]) =>
        el("a", { href: `#/quellen/${id}`, class: id === cur ? "on" : "", "aria-current": id === cur ? "page" : "false" }, t[key]))),
      sec);
  }

  // ── Router ───────────────────────────────────────────────────────────────
  const routes = { suche: search, e: entity, a: address, g: place, orte: placeList, vorbehalte: caveats, karten, buch: phonebook, hls, quellen: sources, wanderungen, infrastruktur };
  async function route() {
    dropMaps();
    sqBack();
    // alte Anker der Startseite (#quellen, #einheiten …) führen zu Quellen & Qualität
    if (sqSections.has(location.hash.slice(1))) { location.replace(`#/quellen/${location.hash.slice(1)}`); return; }
    if (!location.hash.startsWith("#/") || location.hash === "#/") {
      const wasHidden = overview.hidden;
      view.hidden = true; overview.hidden = false;
      document.title = "Vernetzte Schweiz 1860–1914";
      if (wasHidden) {
        const target = location.hash.length > 1 && document.getElementById(location.hash.slice(1));
        target ? target.scrollIntoView() : window.scrollTo(0, 0);
      }
      return;
    }
    const [[name, ...args], params] = hashArgs();
    const fn = routes[name];
    overview.hidden = true; view.hidden = false;
    if (!fn) { view.replaceChildren(el("h1", {}, t.pg_not_found)); return; }
    if (name !== "suche") window.scrollTo(0, 0);
    document.title = `${t["nav_" + { suche: "search", orte: "places", vorbehalte: "caveats", karten: "maps", buch: "phone", hls: "hls", quellen: "sq", wanderungen: "migration", infrastruktur: "infra" }[name]] || "…"} · Vernetzte Schweiz`;
    view.replaceChildren(el("p", { class: "muted" }, t.loading));
    try { await (name === "hls" ? fn(args, params) : ["suche", "orte", "karten", "buch", "wanderungen", "infrastruktur"].includes(name) ? fn(params) : fn(args)); }
    catch (err) { console.error(err); view.replaceChildren(el("h1", {}, t.pg_not_found)); }
  }
  const hero = document.getElementById("hero-search");
  if (hero) {
    hero.q.placeholder = t.pg_search_ph;
    hero.addEventListener("submit", ev => { ev.preventDefault(); location.hash = `#/suche?q=${encodeURIComponent(hero.q.value)}`; });
  }
  window.addEventListener("hashchange", route);
  route();
})();
