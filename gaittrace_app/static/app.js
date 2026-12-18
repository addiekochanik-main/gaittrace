/* GaitTrace platform — single-page interface (no build step). */
"use strict";

// ---------------------------------------------------------------- state
const S = {
  cfg: null,
  state: null,
  clockOffset: 0,          // server_time - local time (s)
  live: [],                // [seq, ts, ax, ay, az, gx, gy, gz, host, cond, rec, gap]
  liveMax: 520,
  ws: null,
  wsOk: false,
  view: null,              // { cleanup, onState, onSamples }
  pid: localStorage.getItem("gt_pid") || "P01",
  stype: localStorage.getItem("gt_stype") || "experimental",
};

const COND_COLOR = {
  normal: "#70f3c1", slow: "#5b9dff", brisk: "#ff7b87",
  standing: "#ffd27a", transition: "#b6a0ff", unlabeled: "#7d89a6",
};
const AX = { x: "#ff7b87", y: "#70f3c1", z: "#78e6ff" };
const MAG = { a: "#f1f5ff", g: "#b6a0ff" };
const PTINT = { P01: "var(--pink)", P02: "var(--sky)", HW: "var(--butter)" };

const $ = (sel, el = document) => el.querySelector(sel);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const condLabel = (id) => (S.cfg?.conditions.find((c) => c.id === id) || { label: id }).label;
const condShort = (id) => (S.cfg?.conditions.find((c) => c.id === id) || { short: id }).short;
const pLabel = (id) => id === "HW" ? "Hardware validation" : (S.cfg?.participants.find((p) => p.id === id)?.label || id);
const serverNow = () => Date.now() / 1000 + S.clockOffset;

function fmtDur(s) {
  if (s == null || !isFinite(s)) return "—";
  s = Math.max(0, s);
  const m = Math.floor(s / 60), sec = Math.floor(s % 60);
  return m >= 60 ? `${Math.floor(m / 60)}:${String(m % 60).padStart(2, "0")}:${String(sec).padStart(2, "0")}`
    : `${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}`;
}
function fmtDate(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric" }) + " · " +
    d.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });
}
const fmt = (v, d = 2) => (v == null || !isFinite(v) ? "—" : Number(v).toFixed(d));
function alpha(hex, a) {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`;
}
function toast(msg) {
  const t = $("#toast");
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(t._h);
  t._h = setTimeout(() => t.classList.remove("show"), 2600);
}

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
  return data;
}

// ---------------------------------------------------------------- icons
const I = {
  home: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="3" width="7" height="7" rx="2"/><rect x="3" y="14" width="7" height="7" rx="2"/><rect x="14" y="14" width="7" height="7" rx="2"/></svg>',
  rec: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="3.5" fill="currentColor"/></svg>',
  list: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M8 6h12M8 12h12M8 18h12"/><circle cx="4" cy="6" r="1"/><circle cx="4" cy="12" r="1"/><circle cx="4" cy="18" r="1"/></svg>',
  people: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="9" cy="8" r="3.2"/><path d="M3 19c.8-3.2 3.2-5 6-5s5.2 1.8 6 5"/><circle cx="17" cy="9" r="2.4"/><path d="M16 14.2c2.4.2 4.2 1.8 4.8 4.8"/></svg>',
  chart: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M3 20h18"/><path d="M4 15l4-5 4 3 4-7 4 4"/></svg>',
};
const NAV = [
  ["overview", "Overview", I.home], ["record", "Record", I.rec], ["sessions", "Sessions", I.list],
  ["participants", "Participants", I.people], ["analysis", "Analysis", I.chart],
];
function renderNav(active) {
  const html = NAV.map(([id, label, ic]) =>
    `<a href="#/${id}" class="${active === id ? "active" : ""}">${ic}<span>${label}</span></a>`).join("");
  $("#nav").innerHTML = html;
  $("#tabbar").innerHTML = NAV.map(([id, label, ic]) =>
    `<a href="#/${id}" class="${active === id ? "active" : ""}">${ic}<span>${label === "Participants" ? "People" : label}</span></a>`).join("");
}

// ---------------------------------------------------------------- websocket
function connectWS() {
  const proto = location.protocol === "https:" ? "wss" : "ws";
  const ws = new WebSocket(`${proto}://${location.host}/ws`);
  S.ws = ws;
  ws.onopen = () => { S.wsOk = true; updateChrome(); };
  ws.onclose = () => {
    S.wsOk = false; updateChrome();
    setTimeout(connectWS, 1500);
  };
  ws.onmessage = (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.type === "state") {
      S.state = msg;
      S.clockOffset = msg.server_time - Date.now() / 1000;
      updateChrome();
      S.view?.onState?.(msg);
    } else if (msg.type === "samples") {
      if (msg.backfill) S.live = [];
      for (const r of msg.rows) {
        const last = S.live[S.live.length - 1];
        if (last && r[1] <= last[1]) {
          if (last[1] - r[1] > 5000) S.live = [];  // device clock restarted (reboot)
          else continue;                           // already have this sample
        }
        S.live.push(r);
      }
      if (S.live.length > S.liveMax) S.live.splice(0, S.live.length - S.liveMax);
      S.view?.onSamples?.();
    }
  };
  clearInterval(S._ping);
  S._ping = setInterval(() => { if (ws.readyState === 1) ws.send("ping"); }, 15000);
}

function connInfo(st = S.state) {
  if (!S.wsOk) return { cls: "bad", text: "Server offline" };
  const c = st?.connection;
  if (!c || !c.mode) return { cls: "", text: "Wearable not connected" };
  const sim = c.mode === "simulated";
  if (c.state === "streaming") {
    const stale = c.last_packet_age_s != null && c.last_packet_age_s > 2;
    if (stale) return { cls: "warn", text: "No data for " + Math.round(c.last_packet_age_s) + " s" };
    return { cls: "ok", text: sim ? "Demo stream (simulated)" : "GaitTrace-V2 streaming" };
  }
  if (["scanning", "connecting", "reconnecting"].includes(c.state))
    return { cls: "warn", text: c.state[0].toUpperCase() + c.state.slice(1) + "…" };
  if (c.state === "error") return { cls: "bad", text: "Bluetooth error" };
  return { cls: "", text: "Wearable not connected" };
}

function updateChrome() {
  const ci = connInfo();
  $("#side-dot").className = "dot " + ci.cls;
  $("#side-conn").textContent = ci.text;
  const r = S.state?.recording;
  $("#side-rec").innerHTML = r
    ? `<div class="side-status"><span class="dot rec"></span>Recording · ${esc(r.participant_id)}</div>` : "";
}

// ---------------------------------------------------------------- charts
const AXIS = (label) => ({
  stroke: "#9ba9c6", font: "10.5px DM Mono, ui-monospace, monospace", labelFont: "11px DM Sans, system-ui",
  grid: { stroke: "rgba(157,181,255,.08)", width: 1 }, ticks: { show: false }, label, labelSize: label ? 18 : 0, size: 42,
});

function shadePlugin(getSegs, extra) {
  return {
    hooks: {
      drawClear: (u) => {
        const segs = getSegs() || [];
        const { ctx } = u;
        const { left, top, width, height } = u.bbox;
        ctx.save();
        for (const s of segs) {
          let x0 = u.valToPos(s.start, "x", true), x1 = u.valToPos(s.end, "x", true);
          x0 = Math.max(left, x0); x1 = Math.min(left + width, x1);
          if (x1 <= x0) continue;
          ctx.fillStyle = alpha(COND_COLOR[s.condition] || "#b2aba1", s.condition === "unlabeled" ? 0.05 : 0.13);
          ctx.fillRect(x0, top, x1 - x0, height);
        }
        ctx.restore();
      },
      ...(extra || {}),
    },
  };
}

function makeChart(el, { series, height = 190, getSegs, live = false, sync, yLabel, xLabel = "s", extraHooks, yRange }) {
  const width = Math.max(260, el.clientWidth || 600);
  const opts = {
    width, height,
    padding: [10, 10, 0, 0],
    scales: {
      x: { time: false, ...(live ? { range: (u, mn, mx) => (mx == null ? [0, 20] : [mx - 20, mx]) } : {}) },
      y: yRange ? { range: yRange } : {},
    },
    series: [{ label: "t" }, ...series.map((s) => ({ label: s.label, stroke: s.color, width: s.width || 1.6, points: { show: s.points || false, size: 5, fill: s.color }, spanGaps: false, dash: s.dash }))],
    axes: [AXIS(xLabel === "s" ? "" : xLabel), AXIS(yLabel)],
    legend: { show: false },
    cursor: { drag: { x: !live, y: false }, sync: sync ? { key: sync } : undefined, points: { size: 6 } },
    plugins: [shadePlugin(getSegs || (() => []), extraHooks)],
  };
  const empty = [[], ...series.map(() => [])];
  const u = new uPlot(opts, empty, el);
  const ro = new ResizeObserver(() => {
    const w = el.clientWidth;
    if (w && Math.abs(w - u.width) > 2) u.setSize({ width: w, height });
  });
  ro.observe(el);
  u._ro = ro;
  return u;
}
function destroyCharts(list) { for (const u of list) { u?._ro?.disconnect(); u?.destroy(); } }

