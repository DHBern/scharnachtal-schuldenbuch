/* Schuldenbuch Scharnachtal. Kein Build, kein Framework; Aufbau und Gestaltung nach dem Viewer der Thuner Missiven. */
(() => {
  "use strict";
  const app = document.getElementById("app"), $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const store = { get(k, d) { try { return JSON.parse(localStorage.getItem("sch:" + k)) ?? d; } catch { return d; } }, set(k, v) { try { localStorage.setItem("sch:" + k, JSON.stringify(v)); } catch { /* privat */ } } };
  let B, byKey = new Map(), E = new Map(), Per = new Map(), Ort = new Map(), blatt = new Map(), osd = null, maps = [], cur = null;
  const VOL = { 336: "DQ 336", 337: "DQ 337" };
  const strip = (h) => h.replace(/<[^>]+>/g, "").replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&#x27;/g, "'").replace(/&quot;/g, '"');
  const norm = (s) => s.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/ß/g, "ss").replace(/[jy]/g, "i").replace(/v/g, "u");
  const oname = (o) => `${VOL[o.v]}, ${o.f ? "Blatt " + o.f : "Aufnahme " + o.p}`;
  const ohref = (o, e) => `#/b/${o.v}/${o.p}${e ? "/" + e : ""}`;
  const MON = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"];
  const dlabel = (e) => e.d ? `${+e.d.slice(8)}. ${MON[+e.d.slice(5, 7) - 1]} ${e.d.slice(0, 4)}` : e.y ? String(e.y) : "";
  const years = (y) => y ? (y[0] === y[1] ? y[0] : `${y[0]}–${y[1]}`) : "";
  const STATE = { struck: "durchgestrichen", open: "offen", index: "Verzeichnis" };
  const plural = (n, a, b) => `${n} ${n === 1 ? a : b}`;

  function nav(n) { document.querySelectorAll("[data-nav]").forEach((a) => a.classList.toggle("on", a.dataset.nav === n)); }
  function clean() { if (osd) { osd.destroy(); osd = null; } maps.forEach((m) => m.remove()); maps = []; cur = null; }

  /* ---------- Übersicht ---------- */
  function entryRow(e) {
    const o = E.get(e.id).o;
    return `<a class="row erow" href="${ohref(o, e.id)}"><span class="num">${esc(oname(o))}</span>
      <span><span class="who">${esc(e.t || "Eintrag")}</span>${e.r ? `<span class="reg">${esc(e.r)}</span>` : ""}</span>
      <span class="ext">${esc(dlabel(e))}${e.yw === "erschlossen" ? " (erschlossen)" : ""}</span></a>`;
  }
  function chart(list) {
    const c = {}; list.forEach((e) => { if (e.y && e.y < 1500) (c[e.y] ??= [0, 0])[e.st === "struck" ? 0 : 1]++; });
    const ys = Object.keys(c).map(Number); if (!ys.length) return "";
    const a = Math.min(...ys), z = Math.max(...ys), max = Math.max(...ys.map((y) => c[y][0] + c[y][1])), W = 720, H = 190, bw = Math.min(46, (W - 10) / (z - a + 1)), k = (H - 46) / max;
    let s = "";
    for (let y = a; y <= z; y++) {
      const n = c[y] ? c[y][0] + c[y][1] : 0, h = n * k, x = (y - a) * bw;
      s += `<g class="bar" tabindex="0" role="link" data-y="${y}"><title>${y}: ${plural(n, "Eintrag", "Einträge")}</title><rect class="hit" x="${x}" y="0" width="${bw}" height="${H}"/>${n ? `<rect class="b" x="${x + 3}" y="${H - 22 - h}" width="${bw - 6}" height="${h}" rx="2"/><text x="${x + bw / 2}" y="${H - 28 - h}">${n}</text>` : ""}<text class="yr" x="${x + bw / 2}" y="${H - 6}">${y}</text></g>`;
    }
    return `<svg class="years" viewBox="0 0 ${(z - a + 1) * bw} ${H}" role="img" aria-label="Datierte Einträge je Jahr">${s}</svg>`;
  }
  function home() {
    nav("buch");
    const real = [...E.values()].map((x) => x.e).filter((e) => e.t), top = [...B.persons].sort((a, b) => b.n - a.n).slice(0, 24);
    app.innerHTML = `<section class="intro"><h1>Das Schuldenbuch der Scharnachtal</h1>
      <p>Zwei schmale Hefte im Staatsarchiv Bern (DQ 336 und DQ 337), in denen ein Herr von Scharnachtal in den Jahren 1416 bis 1428 festhielt, wer ihm und wem er etwas schuldig war: Handwerker und Wirte in Thun, Leute von Oberhofen, Interlaken und Grindelwald, das Kloster, die eigenen Knechte und der Bruder. Jede Doppelseite trägt eine Blattnummer; links steht die Schuld, rechts gegenüber, was daran bezahlt wurde. Was erledigt war, strich er durch.</p>
      <p class="note-box">Umschrift, Regesten und Register sind maschinell erstellt (Claude Opus 5.6) und nicht von Hand geprüft. <a href="#/ueber">Wie das gemacht ist</a></p></section>
      <p class="chips stat"><span><b>${B.openings.filter((o) => o.sides.some((s) => s.e.length)).length}</b> beschriebene Aufnahmen</span><span><b>${real.length}</b> Einträge, <b>${real.filter((e) => e.st === "struck").length}</b> davon durchgestrichen</span><span><b>${B.persons.length}</b> Personen</span><span><b>${B.places.length}</b> Orte</span></p>
      <h2>Datierte Einträge je Jahr</h2><p class="small muted">${real.filter((e) => e.y).length} von ${real.length} Einträgen haben ein Jahr. Ein Klick zeigt die Einträge des Jahres. Nicht im Bild: ein <a href="#/suche?y=1529">Nachtrag von 1529</a>.</p>${chart(real)}
      <h2>Mit wem er am meisten zu tun hatte</h2><p class="chips">${top.map((p) => `<a href="#/person/${p.id}">${esc(p.name)} <span class="muted">${p.n}</span></a>`).join("")}</p>
      ${["337", "336"].map((v) => `<h2>${VOL[v]}</h2><div class="thumbs">${B.openings.filter((o) => o.v === v).map((o) => `<a href="${ohref(o)}"><img loading="lazy" src="thumbs/${o.k}.jpg" alt="${esc(oname(o))}" width="150" height="226"><span>${o.f ? "Blatt " + o.f : o.note ? esc(o.note) : "Aufnahme " + o.p}</span></a>`).join("")}</div>`).join("")}`;
    app.querySelectorAll(".bar").forEach((b) => { const go = () => { location.hash = `#/suche?y=${b.dataset.y}`; }; b.addEventListener("click", go); b.addEventListener("keydown", (ev) => ev.key === "Enter" && go()); });
  }

  /* ---------- Doppelseite ---------- */
  function linkIndex(h, o) {   /* «Sunggy 6» im Verzeichnis: die Zahl führt zum Blatt */
    const m = /^(.*?)(\d+)(<\/span>)?$/.exec(h); if (!m) return h;
    const t = blatt.get(o.v + "/" + m[2]);
    return t ? `${m[1]}<a class="bl" href="${ohref(t)}" title="Zu Blatt ${m[2]}">${m[2]}</a>${m[3] || ""}` : h;
  }
  function entryHtml(e, o, mode) {
    const g = e.g && E.get(e.g), back = o.sides.flatMap((s) => s.e).filter((x) => x.g === e.id);
    const lines = e.h.map((h, i) => {
      const n = e.n[i] || [], old = n.map((q) => o.old[q]).filter(Boolean).join(" ");
      const body = e.st === "index" ? linkIndex(h, o) : h;
      const alt = mode === "2019" && old && norm(old).replace(/[^a-z0-9ɉ]/g, "") !== norm(strip(h)).replace(/[^a-z0-9ɉ]/g, "") ? `<span class="alt">${esc(old)}</span>` : "";
      return `<span class="line" data-n="${n.join(",")}">${body || "&nbsp;"}${alt}</span>`;
    }).join("");
    return `<article class="ent-card ${e.st}" id="${e.id}">
      <header><h3>${esc(e.t || (e.st === "index" ? "Verzeichnis" : "Eintrag"))}</h3><span class="tag ${e.st}">${STATE[e.st] || e.st}</span></header>
      ${e.r ? `<p class="regest">${esc(e.r)}</p>` : ""}
      <div class="text">${lines}</div>
      <dl class="facts">
        ${e.y ? `<dt>Datum</dt><dd>${esc(dlabel(e))}${e.yw === "erschlossen" ? " (Jahr erschlossen)" : ""}${e.d && e.ds ? ` <span class="muted">«${esc(e.ds)}», julianisch berechnet</span>` : ""}</dd>` : ""}
        ${e.b ? `<dt>Beträge</dt><dd>${e.b.map((b) => esc(b.w || b.s)).join(" · ")}</dd>` : ""}
        ${e.w ? `<dt>Waren</dt><dd>${e.w.map((w) => `<a href="#/suche?w=${encodeURIComponent(w)}">${esc(w)}</a>`).join(", ")}</dd>` : ""}
        ${e.p ? `<dt>Personen</dt><dd>${e.p.map((p) => `<a class="per" href="#/person/${p}">${esc(Per.get(p).name)}</a>`).join(", ")}</dd>` : ""}
        ${e.o ? `<dt>Orte</dt><dd>${e.o.map((p) => `<a class="ort" href="#/ort/${p}">${esc(Ort.get(p).name)}</a>`).join(", ")}</dd>` : ""}
        ${e.wo ? `<dt>Worte</dt><dd>${e.wo.map((w) => `<i>${esc(w.w)}</i>: ${esc(w.e)}`).join("; ")}</dd>` : ""}
        ${g ? `<dt>Gegenrechnung zu</dt><dd><a href="${ohref(g.o, e.g)}">${esc(g.e.t || e.g)}</a></dd>` : ""}
        ${back.length ? `<dt>Gegenrechnung</dt><dd>${back.map((x) => `<a href="${ohref(o, x.id)}">${esc(x.t || x.id)}</a>`).join(", ")}</dd>` : ""}
      </dl></article>`;
  }
  function opening(v, p, eid) {
    const o = byKey.get(`${v}_${String(p).padStart(3, "0")}`); nav("buch");
    if (!o) { app.innerHTML = `<p>Diese Aufnahme gibt es nicht. <a href="#/">Zum Buch</a></p>`; return; }
    const i = B.openings.indexOf(o), L = B.openings[i - 1], N = B.openings[i + 1], hasOld = Object.keys(o.old).length > 0;
    const mode = hasOld && store.get("mode", "neu") === "2019" ? "2019" : "neu", ab = store.get("ab", true), side = { L: "Linke Seite", R: "Rechte Seite" };
    const body = o.sides.some((s) => s.e.length) ? o.sides.filter((s) => s.e.length).map((s) => `<h2 class="side">${side[s.s]}</h2>${s.e.map((e) => entryHtml(e, o, mode)).join("")}`).join("") : `<p class="empty">Auf dieser Aufnahme steht kein Eintrag.</p>`;
    app.innerHTML = `<div class="letter"><section class="pane textpane">
        <div class="lnav">${L ? `<a href="${ohref(L)}">← ${esc(oname(L))}</a>` : "<span></span>"}<a href="#/">Alle Blätter</a>${N ? `<a href="${ohref(N)}">${esc(oname(N))} →</a>` : "<span></span>"}</div>
        <h1>${esc(oname(o))}</h1><p class="small muted">Staatsarchiv Bern, ${VOL[o.v]}, Aufnahme ${o.p}${o.note ? " · " + esc(o.note) : ""}</p>
        <p class="tools"><label><input type="checkbox" id="ab" ${ab ? "checked" : ""}> aufgelöste Abkürzungen kursiv</label>${hasOld ? `<label><input type="checkbox" id="old" ${mode === "2019" ? "checked" : ""}> Abweichungen der Transkription von 2019 zeigen</label>` : ""}</p>
        <div id="reading" class="${ab ? "ab" : ""}">${body}</div></section>
      <section class="pane imgpane"><div id="osd" role="img" aria-label="Bild von ${esc(oname(o))}"></div><p class="small muted">Auf eine Zeile oder ins Bild zeigen verbindet Text und Bild.</p></section></div>`;
    $("ab").addEventListener("change", (ev) => { store.set("ab", ev.target.checked); $("reading").classList.toggle("ab", ev.target.checked); });
    $("old")?.addEventListener("change", (ev) => { store.set("mode", ev.target.checked ? "2019" : "neu"); const y = scrollY; clean(); opening(v, p); scrollTo(0, y); });
    cur = { o, prev: L && ohref(L), next: N && ohref(N) };
    image(o);
    $("reading").addEventListener("mouseover", (ev) => { const l = ev.target.closest(".line"); l && light(l); });
    $("reading").addEventListener("click", (ev) => { const l = ev.target.closest(".line"); if (l && !ev.target.closest("a")) { light(l); zoomTo(l); } });
    if (eid && $(eid)) { $(eid).classList.add("target"); $(eid).scrollIntoView({ block: "start" }); } else scrollTo(0, 0);
  }
  const box = (q) => { const x = q.filter((_, i) => i % 2 === 0), y = q.filter((_, i) => i % 2); return [Math.min(...x), Math.min(...y), Math.max(...x), Math.max(...y)]; };
  let marks = [];
  function light(l) {
    app.querySelectorAll(".line.hl").forEach((x) => x.classList.remove("hl")); marks.forEach((m) => osd && osd.removeOverlay(m)); marks = []; l.classList.add("hl");
    if (!osd || !osd.world.getItemCount()) return;
    l.dataset.n.split(",").filter(Boolean).forEach((n) => {
      const q = cur.o.rows[n]; if (!q) return; const [a, b, c, d] = box(q), el = document.createElement("div"); el.className = "row-hl";
      let pts = ""; for (let i = 0; i < q.length; i += 2) pts += `${q[i] - a},${q[i + 1] - b} `;
      el.innerHTML = `<svg viewBox="0 0 ${c - a} ${d - b}" preserveAspectRatio="none" aria-hidden="true"><polygon points="${pts}"/></svg>`;
      osd.addOverlay({ element: el, location: new OpenSeadragon.Rect(a / 1e4, b / 1e4, (c - a) / 1e4, (d - b) / 1e4) }); marks.push(el);
    });
  }
  function zoomTo(l) {
    const q = l.dataset.n.split(",").map((n) => cur.o.rows[n]).filter(Boolean).flat(); if (!q.length || !osd) return;
    const [a, b, c, d] = box(q), w = Math.max(c - a, 3000) * 1.2, h = Math.max((d - b) * 6, w * .4);
    osd.viewport.fitBoundsWithConstraints(new OpenSeadragon.Rect(((a + c) / 2 - w / 2) / 1e4, ((b + d) / 2 - h / 2) / 1e4, w / 1e4, h / 1e4));
  }
  function image(o) {
    if (!window.OpenSeadragon) { $("osd").innerHTML = `<p class="noimg">Der Bildbetrachter wurde nicht geladen.</p>`; return; }
    osd = OpenSeadragon({ id: "osd", prefixUrl: "https://cdnjs.cloudflare.com/ajax/libs/openseadragon/4.1.0/images/", tileSources: { type: "image", url: `img/${o.k}.jpg`, buildPyramid: false }, showNavigator: false, gestureSettingsMouse: { clickToZoom: false } });
    const me = osd; osd.addOnceHandler("open-failed", () => { if (osd === me) { osd.destroy(); osd = null; $("osd").innerHTML = `<p class="noimg">Das Bild konnte nicht geladen werden.</p>`; } });
    new OpenSeadragon.MouseTracker({ element: osd.canvas, moveHandler: (ev) => {
      if (!osd || !osd.world.getItemCount()) return;
      const p = osd.viewport.pointFromPixel(ev.position), x = p.x * 1e4, y = p.y * 1e4;
      for (const [n, q] of Object.entries(o.rows)) { const [a, b, c, d] = box(q); if (x >= a && x <= c && y >= b && y <= d) { const l = [...app.querySelectorAll(".line")].find((z) => z.dataset.n.split(",").includes(n)); if (l && !l.classList.contains("hl")) { light(l); } return; } }
    } });
    osd.addHandler("canvas-click", (ev) => { if (ev.quick) app.querySelector(".line.hl")?.scrollIntoView({ block: "center", behavior: "smooth" }); });
  }

  /* ---------- Register ---------- */
  const GR = { sicher: "sicher", wahrscheinlich: "wahrscheinlich", "möglich": "möglich" };
  const links = (r) => (r.links || []).map((l) => `<div class="row cand"><span class="grade ${l.grade === "möglich" ? "moeglich" : l.grade}">${l.fam ? "Familie" : GR[l.grade]}</span><span><b>${esc(l.label)}</b>${l.src ? ` <span class="muted small">${esc(l.src)}</span>` : ""}${l.why ? `<span class="reg">${esc(l.why)}</span>` : ""}</span><span class="ext">${l.url.map((u) => `<a href="${esc(u[1])}" target="_blank" rel="noopener">${esc(u[0])} ↗</a>`).join(" ")}</span></div>`).join("");
  const hit = (r, q) => q.split(/\s+/).every((w) => r._s.includes(w));
  function persons() {
    nav("personen");
    app.innerHTML = `<section class="intro"><h1>Personen</h1><p>${B.persons.length} Personen, Gruppen und Institutionen, die im Buch genannt sind. Die Nennungen hat ein Sprachmodell zusammengeführt; bei blossen Vornamen bleibt offen, ob zwei Einträge dieselbe Person meinen.</p></section>
      <div class="filters"><input id="q" type="search" placeholder="Name, Beruf, Ort" aria-label="Personen suchen"><label><input type="checkbox" id="lk"> nur mit Verknüpfung</label><select id="so" aria-label="Sortierung"><option value="a">alphabetisch</option><option value="n">nach Zahl der Einträge</option></select><span id="c" class="muted small"></span></div><div class="list" id="l"></div>`;
    const draw = () => {
      const q = norm($("q").value.trim()); let R = B.persons.filter((r) => (!q || hit(r, q)) && (!$("lk").checked || r.links));
      if ($("so").value === "n") R = [...R].sort((a, b) => b.n - a.n); $("c").textContent = plural(R.length, "Eintrag", "Einträge");
      $("l").innerHTML = R.map((r) => `<a class="row" href="#/person/${r.id}"><span class="num">${r.n}</span><span><span class="who">${esc(r.sort || r.name)}</span> <span class="muted small">${years(r.y)}</span><span class="reg">${esc([r.taetigkeit, r.ort].filter(Boolean).join(", "))}${r.notiz ? (r.taetigkeit || r.ort ? " · " : "") + esc(r.notiz) : ""}</span></span><span class="ext">${r.links ? `<span class="grade ${r.links[0].grade === "möglich" ? "moeglich" : r.links[0].grade}">${r.links[0].fam ? "Familie" : r.links[0].grade}</span>` : ""}</span></a>`).join("");
    };
    ["q", "lk", "so"].forEach((i) => $(i).addEventListener("input", draw)); draw();
  }
  const entriesOf = (r, k) => [...E.values()].map((x) => x.e).filter((e) => (e[k] || []).includes(r.id)).sort((a, b) => (a.y || 9999) - (b.y || 9999) || (a.d || "9").localeCompare(b.d || "9"));
  function person(id) {
    nav("personen"); const r = Per.get(id); if (!r) { app.innerHTML = `<p>Diesen Eintrag gibt es nicht. <a href="#/personen">Alle Personen</a></p>`; return; }
    const es = entriesOf(r, "p"), co = {}; es.filter((e) => e.st !== "index").forEach((e) => e.p.forEach((p) => { if (p !== id) co[p] = (co[p] || 0) + 1; }));
    app.innerHTML = `<section class="entry"><p class="small muted"><a href="#/personen">← Personen</a></p><h1>${esc(r.name)}</h1><p class="muted">${[r.taetigkeit, r.ort, years(r.y), plural(es.length, "Eintrag", "Einträge")].filter(Boolean).map(esc).join(" · ")}</p>${r.notiz ? `<p>${esc(r.notiz)}</p>` : ""}
      ${r.f ? `<h2>Schreibungen</h2><p class="chips">${r.f.map((f) => `<span><i>${esc(f)}</i></span>`).join("")}</p>` : ""}
      <h2>Anderswo</h2>${r.links ? `<div class="list">${links(r)}</div>` : `<p class="muted">Keine passende Person in Vernetzte Vormoderne oder im HLS gefunden.</p>`}
      ${Object.keys(co).length ? `<h2>Zusammen genannt mit</h2><p class="chips">${Object.entries(co).sort((a, b) => b[1] - a[1]).slice(0, 20).map(([p, n]) => `<a href="#/person/${p}">${esc(Per.get(p).name)} <span class="muted">${n}</span></a>`).join("")}</p>` : ""}
      <h2>Einträge</h2><div class="list">${es.map(entryRow).join("")}</div></section>`; scrollTo(0, 0);
  }
  function map(el, R, opt) {
    if (!window.L) { el.innerHTML = `<p class="noimg">Die Karte wurde nicht geladen.</p>`; return; }
    const m = L.map(el, { scrollWheelZoom: false }); maps.push(m);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 18, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' }).addTo(m);
    R.forEach((r) => L.circleMarker([r.lat, r.lon], { radius: Math.min(20, 5 + Math.sqrt(r.n) * 1.8), className: `lf-place${r.sicher === "sicher" ? "" : " poss"}`, weight: 1.5, fillOpacity: r.sicher === "sicher" ? .45 : .15 }).bindTooltip(`${esc(r.name)} · ${plural(r.n, "Eintrag", "Einträge")}`).on("click", () => { if (!opt) location.hash = `#/ort/${r.id}`; }).addTo(m));
    if (opt) m.setView([R[0].lat, R[0].lon], 11);
    else { const near = R.filter((r) => Math.abs(r.lat - 46.75) < .35 && Math.abs(r.lon - 7.65) < .6); m.fitBounds(L.latLngBounds((near.length ? near : R).map((r) => [r.lat, r.lon])), { padding: [24, 24] }); }
  }
  function places() {
    nav("orte"); const g = B.places.filter((r) => r.lat != null);
    app.innerHTML = `<section class="intro"><h1>Orte</h1><p>${B.places.length} Orte, Fluren und Gebäude; ${g.length} liegen auf der Karte. Gestrichelt sind Orte, deren Bestimmung nicht sicher ist.</p></section><div id="map" class="ovmap" role="region" aria-label="Karte der Orte"></div>
      <div class="filters"><input id="q" type="search" placeholder="Ort" aria-label="Orte suchen"><span id="c" class="muted small"></span></div><div class="list" id="l"></div>`;
    const draw = () => { const q = norm($("q").value.trim()), R = B.places.filter((r) => !q || hit(r, q)); $("c").textContent = plural(R.length, "Ort", "Orte");
      $("l").innerHTML = R.map((r) => `<a class="row" href="#/ort/${r.id}"><span class="num">${r.n}</span><span><span class="who">${esc(r.name)}</span>${r.bei ? ` <span class="muted small">${esc(r.bei)}</span>` : ""}<span class="reg">${esc((r.f || []).slice(0, 6).join(", "))}</span></span><span class="ext">${r.sicher !== "sicher" ? `<span class="grade moeglich">${esc(r.sicher || "unsicher")}</span>` : ""}</span></a>`).join(""); };
    $("q").addEventListener("input", draw); draw(); if (g.length) map($("map"), g);
  }
  function placeView(id) {
    nav("orte"); const r = Ort.get(id); if (!r) { app.innerHTML = `<p>Diesen Ort gibt es nicht. <a href="#/orte">Alle Orte</a></p>`; return; }
    const es = entriesOf(r, "o");
    app.innerHTML = `<section class="entry"><p class="small muted"><a href="#/orte">← Orte</a></p><h1>${esc(r.name)}</h1><p class="muted">${[r.bei, r.art !== "ort" && r.art, r.sicher !== "sicher" && `Bestimmung ${r.sicher}`, plural(es.length, "Eintrag", "Einträge")].filter(Boolean).map(esc).join(" · ")}</p>${r.notiz ? `<p>${esc(r.notiz)}</p>` : ""}
      ${r.f ? `<h2>Schreibungen</h2><p class="chips">${r.f.map((f) => `<span><i>${esc(f)}</i></span>`).join("")}</p>` : ""}${r.lat != null ? `<div id="map" class="emap"></div>` : ""}
      <h2>Anderswo</h2>${r.links ? `<div class="list">${links(r)}</div>` : `<p class="muted">Kein passender Ort in Vernetzte Vormoderne gefunden.</p>`}<h2>Einträge</h2><div class="list">${es.map(entryRow).join("")}</div></section>`;
    if (r.lat != null) map($("map"), [r], true); scrollTo(0, 0);
  }

  /* ---------- Suche ---------- */
  function search(P) {
    nav("suche"); const es = [...E.values()].map((x) => x.e).filter((e) => e.t || e.st === "index"), cnt = (f) => { const c = {}; es.forEach((e) => [].concat(f(e) || []).forEach((v) => { c[v] = (c[v] || 0) + 1; })); return Object.entries(c); };
    const opt = (L, s) => L.map(([v, n]) => `<option value="${esc(v)}" ${v === s ? "selected" : ""}>${esc(v)} (${n})</option>`).join("");
    app.innerHTML = `<h1>Suche</h1><div class="filters"><input id="q" type="search" value="${esc(P.get("q") || "")}" placeholder="Wort in Umschrift oder Regest" aria-label="Suchwort">
      <select id="y" aria-label="Jahr"><option value="">alle Jahre</option>${opt(cnt((e) => e.y).sort((a, b) => a[0] - b[0]), P.get("y"))}</select>
      <select id="a" aria-label="Art"><option value="">alle Arten</option>${opt(cnt((e) => e.a).sort((a, b) => b[1] - a[1]), P.get("a"))}</select>
      <select id="w" aria-label="Ware"><option value="">alle Waren</option>${opt(cnt((e) => e.w).sort((a, b) => b[1] - a[1]), P.get("w"))}</select>
      <select id="s" aria-label="Zustand"><option value="">offen und durchgestrichen</option><option value="open">nur offen</option><option value="struck">nur durchgestrichen</option></select><span id="c" class="muted small"></span></div>
      <p class="small muted">Die Suche gleicht j, y und i sowie u und v aus und übergeht Zeichen über den Buchstaben.</p><div class="list" id="l"></div>`;
    $("s").value = P.get("s") || "";
    const draw = () => {
      const v = Object.fromEntries(["q", "y", "a", "w", "s"].map((k) => [k, $(k).value])), q = norm(v.q.trim()).split(/\s+/).filter(Boolean);
      const u = new URLSearchParams(Object.entries(v).filter(([, x]) => x)).toString(); history.replaceState(null, "", "#/suche" + (u ? "?" + u : ""));
      const R = es.filter((e) => q.every((w) => e._s.includes(w)) && (!v.y || String(e.y) === v.y) && (!v.a || e.a === v.a) && (!v.w || (e.w || []).includes(v.w)) && (!v.s || e.st === v.s));
      $("c").textContent = plural(R.length, "Eintrag", "Einträge"); $("l").innerHTML = R.map(entryRow).join("") || `<p class="empty">Kein Eintrag passt. Ein kürzerer Wortteil findet mehr Schreibungen.</p>`;
    };
    ["q", "y", "a", "w", "s"].forEach((k) => $(k).addEventListener("input", draw)); draw();
  }
  async function about() { nav("ueber"); const r = await fetch("ueber.html"); app.innerHTML = `<section class="about">${await r.text()}</section>`; }

  function route() {
    clean(); const [path, qs] = location.hash.replace(/^#\/?/, "").split("?"), a = path.split("/").map(decodeURIComponent);
    if (a[0] === "b") opening(a[1], a[2], a[3]); else if (a[0] === "personen") persons(); else if (a[0] === "person") person(a[1]);
    else if (a[0] === "orte") places(); else if (a[0] === "ort") placeView(a[1]); else if (a[0] === "suche") search(new URLSearchParams(qs)); else if (a[0] === "ueber") about(); else home();
  }
  addEventListener("keydown", (ev) => { if (!cur || ev.target.closest("input,select,#osd") || ev.metaKey || ev.ctrlKey || ev.altKey) return; const h = ev.key === "ArrowLeft" ? cur.prev : ev.key === "ArrowRight" ? cur.next : null; if (h) location.hash = h; });
  fetch("data/book.json").then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }).then((j) => {
    B = j;
    B.openings.forEach((o) => { byKey.set(o.k, o); if (o.f) blatt.set(o.v + "/" + o.f, o); o.sides.forEach((s) => s.e.forEach((e) => { E.set(e.id, { e, o }); e._s = norm(e.h.map(strip).join(" ") + " " + (e.t || "") + " " + (e.r || "")); })); });
    B.persons.forEach((r) => { Per.set(r.id, r); r._s = norm([r.name, r.sort, r.taetigkeit, r.ort, ...(r.f || [])].filter(Boolean).join(" ")); });
    B.places.forEach((r) => { Ort.set(r.id, r); r._s = norm([r.name, r.bei, ...(r.f || [])].filter(Boolean).join(" ")); });
    addEventListener("hashchange", route); route();
  }).catch((e) => { app.innerHTML = `<p>Die Daten konnten nicht geladen werden (${esc(e.message)}).</p>`; });
})();
