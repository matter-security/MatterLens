// MatterLens run viewer. Plain ES module, no build step. Everything comes
// from the JSON API in matterlens/ui/server.py and is polled; the only
// write is answering a request for a person.

import { renderMarkdown, escapeHtml } from "/markdown.js";

// --- small helpers -------------------------------------------------------------

function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs || {})) {
    if (value === undefined || value === null || value === false) continue;
    if (key === "class") el.className = value;
    else if (key === "html") el.innerHTML = value;
    else if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
    else if (key === "dataset") Object.assign(el.dataset, value);
    else el.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    el.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return el;
}

async function api(path, options) {
  const response = await fetch(path, options);
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.error || response.statusText);
  return body;
}

const runPath = (vendor, run) => `/api/runs/${encodeURIComponent(vendor)}/${encodeURIComponent(run)}`;
const fileUrl = (vendor, run, path) => `${runPath(vendor, run)}/file?path=${encodeURIComponent(path)}`;

function ago(ms) {
  const s = Math.max(0, Math.round((Date.now() - ms) / 1000));
  if (s < 60) return `${s}s ago`;
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ${Math.floor((s % 3600) / 60)}m ago`;
  return `${Math.floor(s / 86400)}d ago`;
}

function since(ms) {
  return h("span", { dataset: { since: String(ms) } }, ago(ms));
}

function duration(seconds) {
  if (seconds === null || seconds === undefined) return "";
  if (seconds < 1) return `${Math.round(seconds * 1000)}ms`;
  if (seconds < 60) return `${seconds.toFixed(seconds < 10 ? 1 : 0)}s`;
  const m = Math.floor(seconds / 60);
  if (m < 60) return `${m}m ${String(Math.round(seconds % 60)).padStart(2, "0")}s`;
  return `${Math.floor(m / 60)}h ${String(m % 60).padStart(2, "0")}m`;
}

function tokens(n) {
  if (!n) return "0";
  if (n >= 1e6) return `${(n / 1e6).toFixed(1)}M`;
  if (n >= 1e3) return `${(n / 1e3).toFixed(1)}k`;
  return String(n);
}

function clock(ms) {
  if (!ms) return "";
  const d = new Date(ms);
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

function dateTime(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  return d.toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
}

const OUTCOME_CHIP = {
  running: "green", phase_done: "blue", continue: "", paused_for_human: "human",
  interrupted: "amber", timed_out: "amber", failed: "red", no_end: "red",
};

function outcomeChip(outcome) {
  const base = (outcome || "").replace(/_resumed$/, "");
  const resumed = outcome && outcome.endsWith("_resumed");
  return h("span", { class: `chip ${resumed ? "" : OUTCOME_CHIP[base] ?? ""}` },
    (base || "?").replace(/_/g, " ") + (resumed ? " → resumed" : ""));
}

// --- state and routing ---------------------------------------------------------------

const S = {
  runs: [],
  pending: [],
  route: { vendor: null, run: null, tab: "sessions", rest: "" },
  detail: null,
  transcript: null,        // the Transcript being shown
  seenRequests: null,      // ids already known (for notifications)
  drafts: {},              // unsent answers by request key
  signatures: {},          // to re-render only what changed
};

function parseRoute() {
  const parts = location.hash.replace(/^#\/?/, "").split("/").filter(Boolean);
  return {
    vendor: parts[0] ? decodeURIComponent(parts[0]) : null,
    run: parts[1] ? decodeURIComponent(parts[1]) : null,
    tab: parts[2] || "sessions",
    rest: parts.slice(3).map(decodeURIComponent).join("/"),
  };
}

function link(vendor, run, tab = "sessions", rest = "") {
  const tail = rest ? "/" + rest.split("/").map(encodeURIComponent).join("/") : "";
  return `#/${encodeURIComponent(vendor)}/${encodeURIComponent(run)}/${tab}${tail}`;
}

function go(hash) {
  if (location.hash === hash) applyRoute();
  else location.hash = hash;          // hashchange applies it
}

// --- run list (left) ---------------------------------------------------------------------

function runState(run) {
  if (run.pending) return "waiting";
  if (run.running) return "running";
  if (!run.phase) return "done";
  if (["failed", "no_end"].includes(run.last_outcome)) return "failed";
  return "hollow";
}

// The list's order and which vendors are folded, kept in the browser.
const RUN_ORDERS = { time: "Newest first", vendor: "Vendor A–Z" };
const listPrefs = {
  order: RUN_ORDERS[localStorage.getItem("runs.order")] ? localStorage.getItem("runs.order") : "time",
  folded: new Set(JSON.parse(localStorage.getItem("runs.folded") || "[]")),
  save() {
    localStorage.setItem("runs.order", this.order);
    localStorage.setItem("runs.folded", JSON.stringify([...this.folded]));
    S.signatures.runs = null;
    renderRuns();
  },
};

function toggleVendor(vendor) {
  if (listPrefs.folded.has(vendor)) listPrefs.folded.delete(vendor);
  else listPrefs.folded.add(vendor);
  listPrefs.save();
}