function legendHTML(items) {
  return `<div class="legend">${items.map(([c, l]) => `<span><i style="background:${c}"></i>${esc(l)}</span>`).join("")}</div>`;
}
function readouts(items, unit) {
  return `<div class="legend">${items.map(([c, l, k]) => `<span><i style="background:${c}"></i>${esc(l)} <span class="rd" data-rd="${k}">—</span></span>`).join("")}<span class="muted">${esc(unit)}</span></div>`;
}
function condLegend(ids) {
  return `<div class="legend">${(ids || Object.keys(COND_COLOR)).map((id) =>
    `<span><span class="swatch" style="--cc:${COND_COLOR[id]}"></span>${esc(condShort(id))}</span>`).join("")}</div>`;
}

function segmentsFromRows(rows, xOf) {
  const segs = [];
  let cur = null;
  for (const r of rows) {
    const x = xOf(r);
    if (!cur || cur.condition !== r[9]) {
      if (cur) cur.end = x;
      cur = { condition: r[9], start: x, end: x };
      segs.push(cur);
    } else cur.end = x;
  }
  return segs;
}

function winCard(title, tint, body, right = "") {
  return `<section class="card win fade-in"><div class="win-bar" style="--tint:${tint}">${esc(title)}${right}</div><div class="win-body">${body}</div></section>`;
}

function timelineBar(segs, total) {
  if (!segs.length || !total) return `<div class="timeline"></div>`;
  return `<div class="timeline">${segs.map((s) =>
    `<div title="${esc(condLabel(s.condition))}: ${fmt(s.start, 1)}–${fmt(s.end, 1)} s" style="width:${Math.max(0.3, (s.end - s.start) / total * 100)}%;background:${COND_COLOR[s.condition] || "#ccc"}"></div>`).join("")}</div>`;
}

// ---------------------------------------------------------------- live chart set
function liveChartSet(container, { compact = false } = {}) {
  container.innerHTML = compact
    ? `<div class="chart" data-c="mag"></div>${legendHTML([[MAG.g, "Gyro magnitude (°/s)"]])}`
    : `
    <div class="grid g-2">
      <div>${readouts([[AX.x, "aX", "ax"], [AX.y, "aY", "ay"], [AX.z, "aZ", "az"]], "g")}<div class="chart" data-c="acc"></div><div class="small muted">Acceleration (g)</div></div>
      <div>${readouts([[AX.x, "gX", "gx"], [AX.y, "gY", "gy"], [AX.z, "gZ", "gz"]], "°/s")}<div class="chart" data-c="gyr"></div><div class="small muted">Angular velocity (°/s)</div></div>
      <div>${readouts([[MAG.a, "|a|", "am"]], "g")}<div class="chart" data-c="am"></div><div class="small muted">Acceleration magnitude (g)</div></div>
      <div>${readouts([[MAG.g, "|ω|", "gm"]], "°/s")}<div class="chart" data-c="gm"></div><div class="small muted">Gyroscope magnitude (°/s)</div></div>
    </div>`;
  let segs = [];
  const getSegs = () => segs;
  const h = compact ? 200 : 170;
  const charts = {};
  if (compact) {
    charts.gm = makeChart($('[data-c="mag"]', container), { series: [{ label: "|ω|", color: MAG.g, width: 2 }], height: h, getSegs, live: true });
  } else {
    charts.acc = makeChart($('[data-c="acc"]', container), { series: [{ label: "aX", color: AX.x }, { label: "aY", color: AX.y }, { label: "aZ", color: AX.z }], height: h, getSegs, live: true });
    charts.gyr = makeChart($('[data-c="gyr"]', container), { series: [{ label: "gX", color: AX.x }, { label: "gY", color: AX.y }, { label: "gZ", color: AX.z }], height: h, getSegs, live: true });
    charts.am = makeChart($('[data-c="am"]', container), { series: [{ label: "|a|", color: MAG.a, width: 1.8 }], height: h - 30, getSegs, live: true });
    charts.gm = makeChart($('[data-c="gm"]', container), { series: [{ label: "|ω|", color: MAG.g, width: 1.8 }], height: h - 30, getSegs, live: true });
  }
  let pending = false;
  function update() {
    if (pending) return;
    pending = true;
    requestAnimationFrame(() => {
      pending = false;
      const rows = S.live;
      if (!rows.length) return;
      const t0 = rows[0][1];
      const xOf = (r) => (r[1] - t0) / 1000;
      const x = rows.map(xOf);
      segs = segmentsFromRows(rows, xOf);
      const col = (i) => rows.map((r) => r[i]);
      const am = rows.map((r) => Math.hypot(r[2], r[3], r[4]));
      const gm = rows.map((r) => Math.hypot(r[5], r[6], r[7]));
      const L = rows[rows.length - 1];
      const vals = { ax: [L[2], 3], ay: [L[3], 3], az: [L[4], 3], gx: [L[5], 1], gy: [L[6], 1], gz: [L[7], 1], am: [am[am.length - 1], 3], gm: [gm[gm.length - 1], 1] };
      container.querySelectorAll("[data-rd]").forEach((n) => { const [v, d] = vals[n.dataset.rd]; n.textContent = (v >= 0 ? "+" : "") + v.toFixed(d); });
      if (charts.acc) charts.acc.setData([x, col(2), col(3), col(4)]);
      if (charts.gyr) charts.gyr.setData([x, col(5), col(6), col(7)]);
      if (charts.am) charts.am.setData([x, am]);
      charts.gm.setData([x, gm]);
    });
  }
  update();
  return { update, destroy: () => destroyCharts(Object.values(charts)) };
}

// ======================================================================
// Views
// ======================================================================
const views = {};

// ---------------------------------------------------------------- overview
views.overview = async (el) => {
  const sessions = await api("/api/sessions");
  const real = sessions.filter((s) => s.kind === "platform" && !s.simulated);
  const byP = (p) => real.filter((s) => s.participant_id === p).length;
  const recentPlatform = sessions.filter((s) => s.kind === "platform");
  const legacyCount = sessions.filter((s) => s.kind === "legacy").length;

  el.innerHTML = `
  <div class="topbar">
    <div>
      <h1>Overview</h1>
      <div class="sub mono small">P01 ${byP("P01")} sessions · P02 ${byP("P02")} sessions · ${legacyCount} hardware-validation files</div>
    </div>
    <div class="right"><a class="btn dark" href="#/record">${I.rec.replace("<svg", '<svg width="17" height="17"')} Open recorder</a></div>
  </div>
  <div class="grid g-4" id="tiles"></div>
  <div class="grid g-main" style="margin-top:16px">
    <div class="stack">
      <div id="hero"></div>
      <section class="card card-pad fade-in">
        <div class="card-head"><h3>Recent sessions</h3><div class="right"><a class="btn sm ghost" href="#/sessions">Show all</a></div></div>
        <div class="list" id="recent"></div>
      </section>
    </div>
    <div class="stack">
      <section class="card card-pad hide-m" id="qrcard"></section>
      <section class="card card-pad fade-in">
        <div class="card-head"><h3>Device</h3></div>
        <dl class="kv">
          <dt>Board</dt><dd>XIAO nRF52840 Sense</dd>
          <dt>BLE name</dt><dd>${esc(S.cfg.protocol.device_name)}</dd>
          <dt>TX char</dt><dd>${esc(S.cfg.protocol.tx_uuid)}</dd>
          <dt>Packet</dt><dd>${esc(S.cfg.protocol.format)}, 20 bytes</dd>
          <dt>Scaling</dt><dd>÷1000 → g, ÷10 → °/s</dd>
          <dt>Interval</dt><dd>60 ms (~16.4 Hz)</dd>
          <dt>Calibration</dt><dd>gyro bias, analysis only</dd>
        </dl>
      </section>

    </div>
  </div>`;

  const tiles = $("#tiles", el);
  function spark() {
    const rows = S.live.slice(-90);
    if (rows.length < 5) return "";
    const v = rows.map((r) => Math.hypot(r[5], r[6], r[7]));
    const mx = Math.max(...v, 1);
    const pts = v.map((y, i) => `${(i / (v.length - 1) * 100).toFixed(1)},${(38 - y / mx * 34).toFixed(1)}`).join(" ");
    return `<svg class="spark" viewBox="0 0 100 40" preserveAspectRatio="none"><polyline points="${pts}" fill="none" stroke="#70f3c1" stroke-width="1.4" vector-effect="non-scaling-stroke"/></svg>`;
  }
  function renderTiles() {
    const st = S.state, ci = connInfo(st), r = st?.recording, c = st?.connection;
    tiles.innerHTML = `
      <div class="tile tint-sage"><div class="label">Wearable</div>
        <div class="big" style="font-size:20px;margin-top:14px"><span class="dot ${ci.cls}" style="display:inline-block;margin-right:8px;vertical-align:middle"></span>${esc(ci.text)}</div>
        <div class="meta mono">${c?.state === "streaming" ? `${fmt(c.live_rate_hz, 2)} Hz · ${c.received} packets` : "—"}</div>${c?.state === "streaming" ? spark() : ""}</div>
      <div class="tile tint-pink"><div class="label">Recording</div>
        <div class="big mono" id="ov-timer">${r ? fmtDur(serverNow() - r.started_unix) : "Idle"}</div>
        <div class="meta">${r ? `${esc(r.session_type)} · ${r.stats.samples} samples${r.source === "simulated" ? " · SIMULATED" : ""}` : "Nothing is being saved"}</div></div>
      <div class="tile tint-butter"><div class="label">Active participant</div>
        <div class="big">${esc(r ? r.participant_id : S.pid)}</div>
        <div class="meta">${esc(pLabel(r ? r.participant_id : S.pid))}</div></div>
      <div class="tile tint-sky"><div class="label">Sessions</div>
        <div class="big">${real.length}</div>
        <div class="meta">${real[0] ? "Last: " + fmtDate(real[0].started_at) : "No participant recordings yet"}</div></div>`;
  }
  renderTiles();

  // hero: live chart if streaming, else most recent recording
  const hero = $("#hero", el);
  let live = null, staticCharts = [];
  async function renderHero() {
    const streaming = S.state?.connection?.state === "streaming";
    if (streaming && !live) {
      destroyCharts(staticCharts); staticCharts = [];
      const sim = S.state.connection.mode === "simulated";
      hero.innerHTML = winCard(sim ? "Live motion · SIMULATED demo data" : "Live motion · GaitTrace-V2", sim ? "var(--simtint)" : "var(--sage)",
        `<div id="ov-live"></div><div style="margin-top:8px">${condLegend()}</div>`);
      live = liveChartSet($("#ov-live", hero), { compact: true });
    } else if (!streaming && (live || !hero.innerHTML)) {
      live?.destroy(); live = null;
      const latest = recentPlatform[0] || sessions[0];
      if (!latest) { hero.innerHTML = winCard("Motion", "var(--lilac)", `<div class="empty">No recordings yet.</div>`); return; }
      hero.innerHTML = winCard(`Most recent recording · ${latest.session_id}`, "var(--lilac)",
        `<div id="ov-last" class="chart"></div><div class="row" style="margin-top:8px;justify-content:space-between">${condLegend()}<a class="btn sm ghost" href="#/session/${encodeURIComponent(latest.session_id)}">Open</a></div>`);
      const d = await api(`/api/sessions/${encodeURIComponent(latest.session_id)}`);
      const u = makeChart($("#ov-last", hero), { series: [{ label: "|ω|", color: MAG.g, width: 1.8 }], height: 200, getSegs: () => d.segments });
      u.setData([d.t, d.gmag]);
      staticCharts.push(u);
    }
  }
  await renderHero();

  $("#recent", el).innerHTML = sessions.slice(0, 6).map(sessionListItem).join("") || `<div class="empty">No sessions</div>`;

  const qr = $("#qrcard", el);
  if (S.cfg.phone_url && typeof qrcode === "function") {
    const q = qrcode(0, "M"); q.addData(S.cfg.phone_url); q.make();
    qr.innerHTML = `<div class="card-head"><h3>Open on your phone</h3></div>
      <div class="row" style="align-items:flex-start;flex-wrap:nowrap">
        <div class="qr">${q.createSvgTag({ cellSize: 4, margin: 0, scalable: true })}</div>
        <div class="small" style="color:var(--ink-2)">Join the same Wi-Fi or personal hotspot as this Mac, then scan with the iPhone Camera. The link contains a private access key.</div>
      </div>`;
  } else {
    qr.innerHTML = `<div class="card-head"><h3>Phone access</h3></div><div class="small muted">Phone access is off (server started with --local) or no network was found.</div>`;
  }

  return {
    onState: () => { renderTiles(); renderHero(); },
    onSamples: () => live?.update(),
    cleanup: () => { live?.destroy(); destroyCharts(staticCharts); },
  };
};

function sessionListItem(s) {
  const st = s.stats || {};
  const tint = s.simulated ? "var(--simtint)" : (PTINT[s.participant_id] || "var(--lilac)");
  return `<a class="list-item" href="#/session/${encodeURIComponent(s.session_id)}">
    <div class="ic" style="background:${tint}">${esc(s.participant_id)}</div>
    <div style="min-width:0"><div class="t1">${esc(s.kind === "legacy" ? s.session_id.replace(/^legacy__/, "").replace(/__/g, "/") : s.session_id)}</div>
      <div class="t2">${fmtDate(s.started_at)} · ${esc(s.session_type)}${s.simulated ? " · simulated" : ""}</div></div>
    <div class="pill mono">${fmtDur(st.duration_device_s)}</div></a>`;
}