function renderRuns() {
  const signature = JSON.stringify([S.runs, S.route.vendor, S.route.run, listPrefs.order,
                                    [...listPrefs.folded]]);
  if (signature === S.signatures.runs) return;
  S.signatures.runs = signature;
  const pane = document.getElementById("runs");
  pane.replaceChildren();
  if (!S.runs.length) {
    pane.append(h("div", { class: "empty" }, "No runs yet."));
    return;
  }
  const order = h("select", {
    onchange: (e) => { listPrefs.order = e.target.value; listPrefs.save(); },
  }, Object.entries(RUN_ORDERS).map(([value, label]) =>
    h("option", { value, selected: value === listPrefs.order }, label)));
  pane.append(h("div", { class: "runs-toolbar" }, h("label", {}, "Sort ", order)));
  const row = (run, depth) => {
    const active = run.vendor === S.route.vendor && run.name === S.route.run;
    return h("div", {
      class: `run-row ${depth ? "child" : ""} ${active ? "active" : ""}`,
      style: `--depth: ${depth}`,
      title: `${run.vendor}/${run.name}` + (run.parent ? ` (from ${run.parent.stage} ${run.parent.name})` : ""),
      onclick: () => go(link(run.vendor, run.name)),
    },
    h("span", { class: `dot ${runState(run)}` }),
    h("div", { class: "lines" },
      h("div", { class: "name" }, h("span", { class: `stage-tag ${run.stage}` }, run.stage), run.name),
      h("div", { class: "meta" },
        h("span", {}, run.phase || "done"),
        h("span", {}, `${run.sessions} sessions`),
        since(run.updated * 1000))),
    run.pending ? h("span", { class: "count-pill" }, run.pending) : null);
  };
  // Per vendor, a foldable tree: each run with the runs built on it below it
  // (a profile run's model runs, a model run's validation runs); a run whose
  // parent is gone is listed at the top. The server lists runs newest first,
  // so "time" orders vendors by their newest run.
  const vendors = [...new Set(S.runs.map((r) => r.vendor))];
  if (listPrefs.order === "vendor") vendors.sort((a, b) => a.localeCompare(b));
  for (const vendor of vendors) {
    const runs = S.runs.filter((r) => r.vendor === vendor);
    const folded = listPrefs.folded.has(vendor);
    const pending = runs.reduce((n, r) => n + (r.pending || 0), 0);
    pane.append(h("div", {
      class: `group-header ${folded ? "folded" : ""}`, role: "button", tabindex: "0",
      "aria-expanded": String(!folded), title: folded ? "Show its runs" : "Hide its runs",
      onclick: () => toggleVendor(vendor),
      onkeydown: (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggleVendor(vendor); } },
    },
    h("span", { class: "chevron" }, "▾"),
    h("span", { class: "vendor" }, vendor),
    h("span", { class: "run-count" }, runs.length),
    folded && runs.some((r) => r.running) ? h("span", { class: "dot running", title: "a run is running" }) : null,
    folded && pending ? h("span", { class: "count-pill" }, pending) : null));
    if (folded) continue;
    const isParent = (parent, run) =>
      run.parent && run.parent.stage === parent.stage && run.parent.name === parent.name;
    const add = (run, depth) => {
      pane.append(row(run, depth));
      for (const child of runs.filter((r) => isParent(run, r))) add(child, depth + 1);
    };
    for (const run of runs.filter((r) => !runs.some((p) => isParent(p, r)))) add(run, 0);
  }
}

// The chain of runs this one was built on, oldest first, as links.
function lineage(d) {
  const chain = [];
  for (let run = d; run?.parent; ) {
    const parent = S.runs.find((r) => r.vendor === d.vendor && r.stage === run.parent.stage
                                     && r.name === run.parent.name);
    chain.unshift(parent
      ? h("a", { href: link(parent.vendor, parent.name) }, `${parent.stage} ${parent.name}`)
      : h("span", {}, `${run.parent.stage} ${run.parent.name} (gone)`));
    run = parent;
  }
  if (!chain.length) return null;
  const parts = [h("span", { class: "label" }, "built on")];
  chain.forEach((item, i) => parts.push(i ? h("span", { class: "arrow" }, "→") : null, item));
  return h("div", { class: "lineage" }, parts);
}

// --- requests for a person (right) ----------------------------------------------------------

const KIND_VERB = { action: "Done", question: "Send answer", confirm: "Send" };

function requestKey(r) { return `${r.vendor}/${r.run}/${r.id}`; }

async function answer(request, outcome, button) {
  const key = requestKey(request);
  const text = (S.drafts[key] || "").trim();
  if (outcome === "done" && request.kind !== "action" && !text) {
    alert("Type the answer first.");
    return;
  }
  button.disabled = true;
  try {
    await api(`${runPath(request.vendor, request.run)}/requests/${request.id}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, outcome }),
    });
    delete S.drafts[key];
    await refreshRuns();
    if (S.route.run) await refreshDetail();
  } catch (error) {
    alert(`Could not answer ${request.id}: ${error.message}`);
    button.disabled = false;
  }
}

function pendingCard(request) {
  const key = requestKey(request);
  const textarea = h("textarea", {
    placeholder: request.kind === "action" ? "Optional note on what you did…" : "Your answer…",
    oninput: (e) => { S.drafts[key] = e.target.value; },
    onkeydown: (e) => {
      if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) done.click();
    },
    id: `answer-${key}`,
  });
  textarea.value = S.drafts[key] || "";
  const done = h("button", { class: "button primary", onclick: (e) => answer(request, "done", e.target) },
    KIND_VERB[request.kind] || "Done");
  const cannot = h("button", { class: "button", onclick: (e) => answer(request, "cannot", e.target) },
    "Can't do it");
  const elsewhere = !(request.vendor === S.route.vendor && request.run === S.route.run);
  return h("div", { class: "request" },
    h("div", { class: "r-head" },
      h("span", { class: "id" }, request.id),
      h("span", { class: "chip human" }, request.kind),
      request.session ? h("span", {}, `session ${String(request.session).padStart(2, "0")}`) : null,
      request.source === "paused" ? h("span", { class: "chip" }, "session paused") : null,
      h("span", {}, "· asked ", since(request.created_ts * 1000))),
    elsewhere ? h("div", { class: "hint" },
      h("a", { href: link(request.vendor, request.run) }, `${request.vendor}/${request.run}`)) : null,
    h("div", { class: "question" }, request.question),
    textarea,
    h("div", { class: "actions" }, done, cannot),
    h("div", { class: "hint" }, "⌘/Ctrl+Enter sends. The answer goes back to the agent as the tool result."));
}

function answeredCard(request) {
  const a = request.answer;
  return h("div", { class: "request answered" },
    h("div", { class: "r-head" },
      h("span", { class: "id" }, request.id),
      h("span", { class: `chip ${a.outcome === "cannot" ? "red" : a.outcome === "withdrawn" ? "" : "green"}` }, a.outcome),
      h("span", {}, `via ${a.via}`),
      h("span", {}, `· waited ${duration(a.answered_ts - request.created_ts)}`)),
    h("div", { class: "question" }, request.question),
    a.text ? h("div", { class: "answer-text" }, "→ ", a.text) : null);
}

function renderRequests() {
  const history = (S.detail?.requests || []).filter((r) => r.answer).reverse();
  const signature = JSON.stringify([S.pending, history.map((r) => [r.id, r.answer?.outcome]), S.route.run]);
  if (signature === S.signatures.requests) return;
  S.signatures.requests = signature;
  const pane = document.getElementById("requests");
  const focused = document.activeElement?.id;
  pane.replaceChildren(h("div", { class: "pane-title" }, "Requests for a person",
    S.pending.length ? h("span", { class: "count-pill" }, S.pending.length) : null));
  if (!S.pending.length) {
    pane.append(h("div", { class: "empty", style: "padding:24px 16px" }, "No agent is waiting for a person."));
  }
  for (const request of S.pending) pane.append(pendingCard(request));
  if (history.length) {
    pane.append(h("div", { class: "group-header" }, "Answered in this run"));
    for (const request of history) pane.append(answeredCard(request));
  }
  if (focused) document.getElementById(focused)?.focus();
}

function updateGlobalBadge() {
  const badge = document.getElementById("global-pending");
  const count = S.pending.length;
  document.title = count ? `(${count}) MatterLens` : "MatterLens";
  badge.classList.toggle("hidden", !count);
  badge.textContent = count === 1 ? "An agent needs a person" : `${count} requests for a person`;
  badge.onclick = () => {
    const first = S.pending[0];
    if (first) go(link(first.vendor, first.run));
    document.getElementById(`answer-${requestKey(first)}`)?.focus();
  };
}

function notifyNew() {
  const ids = new Set(S.pending.map(requestKey));
  if (S.seenRequests && "Notification" in window && Notification.permission === "granted") {
    for (const request of S.pending) {
      if (!S.seenRequests.has(requestKey(request))) {
        new Notification(`MatterLens ${request.id}: the agent needs a person`, { body: request.question.slice(0, 200) });
      }
    }
  }
  S.seenRequests = new Set([...(S.seenRequests || []), ...ids]);
}

// --- main area: header, tabs ------------------------------------------------------------

function renderHeader() {
  const d = S.detail;
  const index = d.state.phase_index ?? 0;
  const phases = [];
  d.phases.forEach((phase, i) => {
    if (i) phases.push(h("span", { class: "arrow" }, "→"));
    phases.push(h("span", { class: `phase ${i < index ? "done" : i === index ? "current" : ""}` }, phase));
  });
  const status = d.runner
    ? h("span", { class: "chip green" }, `running · pid ${d.runner.pid}`)
    : h("span", { class: "chip" }, d.phase ? "not running" : "finished");
  const tab = (name, label) => h("button", {
    class: `tab ${S.route.tab === name ? "active" : ""}`,
    onclick: () => go(link(d.vendor, d.name, name)),
  }, label);
  return h("div", { class: "run-header" },
    h("div", { class: "title" },
      h("h1", {}, `${d.vendor} / ${d.name}`),
      h("span", { class: "chip" }, d.stage),
      h("span", { class: "chip" }, d.model),
      h("span", { class: "chip" }, d.runtime),
      status),
    lineage(d),
    h("div", { class: "phases" }, phases),
    h("div", { class: "tabs" },
      tab("sessions", `Sessions (${d.state.sessions.length})`),
      d.stage === "model" ? tab("checking", "Checking Process") : null,
      tab("documents", `Documents (${d.documents.length})`),
      tab("evidence", `Evidence (${d.evidence.length})`)));
}

function renderMain() {
  const main = document.getElementById("main");
  if (!S.detail) {
    main.replaceChildren(h("div", { class: "empty" }, S.route.run ? "Loading…" : "Choose a run on the left."));
    return;
  }
  S.transcript?.stop();
  S.transcript = null;
  S.signatures.sessions = null;
  const view = h("div", { class: "view" });
  main.replaceChildren(renderHeader(), view);
  if (S.route.tab === "sessions") renderSessionsView(view);
  else if (S.route.tab === "checking") renderChainView(view);
  else renderFilesView(view, S.route.tab);
}

// --- checking: the counterexample / repair chain of a model run --------------------------

const PROPERTY = {
  NormalGuestCannotAdminister: { short: "escalation", cls: "escalation" },
  RevokedCannotOperate: { short: "persistence", cls: "persistence" },
};
const VERDICT_CHIP = { confirmed: "red", not_reproduced: "green", blocked: "amber", model_only: "" };

const PRIVILEGE = { 1: "View", 3: "Operate", 4: "Manage", 5: "Administer" };

// TLC values made shorter for reading: key halves, CAT and node subjects, fabrics.
function readable(line) {
  return line
    .replace(/\[keyPair \|-> (\w+), half \|-> "(public|private)"\]/g,
             (_, k, half) => `${half === "public" ? "pub" : "priv"}(${k})`)
    .replace(/\[type \|-> "CAT", cat \|-> \[id \|-> (\w+), version \|-> (\w+)\]\]/g, "CAT $1 v$2")
    .replace(/\[type \|-> "Node", nodeId \|-> (\w+)\]/g, "node $1")
    .replace(/<<\s*pub\((\w+)\), (\w+)\s*>>/g, "fabric $2")
    .replace(/privilege \|-> ([1345])\b/g, (_, p) => `privilege |-> ${PRIVILEGE[p]}`);
}

function propertyChip(name, sharing) {
  const p = PROPERTY[name] || { short: name, cls: "" };
  return h("span", { class: `chip prop ${p.cls}`, title: name }, `${p.short} · ${sharing}`);
}

function verdictChip(verdict) {
  if (!verdict) return null;
  return h("a", {
    class: `chip ${VERDICT_CHIP[verdict.verdict] ?? ""}`, title: verdict.summary || "",
    href: link(S.detail.vendor, verdict.run, "documents", verdict.report),
  }, `PoC: ${verdict.verdict.replace(/_/g, " ")}`);
}

function textBlock(label, text) {
  if (!text) return null;
  return h("div", { class: "field" }, h("div", { class: "label" }, label),
    h("div", { class: "markdown", html: renderMarkdown(text, (href) => href) }));
}

function traceView(round) {
  const steps = round.trace_steps || [];
  const list = h("ol", { class: "trace" });
  for (const step of steps) {
    const unnamed = step.action === "Next";
    const changes = step.number === 1 ? [] : step.changes;
    list.append(h("li", {},
      h("div", { class: "step-head" },
        h("span", { class: "num" }, step.number),
        h("span", { class: `action ${unnamed ? "muted" : ""}` },
          step.number === 1 ? "initial state" : unnamed ? "(unnamed step)" : step.action),
        step.module && step.number !== 1 ? h("span", { class: "module" }, step.module) : null),
      changes.length ? h("div", { class: "changes" }, changes.map((c) => h("div", {}, readable(c)))) : null));
  }
  return h("details", { class: "fold" },
    h("summary", {}, `Counterexample: ${steps.length} states`,
      h("span", { class: "muted" }, ` · ${steps.slice(1).map((s) => s.action).join(" → ")}`)),
    list);
}

function diffView(diff) {
  if (!diff) return null;
  const pre = h("pre", { class: "diff" });
  for (const line of diff.split("\n")) {
    const cls = line.startsWith("+++") || line.startsWith("---") ? "file"
      : line.startsWith("@@") ? "hunk" : line.startsWith("+") ? "add" : line.startsWith("-") ? "del" : "";
    pre.append(h("span", { class: cls }, line + "\n"));
  }
  return h("details", { class: "fold" }, h("summary", {}, "Model change (repair.diff)"), pre);
}

function roundCard(round) {
  const kind = round.kind === "refine" ? `refines round ${String(round.refines).padStart(2, "0")}`
    : round.kind === "model_error" ? "model error" : round.kind;
  return h("section", { class: `round-card ${round.status}`, id: `round-${round.number}` },
    h("div", { class: "round-head" },
      h("span", { class: "round-num" }, `Round ${String(round.number).padStart(2, "0")}`),
      propertyChip(round.property, round.sharing),
      kind ? h("span", { class: "chip" }, kind) : null,
      h("span", { class: `chip ${round.status === "repaired" ? "blue" : "amber"}` },
        (round.status || "in progress").replace(/_/g, " ")),
      round.finding ? h("span", { class: "chip" }, round.finding) : null,
      verdictChip(round.verdict)),
    textBlock("What the trace shows", round.trace_meaning),
    textBlock("Root cause", round.root_cause),
    textBlock("Repair", round.repair),
    round.assumptions?.length ? h("div", { class: "field" }, h("div", { class: "label" }, "Rests on"),
      h("ul", {}, round.assumptions.map((a) => h("li", {}, a)))) : null,
    Object.keys(round.witness_changes || {}).length ? h("div", { class: "field" },
      h("div", { class: "label" }, "Witnesses changed"),
      h("ul", {}, Object.entries(round.witness_changes).map(([w, why]) => h("li", {}, h("code", {}, w), `: ${why}`))))
      : null,
    round.problems?.length ? h("div", { class: "field" }, h("div", { class: "label" }, "Problems"),
      h("ul", {}, round.problems.map((p) => h("li", {}, p)))) : null,
    traceView(round),
    diffView(round.diff),
    round.status === "repaired" ? checkMatrix(round.check, "Check after this repair") : null);
}

// A round's check matrix: each property per sharing, with its verdict, the
// distinct states TLC explored (all of them when the property holds; up to
// the shortest counterexample when it does not) and the time.
function checkMatrix(cells, title) {
  if (!cells?.length) return null;
  const count = (n) => (n ?? 0).toLocaleString("en-US");
  const secs = (x) => duration(x ?? 0);
  const structure = cells.find((c) => c.kind === "structure");
  const witnesses = cells.filter((c) => c.kind === "witness");
  const properties = cells.filter((c) => c.kind === "property");
  const sharings = [...new Set(properties.map((c) => c.sharing))];
  const names = [...new Set(properties.map((c) => c.invariant))];
  const head = h("tr", {}, h("th", {}, ""), sharings.map((sh) => h("th", {}, sh)));
  const rows = names.map((name) => h("tr", {},
    h("th", { title: name }, (PROPERTY[name] || { short: name }).short),
    sharings.map((sh) => {
      const c = properties.find((x) => x.invariant === name && x.sharing === sh);
      if (!c) return h("td", {}, "");
      const bad = c.verdict === "violated";
      return h("td", { class: bad ? "bad" : c.verdict === "ok" ? "good" : "other" },
        h("div", {}, bad ? `violated (${c.trace_length})` : c.verdict),
        h("div", { class: "muted" }, `${count(c.distinct_states)} states · ${secs(c.seconds)}`));
    })));
  const reached = witnesses.filter((c) => c.verdict === "violated").length;
  const notes = [
    structure ? `structure ${structure.verdict}: ${count(structure.distinct_states)} states, ${secs(structure.seconds)}` : null,
    witnesses.length ? `witnesses reachable: ${reached}/${witnesses.length}` : null,
  ].filter(Boolean).join(" · ");
  return h("div", { class: "field check-matrix" },
    h("div", { class: "label" }, title),
    h("table", {}, h("thead", {}, head), h("tbody", {}, rows)),
    notes ? h("div", { class: "muted notes" }, notes) : null);
}

async function renderChainView(view) {
  const d = S.detail;
  const page = h("div", { class: "chain-page" }, h("div", { class: "empty" }, "Loading…"));
  view.append(page);
  let chain;
  try {
    chain = await api(`${runPath(d.vendor, d.name)}/chain`);
  } catch (error) {
    page.replaceChildren(h("div", { class: "empty" }, `Cannot load the checking rounds: ${error.message}`));
    return;
  }
  if (!chain.rounds.length) {
    page.replaceChildren(h("div", { class: "empty" }, "No checking rounds yet."));
    return;
  }
  const strip = h("div", { class: "chain-strip" });
  chain.rounds.forEach((round, i) => {
    if (i) strip.append(h("span", { class: "arrow" }, "→"));
    const p = PROPERTY[round.property] || { short: round.property, cls: "" };
    strip.append(h("a", {
      class: `chain-node ${p.cls} ${round.status}`, title: round.root_cause || "",
      onclick: () => document.getElementById(`round-${round.number}`)?.scrollIntoView({ behavior: "smooth" }),
    },
    h("span", { class: "round-num" }, String(round.number).padStart(2, "0")),
    h("span", {}, `${p.short} · ${round.sharing}`),
    round.verdict ? h("span", { class: `vdot ${round.verdict.verdict}`, title: `PoC: ${round.verdict.verdict}` }) : null));
  });
  const summary = h("div", { class: "chain-summary" },
    h("span", {}, `${chain.rounds.length} rounds`),
    chain.status && chain.status !== "in_progress"
      ? h("span", { class: `chip ${chain.status === "all_hold" ? "green" : "amber"}` },
        chain.status_text || chain.status)
      : h("span", { class: "chip blue" }, "checking in progress"),
    chain.validation ? h("span", { class: "muted" }, "PoC verdicts from ",
      h("a", { href: link(d.vendor, chain.validation) }, chain.validation)) : null);
  const initial = chain.initial_check
    ? h("section", { class: "round-card initial" },
      h("div", { class: "round-head" }, h("span", { class: "round-num" }, "Round 00"),
        h("span", { class: "muted" }, "the model as built from the profile")),
      checkMatrix(chain.initial_check, "Initial check"))
    : null;
  page.replaceChildren(summary, strip, ...[initial].filter(Boolean),
    ...chain.rounds.map(roundCard), chainEnd(chain));
}

// How the chain ended, below the last round.
function chainEnd(chain) {
  const last = chain.rounds[chain.rounds.length - 1];
  const end = h("div", { class: "chain-end" });
  if (!chain.status || chain.status === "in_progress") {
    end.append("Checking is still running.");
    return end;
  }
  const text = {
    all_hold: `No further counterexample: every property holds after round ${String(last.number).padStart(2, "0")}'s repair.`,
    set_aside: "No further counterexample apart from the cells set aside as not repairable.",
  }[chain.status] || `Ended: ${chain.status_text || chain.status}.`;
  end.append(text);
  if (chain.open.length) {
    end.append(h("ul", {}, chain.open.map((o) => h("li", {},
      typeof o === "string" ? o : `${o.property} / ${o.sharing}`))));
  }
  return end;
}

// --- sessions -------------------------------------------------------------------------------

function selectedSession() {
  const sessions = S.detail.state.sessions;
  return sessions.find((s) => s.directory === `sessions/${S.route.rest}`) || null;
}

function renderSessionList() {
  const pane = document.getElementById("session-list");
  if (!pane) return;
  const sessions = S.detail.state.sessions;
  const selected = selectedSession();
  const signature = JSON.stringify([sessions, selected?.directory]);
  if (signature === S.signatures.sessions) return;
  S.signatures.sessions = signature;
  pane.replaceChildren();
  if (!sessions.length) pane.append(h("div", { class: "empty" }, "No sessions yet."));
  for (const session of [...sessions].reverse()) {
    const stats = session.stats || {};
    const live = session.outcome === "running";
    pane.append(h("div", {
      class: `session-row ${session === selected ? "active" : ""} ${session.continues ? "continuation" : ""}`,
      onclick: () => go(link(S.detail.vendor, S.detail.name, "sessions", session.directory.replace(/^sessions\//, ""))),
    },
    h("div", { class: "head" },
      live ? h("span", { class: "dot running" }) : null,
      h("span", { class: "num" }, String(session.number).padStart(2, "0")),
      h("span", {}, session.phase),
      outcomeChip(session.outcome)),
    h("div", { class: "meta" },
      [dateTime(session.started), duration(stats.duration), stats.steps ? `${stats.steps} steps` : ""]
        .filter(Boolean).join(" · "),
      session.continues ? ` · continues ${String(session.continues).padStart(2, "0")}` : ""),
    session.summary ? h("div", { class: "summary", title: session.summary }, session.summary) : null));
  }
}

function vitals(session) {
  const stats = session.stats || {};
  const u = stats.usage || {};
  const item = (label, value) => h("span", {}, h("span", { class: "label" }, label), value);
  return h("div", { class: "vitals", id: "vitals" },
    outcomeChip(session.outcome),
    item("steps", stats.steps ?? 0),
    item("tools", stats.tool_calls ?? 0),
    item("in", tokens(u.input_tokens)),
    item("out", tokens(u.output_tokens)),
    item("reasoning", tokens(u.reasoning_tokens)),
    item("cache read", tokens(u.cache_read_tokens)),
    item("time", duration(stats.duration) || "–"),
    h("span", { class: "spacer" }),
    session.harness_session_id ? h("span", { class: "muted", title: "harness session id" }, session.harness_session_id) : null,
    h("a", { href: link(S.detail.vendor, S.detail.name, "documents", `${session.directory}/prompt.md`) }, "prompt"));
}

function renderSessionsView(view) {
  const sessions = S.detail.state.sessions;
  if (!S.route.rest && sessions.length) {
    const last = sessions[sessions.length - 1];
    history.replaceState(null, "", link(S.detail.vendor, S.detail.name, "sessions", last.directory.replace(/^sessions\//, "")));
    S.route = parseRoute();
  }
  const list = h("div", { class: "list-pane", id: "session-list" });
  const content = h("div", { class: "content-pane", style: "position:relative" });
  view.append(list, content);
  renderSessionList();
  const session = selectedSession();
  if (!session) {
    content.append(h("div", { class: "empty" }, "No session selected."));
    return;
  }
  const scroller = h("div", { class: "transcript" });
  content.append(vitals(session), scroller);
  S.transcript = new Transcript(scroller, S.detail.vendor, S.detail.name, session.directory, null, S.detail.path);
  S.transcript.prompt();
  S.transcript.setLive(session.outcome === "running");
  S.transcript.load();
}

function updateSessionsView() {
  renderSessionList();
  const session = selectedSession();
  const old = document.getElementById("vitals");
  if (session && old) old.replaceWith(vitals(session));
  if (S.transcript && session) S.transcript.setLive(session.outcome === "running");
}

// --- transcript -------------------------------------------------------------------------------

const HUMAN_TOOLS = /(^|_)(ask_human|wait_for_human)$/;

class Transcript {
  constructor(container, vendor, run, session, subagent, runDir, nested = false) {
    Object.assign(this, { container, vendor, run, session, subagent, runDir, nested });
    this.lastSeq = -1;
    this.group = null;
    this.live = false;
    this.follow = true;
    this.stopped = false;
    this.loading = false;
    if (!nested) {
      this.tail = h("div", { class: "live-tail hidden" });
      container.append(this.tail);
      container.addEventListener("scroll", () => {
        this.follow = container.scrollHeight - container.scrollTop - container.clientHeight < 8;
        if (this.follow) this.jump?.remove();
      });
    }
  }

  stop() { this.stopped = true; }

  setLive(live) {
    this.live = live;
    if (this.tail) {
      this.tail.classList.toggle("hidden", !live);
      this.renderTail();
    }
  }

  renderTail() {
    if (!this.tail || !this.live) return;
    this.tail.replaceChildren(h("span", { class: "dot running" }), "running",
      this.lastTs ? h("span", {}, " · last event ", since(this.lastTs)) : null);
  }

  query() {
    const sub = this.subagent ? `&subagent=${encodeURIComponent(this.subagent)}` : "";
    return `session=${encodeURIComponent(this.session)}${sub}`;
  }

  async load() {
    if (this.loading || this.stopped) return;
    this.loading = true;
    try {
      for (;;) {
        const page = await api(`${runPath(this.vendor, this.run)}/events?${this.query()}&after=${this.lastSeq}`);
        if (this.stopped) return;
        this.append(page.events);
        if (!page.more) break;
      }
    } catch (error) {
      this.add(h("div", { class: "message error" }, `Could not load events: ${error.message}`));
    } finally {
      this.loading = false;
    }
  }

  add(el) {
    if (this.tail) this.container.insertBefore(el, this.tail);
    else this.container.append(el);
  }

  prompt() {
    const block = h("div", { class: "message prompt block" });
    const body = h("div", { class: "bbody markdown" });
    let loaded = false;
    const head = h("div", { class: "bhead msg-head", onclick: async () => {
      block.classList.toggle("open");
      if (!loaded) {
        loaded = true;
        const text = await fetch(fileUrl(this.vendor, this.run, `${this.session}/prompt.md`)).then((r) => r.text());
        body.innerHTML = renderMarkdown(text, (href) => href);
      }
    } }, h("span", { class: "chevron" }, "▸"), h("span", { class: "role" }, "Prompt"),
    h("span", { class: "muted" }, "what MatterLens sent to the agent for this session"));
    block.append(head, body);
    this.add(block);
  }

  append(events) {
    if (!events.length) return;
    for (const event of events) {
      this.lastSeq = Math.max(this.lastSeq, event.seq);
      if (event.ts_ms) this.lastTs = event.ts_ms;
      this.render(event);
    }
    this.renderTail();
    if (!this.nested) {
      if (this.follow) this.container.scrollTop = this.container.scrollHeight;
      else if (!this.jump?.isConnected) {
        this.jump = h("button", { class: "jump", onclick: () => {
          this.container.scrollTop = this.container.scrollHeight;
          this.jump.remove();
        } }, "↓ new events");
        this.container.parentElement.append(this.jump);
      }
    }
  }

  render(event) {
    if (event.kind === "step") return;
    if (event.kind === "tool_call" && !HUMAN_TOOLS.test(event.tool || "")) {
      if (!this.group) {
        this.groupCount = 0;
        this.groupLabel = h("span", {});
        this.group = h("div", { class: "tool-group" },
          h("div", { class: "ghead" }, "⚙ ", this.groupLabel, h("span", { class: "time" }, clock(event.ts_ms))));
        this.add(this.group);
      }
      this.groupCount += 1;
      this.groupLabel.textContent = this.groupCount === 1 ? "1 tool call" : `${this.groupCount} tool calls`;
      this.group.append(this.toolBlock(event));
      return;
    }
    this.group = null;
    if (event.kind === "text") {
      this.add(h("div", { class: "message" },
        h("div", { class: "msg-head" }, h("span", { class: "role" }, "Agent"), h("span", { class: "time" }, clock(event.ts_ms))),
        h("div", { class: "markdown", html: renderMarkdown(event.text || "", (href) => this.resolve(href)) })));
    } else if (event.kind === "reasoning") {
      const text = (event.text || "").trim();
      if (!text) return;
      const block = h("div", { class: "block thinking" },
        h("div", { class: "bhead", onclick: () => block.classList.toggle("open") },
          h("span", { class: "chevron" }, "▸"), h("span", { class: "label" }, "Thinking"),
          h("span", { class: "preview" }, text.split("\n")[0].slice(0, 160))),
        h("div", { class: "bbody" }, text));
      this.add(block);
    } else if (event.kind === "tool_call") {
      this.add(this.humanBlock(event));
    } else if (event.kind === "compaction") {
      const tokens = event.pre_tokens ? ` from ${Math.round(event.pre_tokens / 1000)}k tokens` : "";
      const head = h("div", { class: "compaction-line" },
        h("span", {}, `Context compacted (${event.trigger || "auto"})${tokens}`),
        h("span", { class: "time" }, clock(event.ts_ms)));
      if (event.summary) {
        const block = h("div", { class: "block thinking" },
          h("div", { class: "bhead", onclick: () => block.classList.toggle("open") },
            h("span", { class: "chevron" }, "▸"), h("span", { class: "label" }, "Summary"),
            h("span", { class: "preview" }, event.summary.split("\n")[0].slice(0, 160))),
          h("div", { class: "bbody" }, event.summary));
        this.add(h("div", {}, head, block));
      } else {
        this.add(head);
      }
    } else if (event.kind === "error") {
      this.add(h("div", { class: "message error" },
        h("div", { class: "msg-head" }, h("span", { class: "role" }, "Error"), h("span", { class: "time" }, clock(event.ts_ms))),
        h("div", {}, event.message || "")));
    }
  }

  // Links in agent text: relative paths are files of the run.
  resolve(href) {
    if (/^[a-z]+:|^#/.test(href)) return href;
    const path = href.startsWith(this.runDir) ? href.slice(this.runDir.length + 1) : href.replace(/^\.\//, "");
    return link(this.vendor, this.run, path.startsWith("evidence/") ? "evidence" : "documents", path);
  }

  shortPath(value) {
    if (typeof value !== "string") return value;
    return this.runDir && value.startsWith(this.runDir + "/") ? value.slice(this.runDir.length + 1) : value;
  }

  summary(event) {
    const input = event.input;
    if (input === null || input === undefined) return "";
    if (typeof input !== "object") return String(input);
    if (input.command) return `$ ${input.command}`;
    if (input.filePath) return this.shortPath(input.filePath) +
      (input.offset ? ` @${input.offset}` : "") + (input.content ? ` (${input.content.split("\n").length} lines)` : "");
    if (input.pattern) return `${input.pattern}${input.path ? "  in " + this.shortPath(input.path) : ""}`;
    if (input.description) return input.description;
    if (input.url) return input.url;
    const compact = JSON.stringify(input);
    return compact === "{}" ? "" : compact.replace(/^\{|\}$/g, "").slice(0, 200);
  }

  toolBlock(event) {
    const seconds = event.duration_ms != null ? event.duration_ms / 1000 : null;
    const status = event.status === "error" ? "error" : event.status === "completed" ? "" : "unknown";
    const block = h("div", { class: "block tool" });
    const body = h("div", { class: "bbody" });
    let built = false;
    block.append(
      h("div", { class: "bhead", onclick: () => {
        if (getSelection().toString()) return;
        if (!built) { built = true; this.fillTool(body, event); }
        block.classList.toggle("open");
      } },
      h("span", { class: "chevron" }, "▸"),
      h("span", { class: `outcome ${status}` }),
      h("span", { class: "tool-name" }, event.tool),
      h("span", { class: "tool-preview", title: this.summary(event) }, this.summary(event)),
      event.images?.length ? h("span", { class: "pill" }, `${event.images.length} image`) : null,
      event.subagent ? h("span", { class: "pill", style: "color:var(--accent-green)" }, "subagent") : null,
      seconds != null ? h("span", { class: `pill ${seconds > 30 ? "slow" : ""}` }, duration(seconds)) : null),
      body);
    if (event.subagent || event.images?.length) {
      // Show these without a click: they are what one looks for.
      built = true;
      this.fillTool(body, event);
      if (event.images?.length) block.classList.add("open");
    }
    return block;
  }

  fillTool(body, event) {
    const input = event.input;
    if (input && typeof input === "object" && input.command) {
      body.append(h("div", { class: "section-label" }, input.description || "command"),
        h("pre", { class: "io command" }, input.command));
    } else if (input !== undefined && input !== null) {
      const text = typeof input === "string" ? input : JSON.stringify(input, (k, v) => this.shortPath(v), 2);
      body.append(h("div", { class: "section-label" }, "input"), h("pre", { class: "io" }, text));
    }
    if (event.output !== undefined && event.output !== null && event.output !== "") {
      const out = h("pre", { class: "io" }, String(event.output));
      body.append(h("div", { class: "section-label" }, event.status === "error" ? "error" : "output"), out);
      if (event.output_length) {
        const more = h("button", { class: "more-button", onclick: async () => {
          more.disabled = true;
          const full = await api(`${runPath(this.vendor, this.run)}/event?${this.query()}&seq=${event.seq}`);
          out.textContent = full.output;
          more.remove();
        } }, `Show all ${event.output_length.toLocaleString()} characters`);
        body.append(more);
      }
    }
    if (event.images?.length) {
      const base = this.subagent ? `${this.session}/subagents/${this.subagent}` : this.session;
      body.append(h("div", { class: "images" }, event.images.map((path) => {
        const src = fileUrl(this.vendor, this.run, `${base}/${path}`);
        return h("img", { src, loading: "lazy", onclick: () => showImage(src) });
      })));
    }
    if (event.subagent) {
      const nested = h("div", { class: "nested" });
      const block = h("div", { class: "block subagent" });
      let loaded = false;
      block.append(h("div", { class: "bhead", onclick: () => {
        block.classList.toggle("open");
        if (!loaded) {
          loaded = true;
          new Transcript(nested, this.vendor, this.run, this.session, event.subagent, this.runDir, true).load();
        }
      } }, h("span", { class: "chevron" }, "▸"), "Subagent transcript ", h("span", { class: "chip" }, event.subagent.slice(0, 16))),
      h("div", { class: "bbody" }, nested));
      body.append(block);
    }
  }

  humanBlock(event) {
    const input = event.input || {};
    const asking = /ask_human$/.test(event.tool);
    const output = String(event.output || "");
    const waiting = /^No answer to /.test(output);
    const seconds = event.duration_ms != null ? event.duration_ms / 1000 : null;
    return h("div", { class: "human-call" },
      h("div", { class: "hc-head" },
        "🙋 ", asking ? `Asked a person (${input.kind || "action"})` : `Waited for ${input.request_id || "a person"}`,
        seconds != null ? h("span", { class: "pill" }, duration(seconds)) : null,
        h("span", { class: "time" }, clock(event.ts_ms))),
      asking ? h("div", { class: "q" }, input.question || "") : null,
      h("div", { class: "a" }, waiting ? h("span", { class: "muted" }, output) : output));
  }
}

function showImage(src) {
  const modal = h("div", { class: "modal", onclick: () => modal.remove() }, h("img", { src }));
  document.body.append(modal);
}

// --- documents and evidence -------------------------------------------------------------------

const IMAGE = /\.(png|jpe?g|gif|webp|svg)$/i;

function renderFilesView(view, tab) {
  const d = S.detail;
  const files = tab === "evidence" ? d.evidence : d.documents;
  const list = h("div", { class: "list-pane" });
  const content = h("div", { class: "content-pane" });
  view.append(list, content);
  let current = S.route.rest;
  if (!current && files.length) {
    const preferred = ["journal.md", "cloud-api.md"].find((f) => files.includes(f));
    current = preferred || files[0];
  }
  for (const file of files) {
    const label = tab === "evidence" ? file.replace(/^evidence\//, "") : file;
    list.append(h("a", {
      class: `file-row ${file === current ? "active" : ""}`, title: file, href: link(d.vendor, d.name, tab, file),
    }, label));
  }
  if (!files.length) list.append(h("div", { class: "empty" }, "Nothing yet."));
  if (current) showFile(content, current);
}

async function showFile(content, path) {
  const d = S.detail;
  const url = fileUrl(d.vendor, d.name, path);
  const doc = h("div", { class: "doc" });
  content.replaceChildren(doc);
  doc.append(h("div", { class: "path" }, path, h("a", { href: url, target: "_blank" }, "raw")));
  if (IMAGE.test(path)) {
    doc.append(h("img", { class: "full", src: url }));
    return;
  }
  const response = await fetch(url);
  if (!response.ok) {
    doc.append(h("div", { class: "empty" }, `Cannot open ${path}.`));
    return;
  }
  const type = response.headers.get("Content-Type") || "";
  if (!/^text\/|json|javascript/.test(type)) {
    doc.append(h("div", { class: "empty" }, "Binary file — ", h("a", { href: url }, "download")));
    return;
  }
  let text = await response.text();
  const limit = 400000;
  const cut = text.length > limit;
  if (cut) text = text.slice(0, limit);
  if (/\.md$/i.test(path)) {
    const dir = path.includes("/") ? path.slice(0, path.lastIndexOf("/") + 1) : "";
    const resolve = (href, image) => {
      if (/^[a-z]+:|^#/.test(href)) return href;
      const target = normalize(dir + href.replace(/#.*$/, ""));
      if (image) return fileUrl(d.vendor, d.name, target);
      return link(d.vendor, d.name, target.startsWith("evidence/") ? "evidence" : "documents", target);
    };
    doc.append(h("div", { class: "markdown", html: renderMarkdown(text, resolve) }));
  } else {
    if (/json/.test(type)) {
      try { text = JSON.stringify(JSON.parse(text), null, 2); } catch { /* keep as is */ }
    }
    doc.append(h("pre", { class: "raw" }, text));
  }
  if (cut) doc.append(h("div", { class: "muted" }, "(cut off; open raw for the whole file)"));
}

function normalize(path) {
  const parts = [];
  for (const part of path.split("/")) {
    if (part === "..") parts.pop();
    else if (part && part !== ".") parts.push(part);
  }
  return parts.join("/");
}

// --- refresh loop -------------------------------------------------------------------------------

async function refreshRuns() {
  try {
    [S.runs, S.pending] = await Promise.all([api("/api/runs"), api("/api/requests")]);
  } catch {
    return;
  }
  renderRuns();
  notifyNew();
  updateGlobalBadge();
  renderRequests();
  openFirstRun();
}

// With nothing chosen on the first load, open the newest model run's checking
// chain (or else the newest run), so a bundled example shows at once.
function openFirstRun() {
  if (S.autoOpened || S.route.run || !S.runs?.length) return;
  S.autoOpened = true;
  const model = S.runs.find((r) => r.stage === "model");
  const run = model || S.runs[0];
  go(link(run.vendor, run.name, model ? "checking" : "sessions"));
}

async function refreshDetail() {
  const { vendor, run } = S.route;
  if (!run) return;
  let detail;
  try {
    detail = await api(runPath(vendor, run));
  } catch {
    return;
  }
  if (vendor !== S.route.vendor || run !== S.route.run) return;
  const structure = (x) => JSON.stringify([x.documents, x.evidence, x.phase, !!x.runner, x.state.sessions.length]);
  const rebuild = !S.detail || structure(S.detail) !== structure(detail);
  S.detail = detail;
  if (rebuild) {
    const scroll = S.transcript?.container.scrollTop;
    const keep = S.route.tab === "sessions" && S.transcript && selectedSession();
    if (!keep) renderMain();
    else {
      document.querySelector(".run-header")?.replaceWith(renderHeader());
      updateSessionsView();
      if (scroll !== undefined && !S.transcript.follow) S.transcript.container.scrollTop = scroll;
    }
  } else if (S.route.tab === "sessions") {
    updateSessionsView();
  }
  renderRequests();
}

async function applyRoute() {
  const previous = S.route;
  S.route = parseRoute();
  const runChanged = previous.vendor !== S.route.vendor || previous.run !== S.route.run;
  if (runChanged) {
    // Opening a run (e.g. from a request's link) shows its vendor's runs; a
    // page load keeps the folds as they were.
    if (previous.run && S.route.vendor && listPrefs.folded.delete(S.route.vendor)) {
      localStorage.setItem("runs.folded", JSON.stringify([...listPrefs.folded]));
    }
    S.detail = null;
    S.signatures = {};
    renderMain();
    renderRuns();
    await refreshDetail();
    renderMain();
  } else if (S.detail) {
    renderMain();
  }
}

let ticks = 0;
async function tick() {
  ticks += 1;
  if (ticks % 2 === 0) await refreshRuns();
  if (S.route.run && ticks % 2 === 1) await refreshDetail();
  if (S.transcript?.live) await S.transcript.load();
}

function startClock() {
  setInterval(() => {
    for (const el of document.querySelectorAll("[data-since]")) el.textContent = ago(Number(el.dataset.since));
  }, 1000);
}

function setupNotifications() {
  const button = document.getElementById("notify");
  if (!("Notification" in window) || Notification.permission !== "default") return;
  button.classList.remove("hidden");
  button.onclick = async () => {
    await Notification.requestPermission();
    button.classList.add("hidden");
  };
}

window.addEventListener("hashchange", applyRoute);
setupNotifications();
startClock();
await refreshRuns();
if (!location.hash && S.runs.length) history.replaceState(null, "", link(S.runs[0].vendor, S.runs[0].name));
await applyRoute();
setInterval(tick, 1500);