// ---------------------------------------------------------------- record
views.record = async (el) => {
  const conds = S.cfg.conditions;
  el.innerHTML = `
  <div class="topbar">
    <div><h1>Live recording</h1><div class="sub">Data is saved only between Start and Stop. The Mac keeps recording if this screen locks.</div></div>
  </div>
  <div id="simbanner"></div>
  <div class="telemetry" id="telem"></div>
  <div class="rec-wrap" id="recwrap">
    <section class="card card-pad fade-in o-conn">
      <div class="card-head"><h3>Wearable</h3><div class="right"><span class="pill" id="connpill"><span class="dot"></span>…</span></div></div>
      <div class="row" id="connbtns"></div>
      <div class="small muted" id="connmsg" style="margin-top:8px;min-height:18px"></div>
      <div style="height:1px;background:var(--line);margin:14px 0"></div>
      <div class="grid g-2" style="gap:12px">
        <label class="field">Participant<div class="seg" id="pseg">${S.cfg.participants.map((p) => `<button data-v="${p.id}">${p.id}</button>`).join("")}</div></label>
        <label class="field">Session type<div class="seg" id="tseg">${S.cfg.session_types.map((t) => `<button data-v="${t}">${t[0].toUpperCase() + t.slice(1)}</button>`).join("")}</div></label>
      </div>
      <label class="field" style="margin-top:12px">Notes (optional, no personal information)<input type="text" id="notes" maxlength="300" placeholder="e.g. hallway loop, sneakers"></label>
    </section>
    <section class="card card-pad fade-in o-sess">
      <div class="card-head"><h3>Session</h3><div class="right"><span class="pill" id="recpill">Idle</span></div></div>
      <div class="timer" id="timer">00:00</div>
      <div class="small muted mono" id="sid" style="margin-top:6px;min-height:18px"></div>
      <div class="stats-row" style="margin-top:14px">
        <div class="stat"><span class="k">Samples</span><span class="v" id="s-n">0</span></div>
        <div class="stat"><span class="k">Sampling rate</span><span class="v" id="s-rate">—<small>Hz</small></span></div>
        <div class="stat"><span class="k">Missing packets</span><span class="v" id="s-gap">0</span></div>
        <div class="stat"><span class="k">Dup / order / resets</span><span class="v" id="s-dup">0</span></div>
      </div>
      <div class="rec-actions">
        <button class="btn start" id="startbtn">${I.rec.replace("<svg", '<svg width="18" height="18"')} Start recording</button>
        <button class="btn stop hidden" id="stopbtn">Stop &amp; save</button>
      </div>
    </section>

  <section class="card card-pad fade-in o-cond">
    <div class="card-head"><h3>Walking condition</h3><div class="right small muted" id="condnote"></div></div>
    <div class="cond-grid" id="conds">${conds.map((c) => `
      <button class="cond-btn" data-c="${c.id}" style="--cc:${COND_COLOR[c.id]}"><span class="n">${esc(c.label)}</span></button>`).join("")}</div>
  </section>
  </div>

  <div class="grid g-main" style="margin-top:16px">
    ${winCard("Live sensor stream · last 20 s", "var(--sage)", `<div id="livecharts"></div><div style="margin-top:10px">${condLegend()}</div>`)}
    ${winCard("Condition timeline", "var(--pink)", `<div id="tlbar"></div><div class="tl-list" id="tllist"></div>`)}
  </div>`;

  const setSeg = (id, v) => el.querySelectorAll(`#${id} button`).forEach((b) => b.classList.toggle("on", b.dataset.v === v));
  setSeg("pseg", S.pid); setSeg("tseg", S.stype);
  $("#pseg", el).onclick = (e) => { const v = e.target.dataset?.v; if (!v || S.state?.recording) return; S.pid = v; localStorage.setItem("gt_pid", v); setSeg("pseg", v); };
  $("#tseg", el).onclick = (e) => { const v = e.target.dataset?.v; if (!v || S.state?.recording) return; S.stype = v; localStorage.setItem("gt_stype", v); setSeg("tseg", v); };

  const live = liveChartSet($("#livecharts", el));

  async function doConnect(mode) {
    try { await api("/api/connect", { method: "POST", body: { mode } }); }
    catch (e) { toast(e.message); }
  }
  let stopArmed = false;
  $("#startbtn", el).onclick = async () => {
    try {
      const cur = S.state?.condition || "unlabeled";
      await api("/api/recording/start", { method: "POST", body: { participant_id: S.pid, session_type: S.stype, notes: $("#notes", el).value, initial_condition: cur } });
      toast("Recording started");
      navigator.vibrate?.(40);
    } catch (e) { toast(e.message); }
  };
  $("#stopbtn", el).onclick = async () => {
    const b = $("#stopbtn", el);
    if (!stopArmed) {
      stopArmed = true; b.classList.add("confirm"); b.textContent = "Tap again to save";
      setTimeout(() => { stopArmed = false; b.classList.remove("confirm"); b.innerHTML = "Stop &amp; save"; }, 3000);
      return;
    }
    stopArmed = false;
    try {
      const res = await api("/api/recording/stop", { method: "POST" });
      const st = res.saved.stats;
      toast(`Saved ${st.samples} samples · ${fmtDur(st.duration_device_s)}`);
      navigator.vibrate?.([30, 60, 30]);
      b.classList.remove("confirm"); b.innerHTML = "Stop &amp; save";
      setTimeout(() => { location.hash = `#/session/${encodeURIComponent(res.saved.session_id)}`; }, 600);
    } catch (e) { toast(e.message); }
  };
  $("#conds", el).onclick = async (e) => {
    const btn = e.target.closest(".cond-btn"); if (!btn) return;
    const c = btn.dataset.c;
    el.querySelectorAll(".cond-btn").forEach((b) => b.classList.toggle("on", b === btn));
    navigator.vibrate?.(25);
    try { await api("/api/condition", { method: "POST", body: { condition: c } }); }
    catch (err) { toast(err.message); }
  };

  function render() {
    const st = S.state; if (!st) return;
    const c = st.connection, r = st.recording, ci = connInfo(st);
    $("#connpill", el).innerHTML = `<span class="dot ${ci.cls}"></span>${esc(ci.text)}`;
    $("#connmsg", el).textContent = c.message || "";
    const btns = $("#connbtns", el);
    const key = `${c.mode}|${c.state}|${!!r}`;
    if (btns.dataset.k !== key) {
      btns.dataset.k = key;
      if (!c.mode) btns.innerHTML = `<button class="btn dark" data-a="wearable">Connect wearable</button><button class="btn ghost" data-a="simulated">Demo mode (simulated)</button>`;
      else btns.innerHTML = `<button class="btn ghost" data-a="disconnect" ${r ? "disabled" : ""}>Disconnect${c.mode === "simulated" ? " demo" : ""}</button>${c.mode === "simulated" && !r ? `<button class="btn dark" data-a="wearable">Switch to wearable</button>` : ""}`;
      btns.onclick = (e) => {
        const a = e.target.dataset?.a; if (!a) return;
        if (a === "disconnect") api("/api/disconnect", { method: "POST" }).catch((err) => toast(err.message));
        else doConnect(a);
      };
    }
    $("#recwrap", el).classList.toggle("needs-conn", c.state !== "streaming");
    const lv = S.live, n = lv.length;
    const dts = n > 10 ? lv.slice(-40).map((r, i, a) => i ? r[1] - a[i - 1][1] : null).filter((v) => v != null).sort((a, b) => a - b) : [];
    const age = c.last_packet_age_s;
    $("#telem", el).innerHTML = c.mode ? [
      `<span>link <b class="${c.state === "streaming" ? "ok" : "warn"}">${esc(c.state)}</b></span>`,
      `<span>src <b>${c.mode === "simulated" ? "SIMULATED" : esc(c.device || "—")}</b></span>`,
      `<span>rate <b>${fmt(c.live_rate_hz, 2)} Hz</b></span>`,
      `<span>Δt med <b>${dts.length ? dts[dts.length >> 1] + " ms" : "—"}</b></span>`,
      `<span>seq <b>${n ? lv[n - 1][0] : "—"}</b></span>`,
      `<span>rx <b>${c.received}</b></span>`,
      `<span>missing <b class="${c.stream_missing ? "warn" : "ok"}">${c.stream_missing}</b></span>`,
      `<span>invalid <b>${c.invalid_packets}</b></span>`,
      `<span>last pkt <b class="${age != null && age > 1 ? "warn" : ""}">${age != null ? fmt(age, 2) + " s" : "—"}</b></span>`,
    ].join("") : `<span>link <b>offline</b></span><span>Connect the wearable to start streaming. Nothing is saved until you press Start.</span>`;
    $("#simbanner", el).innerHTML = c.mode === "simulated"
      ? `<div class="banner sim" style="margin-bottom:14px">DEMO MODE — the data below is simulated, not from the wearable. Demo sessions are saved separately and excluded from analysis.</div>` : "";

    // session
    $("#startbtn", el).classList.toggle("hidden", !!r);
    $("#stopbtn", el).classList.toggle("hidden", !r);
    $("#startbtn", el).disabled = c.state !== "streaming";
    el.querySelectorAll("#pseg button, #tseg button").forEach((b) => (b.disabled = !!r));
    $("#notes", el).disabled = !!r;
    if (r) { setSeg("pseg", r.participant_id); setSeg("tseg", r.session_type); }
    $("#recpill", el).innerHTML = r ? `<span class="dot rec"></span>Recording${r.source === "simulated" ? " (simulated)" : ""}` : "Idle";
    $("#sid", el).textContent = r ? r.session_id : (c.state === "streaming" ? "Ready — press Start to save data" : "Connect to begin");
    const stats = r?.stats;
    $("#s-n", el).textContent = r ? stats.samples : c.received;
    const rate = r && stats.samples > 20 ? stats.rate_hz : c.live_rate_hz;
    $("#s-rate", el).innerHTML = `${rate ? fmt(rate, 2) : "—"}<small>Hz</small>`;
    $("#s-gap", el).textContent = r ? stats.missing_sequences : c.stream_missing;
    $("#s-gap", el).style.color = (r ? stats.missing_sequences : c.stream_missing) > 0 ? "var(--warn)" : "";
    $("#s-dup", el).textContent = r ? `${stats.duplicates}/${stats.out_of_order}/${stats.sequence_resets}` : "—";
    el.querySelectorAll(".cond-btn").forEach((b) => b.classList.toggle("on", b.dataset.c === st.condition));
    $("#condnote", el).textContent = r ? "Each tap is timestamped on the Mac and labels all following samples." : "Not recording — labels are not saved yet.";

    // timeline
    if (r) {
      const tl = r.timeline, now = serverNow() - r.started_unix;
      const segs = tl.map((x, i) => ({ condition: x.condition, start: x.t, end: i + 1 < tl.length ? tl[i + 1].t : now }));
      $("#tlbar", el).innerHTML = timelineBar(segs, now);
      $("#tllist", el).innerHTML = [...tl].reverse().map((x) =>
        `<div class="tl-item"><span class="t">${fmtDur(x.t)}</span><span class="swatch" style="--cc:${COND_COLOR[x.condition]}"></span>${esc(condLabel(x.condition))}</div>`).join("");
    } else {
      $("#tlbar", el).innerHTML = `<div class="timeline"></div>`;
      $("#tllist", el).innerHTML = `<div class="small muted">The timeline appears once a recording starts.</div>`;
    }
  }
  const tick = setInterval(() => {
    const r = S.state?.recording;
    $("#timer", el).textContent = r ? fmtDur(serverNow() - r.started_unix) : "00:00";
  }, 250);
  render();
  return { onState: render, onSamples: () => live.update(), cleanup: () => { clearInterval(tick); live.destroy(); } };
};

// ---------------------------------------------------------------- sessions
views.sessions = async (el, params) => {
  let filter = params.get("p") || "all";
  el.innerHTML = `
  <div class="topbar"><div><h1>Sessions</h1><div class="sub">Hardware-validation files from <span class="mono">hardware/recordings/</span> are read-only.</div></div></div>
  <div class="row" style="margin-bottom:14px"><div class="seg" id="fseg">
    ${[["all", "All"], ["P01", "P01"], ["P02", "P02"], ["HW", "Hardware validation"], ["demo", "Simulated"]].map(([v, l]) => `<button data-v="${v}">${l}</button>`).join("")}
  </div></div>
  <section class="card card-pad fade-in"><div id="slist"></div></section>`;
  const all = await api("/api/sessions");
  function render() {
    el.querySelectorAll("#fseg button").forEach((b) => b.classList.toggle("on", b.dataset.v === filter));
    let items = all;
    if (filter === "demo") items = all.filter((s) => s.simulated);
    else if (filter !== "all") items = all.filter((s) => s.participant_id === filter && !s.simulated);
    const box = $("#slist", el);
    if (!items.length) { box.innerHTML = `<div class="empty">No sessions here yet.</div>`; return; }
    const integ = (st) => st.missing_sequences == null ? `<span class="muted">n/a</span>`
      : (st.missing_sequences + (st.duplicates || 0) + (st.out_of_order || 0)) === 0 ? `<span style="color:var(--ok)">No gaps</span>`
        : `<span style="color:var(--warn)">${st.missing_sequences} missing</span>`;
    box.innerHTML = `
      <table class="tbl hide-m"><thead><tr><th>Session</th><th>Participant</th><th>Type</th><th>Date</th><th class="num">Duration</th><th class="num">Samples</th><th class="num">Rate</th><th>Integrity</th><th>Status</th></tr></thead>
      <tbody>${items.map((s) => {
        const st = s.stats || {};
        return `<tr class="click" data-id="${esc(s.session_id)}"><td class="mono small">${esc(s.kind === "legacy" ? s.path : s.session_id)}</td>
          <td><span class="pill" style="background:${s.simulated ? "var(--simtint)" : PTINT[s.participant_id] || "var(--bg-2)"}">${esc(s.participant_id)}</span></td>
          <td>${esc(s.session_type)}${s.exclude_from_analysis && s.kind === "platform" && !s.simulated ? ' <span class="muted small">(excluded)</span>' : ""}</td><td>${fmtDate(s.started_at)}</td>
          <td class="num">${fmtDur(st.duration_device_s)}</td><td class="num">${st.samples ?? "—"}</td><td class="num">${fmt(st.rate_hz, 2)}</td>
          <td>${integ(st)}</td><td>${statusPill(s)}</td></tr>`;
      }).join("")}</tbody></table>
      <div class="list hide-d">${items.map(sessionListItem).join("")}</div>`;
    box.querySelectorAll("tr.click").forEach((tr) => (tr.onclick = () => (location.hash = `#/session/${encodeURIComponent(tr.dataset.id)}`)));
  }
  $("#fseg", el).onclick = (e) => { if (e.target.dataset?.v) { filter = e.target.dataset.v; render(); } };
  render();
  return {};
};

function statusPill(s) {
  const map = { complete: ["var(--sage)", "Complete"], complete_with_interruptions: ["rgba(255,170,90,.18)", "Complete · reconnects"], interrupted: ["rgba(255,123,135,.2)", "Interrupted"], recording: ["var(--pink)", "Recording"], legacy: ["var(--bg-2)", "Read-only"] };
  const [bg, l] = map[s.status] || ["var(--bg-2)", s.status];
  return `<span class="pill" style="background:${bg}">${l}</span>`;
}

// ---------------------------------------------------------------- session detail
function conditionStats(d) {
  // Per-condition summaries computed from the samples in the payload.
  const out = {};
  for (let i = 0; i < d.t.length; i++) {
    const seg = d.segments.find((s) => d.t[i] >= s.start && d.t[i] <= s.end);
    const c = seg ? seg.condition : "unlabeled";
    const o = (out[c] ||= { n: 0, am: 0, gm2: 0 });
    o.n++; o.am += d.amag[i] ?? 0; o.gm2 += (d.gmag[i] ?? 0) ** 2;
  }
  const dur = {};
  for (const s of d.segments) dur[s.condition] = (dur[s.condition] || 0) + (s.end - s.start);
  return Object.fromEntries(Object.entries(out).map(([c, o]) => [c, { samples: o.n, seconds: dur[c] || 0, acc_mag_mean: o.am / o.n, gyro_rms: Math.sqrt(o.gm2 / o.n) }]));
}

views.session = async (el, params, id) => {
  const d = await api(`/api/sessions/${encodeURIComponent(id)}`);
  const m = d.meta, st = m.stats || {};
  const total = d.t.length ? d.t[d.t.length - 1] : 0;
  const condIds = [...new Set(d.segments.map((s) => s.condition))];
  const editable = m.kind === "platform";
  const dl = (k, l) => `<a class="btn sm ghost" href="/api/sessions/${encodeURIComponent(id)}/download/${k}">${l}</a>`;

  el.innerHTML = `
  <div class="topbar">
    <div><div class="row small muted" style="margin-bottom:6px"><a href="#/sessions" style="text-decoration:none">← Sessions</a></div>
      <h1 class="mono" style="font-size:22px;word-break:break-all">${esc(m.kind === "legacy" ? m.path : m.session_id)}</h1>
      <div class="row" style="margin-top:8px">
        <span class="pill" style="background:${PTINT[m.participant_id] || "var(--bg-2)"}">${esc(m.participant_id)} · ${esc(pLabel(m.participant_id))}</span>
        <span class="pill">${esc(m.session_type)}</span>${statusPill(m)}
        ${m.simulated ? `<span class="pill" style="background:var(--simtint)">Simulated data</span>` : ""}
        ${m.hardware ? `<span class="pill">Hardware ${esc(m.hardware)} · ${esc(m.link)}</span>` : ""}
        <span class="pill">${fmtDate(m.started_at)}</span>
      </div></div>
    <div class="right">${dl("samples", "samples.csv")}${editable ? dl("events", "events.csv") + dl("meta", "session.json") : ""}</div>
  </div>
  ${m.simulated ? `<div class="banner sim" style="margin-bottom:14px">This session contains simulated demo data, not wearable measurements.</div>` : ""}
  ${m.status === "interrupted" ? `<div class="banner warn" style="margin-bottom:14px">Incomplete recording: ${esc(m.interruption_reason || "interrupted")}. All data received before the interruption was kept.</div>` : ""}
  ${d.time_basis !== "device" ? `<div class="banner warn" style="margin-bottom:14px">Device timestamps are not strictly increasing in this file; graphs use ${esc(d.time_basis)} time instead.</div>` : ""}
  <div class="grid g-4">
    <div class="tile tint-sage"><div class="label">Duration</div><div class="big mono">${fmtDur(st.duration_device_s)}</div><div class="meta">device clock</div></div>
    <div class="tile tint-butter"><div class="label">Samples</div><div class="big mono">${st.samples ?? "—"}</div><div class="meta">${d.stride > 1 ? `graphs show every ${d.stride}th sample` : "all samples shown"}</div></div>
    <div class="tile tint-sky"><div class="label">Average rate</div><div class="big mono">${fmt(st.rate_hz, 2)} <span style="font-size:15px">Hz</span></div><div class="meta">(samples − 1) / device span</div></div>
    <div class="tile tint-pink"><div class="label">Data integrity</div><div class="big mono" style="font-size:22px">${st.missing_sequences == null ? "n/a" : `${st.missing_sequences} missing`}</div>
      <div class="meta">${st.missing_sequences == null ? "no sequence numbers in this file" : `dup ${st.duplicates ?? 0} · out-of-order ${st.out_of_order ?? 0}${st.sequence_resets != null ? ` · resets ${st.sequence_resets} · disconnects ${st.disconnects}` : ""}`}</div></div>
  </div>

  <section class="card card-pad fade-in" style="margin-top:16px">
    <div class="card-head"><h3>Walking-condition timeline</h3></div>
    ${timelineBar(d.segments, total)}
    <div class="row" style="margin-top:10px;justify-content:space-between">${condLegend(condIds)}<span class="small muted">Drag to zoom, double-click to reset</span></div>
  </section>

  ${winCard("Full session", "var(--sage)", `
    <div class="stack">
      <div>${legendHTML([[AX.x, "aX"], [AX.y, "aY"], [AX.z, "aZ"]])}<div class="chart" id="c-acc"></div></div>
      <div>${legendHTML([[AX.x, "gX"], [AX.y, "gY"], [AX.z, "gZ"]])}<div class="chart" id="c-gyr"></div></div>
      <div class="grid g-2"><div>${legendHTML([[MAG.a, "|a| (g)"]])}<div class="chart" id="c-am"></div></div><div>${legendHTML([[MAG.g, "|ω| (°/s)"]])}<div class="chart" id="c-gm"></div></div></div>
    </div>`)}

  <div class="grid g-2" style="margin-top:16px">
    <section class="card card-pad fade-in"><div class="card-head"><h3>By condition</h3></div><div id="cstats"></div></section>
    <section class="card card-pad fade-in"><div class="card-head"><h3>Session details</h3></div><div id="edit"></div></section>
  </div>

  <section class="card card-pad fade-in" style="margin-top:16px">
    <div class="card-head"><h3>Compare with another ${esc(m.participant_id)} recording</h3><div class="right"><select id="cmpsel" style="max-width:320px"><option value="">Choose a session…</option></select></div></div>
    <div id="cmp" class="small muted">Comparisons are limited to the same participant.</div>
  </section>

  ${d.events.length ? `<section class="card card-pad fade-in" style="margin-top:16px"><div class="card-head"><h3>Event log</h3><div class="right small muted">events.csv</div></div>
    <div style="overflow:auto;max-height:280px"><table class="tbl"><thead><tr><th>Host elapsed</th><th>Event</th><th>Condition</th><th class="num">Last seq</th><th class="num">Samples</th><th>Note</th></tr></thead>
    <tbody>${d.events.map((e) => `<tr><td class="mono">${fmt(e.host_elapsed_s, 3)} s</td><td>${esc(e.event)}</td><td><span class="swatch" style="--cc:${COND_COLOR[e.condition] || "#ccc"}"></span> ${esc(condShort(e.condition))}</td><td class="num">${esc(e.last_device_sequence)}</td><td class="num">${esc(e.samples_so_far)}</td><td class="small">${esc(e.note)}</td></tr>`).join("")}</tbody></table></div></section>` : ""}
  `;

  const getSegs = () => d.segments;
  const sync = "sess-" + id;
  const charts = [
    makeChart($("#c-acc", el), { series: [{ label: "aX", color: AX.x }, { label: "aY", color: AX.y }, { label: "aZ", color: AX.z }], height: 210, getSegs, sync }),
    makeChart($("#c-gyr", el), { series: [{ label: "gX", color: AX.x }, { label: "gY", color: AX.y }, { label: "gZ", color: AX.z }], height: 210, getSegs, sync }),
    makeChart($("#c-am", el), { series: [{ label: "|a|", color: MAG.a }], height: 170, getSegs, sync }),
    makeChart($("#c-gm", el), { series: [{ label: "|ω|", color: MAG.g }], height: 170, getSegs, sync }),
  ];
  charts[0].setData([d.t, d.ax, d.ay, d.az]);
  charts[1].setData([d.t, d.gx, d.gy, d.gz]);
  charts[2].setData([d.t, d.amag]);
  charts[3].setData([d.t, d.gmag]);
  // keep zoom in sync across charts
  charts.forEach((u) => u.over.addEventListener("dblclick", () => charts.forEach((c) => c.setScale("x", { min: d.t[0], max: total }))));
  const origHooks = charts.map((u) => u);
  origHooks.forEach((u) => u.hooks.setSelect = [(uu) => {
    if (uu.select.width < 4) return;
    const min = uu.posToVal(uu.select.left, "x"), max = uu.posToVal(uu.select.left + uu.select.width, "x");
    charts.forEach((c) => c !== uu && c.setScale("x", { min, max }));
  }]);

  const cs = conditionStats(d);
  $("#cstats", el).innerHTML = `<table class="tbl"><thead><tr><th>Condition</th><th class="num">Time</th><th class="num">Mean |a| (g)</th><th class="num">RMS |ω| (°/s)</th></tr></thead><tbody>
    ${Object.entries(cs).map(([c, o]) => `<tr><td><span class="swatch" style="--cc:${COND_COLOR[c] || "#ccc"}"></span> ${esc(condLabel(c))}</td><td class="num">${fmt(o.seconds, 1)} s</td><td class="num">${fmt(o.acc_mag_mean, 3)}</td><td class="num">${fmt(o.gyro_rms, 1)}</td></tr>`).join("")}</tbody></table>
    <div class="small muted" style="margin-top:8px">Raw gyroscope values (no bias correction). Descriptive only, not clinical measures.</div>`;

  const editBox = $("#edit", el);
  if (editable) {
    editBox.innerHTML = `
      <div class="stack" style="gap:12px">
        <label class="field">Session type<select id="e-type">${S.cfg.session_types.map((t) => `<option ${t === m.session_type ? "selected" : ""}>${t}</option>`).join("")}</select></label>
        <label class="row small" style="gap:8px"><input type="checkbox" id="e-ex" ${m.exclude_from_analysis ? "checked" : ""} ${m.simulated ? "disabled" : ""}> Exclude from analysis${m.simulated ? " (always, simulated)" : ""}</label>
        <label class="field">Notes<textarea id="e-notes" maxlength="500">${esc(m.notes || "")}</textarea></label>
        <div class="row"><button class="btn dark sm" id="e-save">Save details</button><span class="small muted">Only session.json changes; sample data is never edited.</span></div>
        <div class="small muted">Protocol: ${esc(m.protocol?.packet_format || "")} · ${esc(m.protocol?.device_address || "")} · app ${esc(m.app_version || "")}</div>
      </div>`;
    $("#e-save", el).onclick = async () => {
      try {
        await api(`/api/sessions/${encodeURIComponent(id)}`, { method: "PATCH", body: { session_type: $("#e-type", el).value, exclude_from_analysis: $("#e-ex", el).checked, notes: $("#e-notes", el).value } });
        toast("Details saved");
      } catch (e) { toast(e.message); }
    };
  } else {
    editBox.innerHTML = `<div class="small" style="color:var(--ink-2)">${esc(m.notes || "")}</div><div class="small muted" style="margin-top:8px">File: <span class="mono">${esc(m.path)}</span></div>`;
  }

  // comparison
  const others = (await api(`/api/sessions?participant=${encodeURIComponent(m.participant_id)}`)).filter((s) => s.session_id !== id && !!s.simulated === !!m.simulated);
  $("#cmpsel", el).innerHTML += others.map((s) => `<option value="${esc(s.session_id)}">${esc(s.kind === "legacy" ? s.path : s.session_id)}</option>`).join("");
  let cmpChart = null;
  $("#cmpsel", el).onchange = async (e) => {
    const oid = e.target.value; const box = $("#cmp", el);
    cmpChart?._ro?.disconnect(); cmpChart?.destroy(); cmpChart = null;
    if (!oid) { box.innerHTML = "Comparisons are limited to the same participant."; return; }
    const o = await api(`/api/sessions/${encodeURIComponent(oid)}`);
    const ocs = conditionStats(o), os = o.meta.stats || {};
    const allC = [...new Set([...Object.keys(cs), ...Object.keys(ocs)])];
    box.classList.remove("muted");
    box.innerHTML = `
      ${legendHTML([[MAG.g, "This session |ω|"], ["#ff7b87", "Compared session |ω|"]])}
      <div class="chart" id="cmpchart"></div>
      <table class="tbl" style="margin-top:12px"><thead><tr><th></th><th class="num">This</th><th class="num">Compared</th></tr></thead><tbody>
        <tr><td>Duration</td><td class="num">${fmtDur(st.duration_device_s)}</td><td class="num">${fmtDur(os.duration_device_s)}</td></tr>
        <tr><td>Average rate (Hz)</td><td class="num">${fmt(st.rate_hz)}</td><td class="num">${fmt(os.rate_hz)}</td></tr>
        <tr><td>Missing sequences</td><td class="num">${st.missing_sequences ?? "n/a"}</td><td class="num">${os.missing_sequences ?? "n/a"}</td></tr>
        ${allC.map((c) => `<tr><td><span class="swatch" style="--cc:${COND_COLOR[c] || "#ccc"}"></span> ${esc(condShort(c))} · RMS |ω|</td><td class="num">${cs[c] ? fmt(cs[c].gyro_rms, 1) : "—"}</td><td class="num">${ocs[c] ? fmt(ocs[c].gyro_rms, 1) : "—"}</td></tr>`).join("")}
      </tbody></table>`;
    // align both on elapsed time; union x grid
    const xs = [...new Set([...d.t, ...o.t])].sort((a, b) => a - b);
    const pick = (t, v) => { const mp = new Map(t.map((x, i) => [x, v[i]])); return xs.map((x) => mp.has(x) ? mp.get(x) : null); };
    cmpChart = makeChart($("#cmpchart", el), { series: [{ label: "this", color: MAG.g }, { label: "other", color: "#ff7b87" }], height: 200 });
    cmpChart.series.forEach((s) => (s.spanGaps = true));
    cmpChart.setData([xs, pick(d.t, d.gmag), pick(o.t, o.gmag)]);
  };

  return { cleanup: () => { destroyCharts(charts); cmpChart?._ro?.disconnect(); cmpChart?.destroy(); } };
};

// ---------------------------------------------------------------- participants
views.participants = async (el) => {
  const all = await api("/api/sessions?legacy=false&demo=false");
  const sums = await Promise.all(S.cfg.participants.map((p) => api(`/api/analysis/participant/${p.id}`)));
  el.innerHTML = `
  <div class="topbar"><div><h1>Participants</h1><div class="sub">Each participant has separate recordings, baseline and model.</div></div></div>
  <div class="grid g-2">${S.cfg.participants.map((p, i) => {
    const mine = all.filter((s) => s.participant_id === p.id);
    const count = (t) => mine.filter((s) => s.session_type === t).length;
    const mins = mine.reduce((a, s) => a + (s.stats?.duration_device_s || 0), 0) / 60;
    const sm = sums[i];
    return `<section class="card win fade-in"><div class="win-bar" style="--tint:${PTINT[p.id]}">${esc(p.id)} · ${esc(p.label)}</div>
      <div class="win-body">
        <div class="stats-row">
          <div class="stat"><span class="k">Baseline</span><span class="v">${count("baseline")}</span></div>
          <div class="stat"><span class="k">Experimental</span><span class="v">${count("experimental")}</span></div>
          <div class="stat"><span class="k">Test</span><span class="v">${count("test")}</span></div>
          <div class="stat"><span class="k">Recorded</span><span class="v">${fmt(mins, 1)}<small>min</small></span></div>
        </div>
        <div style="margin-top:14px" class="row"><span class="dot ${sm.model_ready ? "ok" : ""}"></span><b>${sm.model_ready ? "Personal baseline model ready" : "No personal model yet"}</b></div>
        <div class="small muted" style="margin-top:4px">${sm.model_ready ? `${sm.training_windows} normal-walking windows from ${sm.training_sessions.length} baseline session(s)` : esc(sm.reason)}</div>
        <div class="list" style="margin-top:14px">${mine.slice(0, 4).map(sessionListItem).join("") || '<div class="empty">No recordings yet</div>'}</div>
        <div class="row" style="margin-top:12px"><a class="btn sm ghost" href="#/sessions?p=${p.id}">All sessions</a><a class="btn sm dark" href="#/analysis?p=${p.id}">Analysis</a></div>
      </div></section>`;
  }).join("")}</div>`;
  return {};
};

// ---------------------------------------------------------------- analysis
views.analysis = async (el, params) => {
  let pid = params.get("p") || S.pid;
  el.innerHTML = `
  <div class="topbar"><div><h1>Gait analysis</h1><div class="sub">Each session is scored against the participant's own baseline walking.</div></div>
    <div class="right"><div class="seg" id="aseg">${S.cfg.participants.map((p) => `<button data-v="${p.id}">${p.id}</button>`).join("")}</div></div></div>
  <div class="banner honest" style="margin-bottom:16px">Experimental research prototype, not a clinically validated device. <b>Manual labels</b> are what you tapped during recording; <b>model flags</b> are windows the trained model scored above its threshold. This wearable pipeline has not been validated on human gait data, and the existing AUROC results below come from the UCI HAR public dataset with simulated changes.</div>
  <div id="abody"></div>
  <section class="card card-pad fade-in" style="margin-top:16px" id="mlres"></section>`;
  const body = $("#abody", el);
  let charts = [], aucChart = null;

  async function load() {
    el.querySelectorAll("#aseg button").forEach((b) => b.classList.toggle("on", b.dataset.v === pid));
    destroyCharts(charts); charts = [];
    body.innerHTML = `<div class="empty">Loading…</div>`;
    const [sm, list] = await Promise.all([
      api(`/api/analysis/participant/${pid}`),
      api(`/api/sessions?participant=${pid}&legacy=false`),
    ]);
    const method = sm.method;
    body.innerHTML = `
      <div class="grid g-main">
        <section class="card card-pad fade-in">
          <div class="card-head"><h3>Score a session</h3><div class="right"><select id="ssel" style="max-width:340px">${list.map((s) => `<option value="${esc(s.session_id)}">${esc(s.session_id)}${s.simulated ? " (simulated)" : ""}</option>`).join("") || "<option value=''>No sessions</option>"}</select></div></div>
          <div id="sres"><div class="empty">${list.length ? "" : "Record a session for " + esc(pid) + " first."}</div></div>
        </section>
        <div class="stack">
          ${winCard(`${pid} baseline model`, PTINT[pid], `
            <div class="row"><span class="dot ${sm.model_ready ? "ok" : ""}"></span><b>${sm.model_ready ? "Ready" : "Not trained"}</b></div>
            ${sm.model_ready ? `
              <div class="stats-row" style="grid-template-columns:1fr 1fr;margin-top:10px">
                <div class="stat"><span class="k">Training windows</span><span class="v">${sm.training_windows}</span></div>
                <div class="stat"><span class="k">Threshold</span><span class="v">${fmt(sm.threshold, 3)}</span></div>
                <div class="stat"><span class="k">Baseline sessions</span><span class="v">${sm.training_sessions.length}</span></div>
                <div class="stat"><span class="k">Held-out false alarms</span><span class="v">${sm.loso_false_alarm_rate == null ? "n/a" : fmt(sm.loso_false_alarm_rate * 100, 1) + "%"}</span></div>
              </div>
              <div class="small muted" style="margin-top:8px">${sm.loso_false_alarm_rate == null ? "Held-out false-alarm rate needs at least two baseline sessions." : `Leave-one-session-out over ${sm.loso_windows} held-out baseline windows.`}</div>`
              : `<div class="small" style="margin-top:8px;color:var(--ink-2)">${esc(sm.reason)}</div>`}
            <div class="small muted" style="margin-top:12px;line-height:1.55">
              ${method.window_s} s windows, ${method.step_s} s step · ${method.features} features from <span class="mono">src/features.py</span> · ${esc(method.model)} · threshold: ${esc(method.threshold)}.
              Trained only on windows labelled <i>Normal walking</i> from ${esc(pid)}'s baseline sessions; transition windows and simulated data are excluded.
              Gyro bias correction ${sm.calibration_applied ? "applied in memory" : "not available"}.
            </div>`)}
          ${sm.model_ready ? winCard("Baseline profile (normal walking)", "var(--bg-2)", `
            <table class="tbl"><thead><tr><th>Axis</th><th class="num">Mean</th><th class="num">Within-window SD</th><th class="num">Range</th></tr></thead><tbody>
            ${sm.baseline_profile.map((r) => `<tr><td>${r.axis}</td><td class="num">${fmt(r.mean, r.axis[0] === "a" ? 3 : 1)}</td><td class="num">${fmt(r.std_mean, r.axis[0] === "a" ? 3 : 1)} ± ${fmt(r.std_sd, r.axis[0] === "a" ? 3 : 1)}</td><td class="num">${fmt(r.range_mean, r.axis[0] === "a" ? 3 : 1)}</td></tr>`).join("")}
            </tbody></table><div class="small muted" style="margin-top:6px">Units: g (a*) and °/s (g*, bias-corrected). Averaged over training windows.</div>`) : ""}
        </div>
      </div>`;
    const sel = $("#ssel", body);
    if (sel && list.length) {
      sel.onchange = () => scoreSession(sel.value);
      scoreSession(sel.value);
    }
  }

  async function scoreSession(sid) {
    destroyCharts(charts); charts = [];
    const box = $("#sres", body);
    box.innerHTML = `<div class="empty">Scoring…</div>`;
    const [r, d] = await Promise.all([api(`/api/analysis/session/${encodeURIComponent(sid)}`), api(`/api/sessions/${encodeURIComponent(sid)}`)]);
    if (!r.ready) { box.innerHTML = `<div class="banner honest">${esc(r.reason)}</div>`; return; }
    const W = r.windows, total = d.t[d.t.length - 1] || 1, half = r.window_s / 2;
    const flagged = W.filter((w) => w.flagged).length;
    const strip = (items) => `<div class="timeline" style="height:16px;position:relative;display:block">${items}</div>`;
    const flagStrip = W.filter((w) => w.flagged).map((w) =>
      `<div style="position:absolute;top:0;bottom:0;left:${(w.t - 0.5) / total * 100}%;width:${1 / total * 100}%;background:repeating-linear-gradient(45deg,#ff7b87,#ff7b87 3px,#ffb0b7 3px,#ffb0b7 6px)"></div>`).join("");
    const pc = r.per_condition;
    const maxScore = Math.max(...Object.values(pc).map((v) => v.mean_score), r.threshold) * 1.08;
    box.innerHTML = `
      ${r.note ? `<div class="banner sim" style="margin-bottom:10px">${esc(r.note)}</div>` : ""}
      <div class="small muted" style="margin-bottom:10px">${esc(r.leakage_guard)}</div>
      <div class="stats-row" style="margin-bottom:14px">
        <div class="stat"><span class="k">Windows scored</span><span class="v">${W.length}</span></div>
        <div class="stat"><span class="k">Model-flagged</span><span class="v">${flagged}<small>(${fmt(flagged / W.length * 100, 1)}%)</small></span></div>
        <div class="stat"><span class="k">Threshold</span><span class="v">${fmt(r.threshold, 3)}</span></div>
        <div class="stat"><span class="k">Peak score</span><span class="v">${fmt(Math.max(...W.map((w) => w.score)), 3)}</span></div>
      </div>
      <div class="small" style="margin-bottom:4px;color:var(--ink-2)">Manual labels</div>${timelineBar(d.segments, total)}
      <div class="small" style="margin:8px 0 4px;color:var(--ink-2)">Model-detected anomalous windows</div>${strip(flagStrip)}
      <div style="margin-top:12px">${legendHTML([[MAG.g, "Anomaly score"], ["#ff7b87", "Threshold"]])}</div>
      <div class="chart" id="sc"></div>
      <div class="grid g-2" style="margin-top:16px">
        <div><div class="small" style="font-weight:600;margin-bottom:8px">Mean score by manual label</div>
          <div class="bars">${Object.entries(pc).map(([c, v]) => `<div class="bar-row"><span>${esc(condShort(c))} <span class="muted">(${v.windows})</span></span>
            <div class="bar-track" style="position:relative"><div class="bar-fill" style="width:${v.mean_score / maxScore * 100}%;background:${COND_COLOR[c]}"></div><div style="position:absolute;top:-2px;bottom:-2px;left:${r.threshold / maxScore * 100}%;width:2px;background:#ff7b87"></div></div>
            <span class="mono small">${fmt(v.mean_score, 3)}</span></div>`).join("")}</div>
          <div class="small muted" style="margin-top:8px">Red tick = threshold. Flag rate per label: ${Object.entries(pc).map(([c, v]) => `${esc(condShort(c))} ${fmt(v.flagged_fraction * 100, 0)}%`).join(" · ")}</div></div>
        <div><div class="small" style="font-weight:600;margin-bottom:8px">Extracted motion features vs. baseline</div>
          <div class="seg" id="fseg2" style="margin-bottom:8px"><button data-v="gyro_mag_rms" class="on">Gyro RMS</button><button data-v="acc_mag_std">Accel SD</button><button data-v="dominant_motion_freq_hz">Peak freq.</button></div>
          <div class="chart" id="fc"></div>
          <div class="small muted" id="fnote"></div></div>
      </div>`;
    const tt = W.map((w) => w.t);
    const hooks = {
      draw: [(u) => {
        const { ctx } = u, y = u.valToPos(r.threshold, "y", true);
        ctx.save(); ctx.strokeStyle = "#ff7b87"; ctx.setLineDash([5, 4]); ctx.lineWidth = 1.5;
        ctx.beginPath(); ctx.moveTo(u.bbox.left, y); ctx.lineTo(u.bbox.left + u.bbox.width, y); ctx.stroke(); ctx.restore();
        ctx.save(); ctx.fillStyle = "#ff7b87";
        W.forEach((w) => { if (w.flagged) { const x = u.valToPos(w.t, "x", true), yy = u.valToPos(w.score, "y", true); ctx.beginPath(); ctx.arc(x, yy, 3.5 * devicePixelRatio, 0, 7); ctx.fill(); } });
        ctx.restore();
      }],
    };
    const sc = makeChart($("#sc", box), { series: [{ label: "score", color: MAG.g, width: 1.8 }], height: 200, getSegs: () => d.segments, extraHooks: hooks });
    sc.setData([tt, W.map((w) => w.score)]);
    charts.push(sc);

    const FEAT = {
      gyro_mag_rms: ["RMS |ω| (°/s)", 1], acc_mag_std: ["SD of |a| (g)", 3], dominant_motion_freq_hz: ["Dominant |ω| frequency (Hz)", 2],
    };
    let fc = null;
    function drawFeat(k) {
      fc?._ro?.disconnect(); fc?.destroy(); charts = charts.filter((c) => c !== fc);
      const ref = r.baseline_reference[k];
      const fhooks = ref ? {
        drawClear: [(u) => {
          const { ctx } = u;
          const y0 = u.valToPos(ref.mean + ref.std, "y", true), y1 = u.valToPos(ref.mean - ref.std, "y", true);
          ctx.save(); ctx.fillStyle = "rgba(112,243,193,.12)"; ctx.fillRect(u.bbox.left, y0, u.bbox.width, y1 - y0); ctx.restore();
        }],
      } : undefined;
      fc = makeChart($("#fc", box), { series: [{ label: k, color: "#f1f5ff", width: 1.6, points: true }], height: 180, extraHooks: fhooks });
      fc.setData([tt, W.map((w) => w[k])]);
      charts.push(fc);
      $("#fnote", box).textContent = `${FEAT[k][0]} per ${r.window_s} s window. ` + (ref ? `Green band: baseline mean ± 1 SD (${fmt(ref.mean, FEAT[k][1])} ± ${fmt(ref.std, FEAT[k][1])}).` : "Baseline band unavailable.") +
        (k === "dominant_motion_freq_hz" ? " Spectral peak of gyroscope magnitude, not a validated step count or cadence." : "");
    }
    $("#fseg2", box).onclick = (e) => {
      const v = e.target.dataset?.v; if (!v) return;
      box.querySelectorAll("#fseg2 button").forEach((b) => b.classList.toggle("on", b === e.target));
      drawFeat(v);
    };
    drawFeat("gyro_mag_rms");
  }

  $("#aseg", el).onclick = (e) => { if (e.target.dataset?.v) { pid = e.target.dataset.v; load(); } };
  load();

  // Existing evaluation results (UCI HAR)
  api("/api/ml_results").then((res) => {
    const box = $("#mlres", el);
    if (!res.auroc) { box.innerHTML = `<div class="empty">No results/auroc_results.csv found.</div>`; return; }
    const models = [...new Set(res.auroc.map((r) => r.model))];
    const changes = [...new Set(res.auroc.map((r) => r.change))].sort((a, b) => a - b);
    const colors = ["#ff7b87", "#78e6ff", "#70f3c1", "#b6a0ff"];
    box.innerHTML = `<div class="card-head"><h3>Model evaluation · existing study</h3><div class="right small muted">${esc(res.source)}</div></div>
      ${legendHTML(models.map((m, i) => [colors[i % 4], m]))}<div class="chart" id="auc"></div>
      <div class="small muted" style="margin-top:6px">Mean AUROC vs. simulated acceleration change (%) from <span class="mono">results/auroc_results.csv</span>. These numbers are not measured on the GaitTrace wearable.</div>`;
    const u = makeChart($("#auc", box), { series: models.map((m, i) => ({ label: m, color: colors[i % 4], width: 2, points: true })), height: 220, xLabel: "Simulated change (%)", yLabel: "AUROC", yRange: [0.4, 1.0] });
    u.setData([changes, ...models.map((m) => changes.map((c) => res.auroc.find((r) => r.model === m && r.change === c)?.auroc ?? null))]);
    aucChart = u;
  });

  return { cleanup: () => destroyCharts([...charts, aucChart]) };
};

// ---------------------------------------------------------------- router
async function route() {
  const raw = location.hash.replace(/^#\/?/, "") || "overview";
  const [path, qs] = raw.split("?");
  const [name, ...rest] = path.split("/");
  const params = new URLSearchParams(qs || "");
  const fn = views[name] || views.overview;
  try { S.view?.cleanup?.(); } catch (e) { console.error(e); }
  S.view = null;
  renderNav(name === "session" ? "sessions" : (views[name] ? name : "overview"));
  const el = $("#view");
  el.innerHTML = `<div class="empty">Loading…</div>`;
  window.scrollTo(0, 0);
  try {
    S.view = (await fn(el, params, decodeURIComponent(rest.join("/")))) || {};
  } catch (e) {
    console.error(e);
    el.innerHTML = `<div class="banner warn">Could not load this page: ${esc(e.message)}</div>`;
  }
}

(async function init() {
  try {
    S.cfg = await api("/api/config");
  } catch (e) {
    $("#view").innerHTML = `<div class="banner warn">Cannot reach the GaitTrace server: ${esc(e.message)}. On a phone, open the link from the QR code on the Mac (it includes the access key).</div>`;
    return;
  }
  connectWS();
  window.addEventListener("hashchange", route);
  route();
})();
