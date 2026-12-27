"use strict";
const inBrowser = document.documentElement.dataset.runtime === "browser";
const $ = (id) => document.getElementById(id);
const node = (tag, text = "", cls = "") => {
  const e = document.createElement(tag);
  e.textContent = text;
  e.className = cls;
  return e;
};
const button = (text, click, cls = "") => {
  const b = node("button", text, cls);
  b.onclick = click;
  return b;
};
const fmt = (v) =>
  v == null
    ? "—"
    : typeof v === "number"
      ? v.toLocaleString("en-US", { maximumFractionDigits: 5 })
      : String(v);
const pct = (v) => (v == null ? "—" : (100 * v).toFixed(1) + "%");
const mono = (t) => node("span", t, "mono");
const sentence = (t) => node("p", t);
const json = (x) => node("pre", JSON.stringify(x, null, 2));
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
let archive,
  rides,
  metrics,
  health,
  last,
  csv = "",
  selected = 0,
  archivePath = "V2",
  timer,
  step = 0,
  seq = 0,
  exp = "E001",
  current,
  auto = false;
const overview = $("overview");
function error(msg) {
  $("error").hidden = !msg;
  $("error").textContent = msg || "";
}
async function get(url, asText = false) {
  const r = await fetch(
    inBrowser ? "." + url + (asText ? ".csv" : ".json") : url,
  );
  if (!r.ok) throw Error("Could not load " + url);
  return asText ? r.text() : r.json();
}
function table(cols, values) {
  const sc = node("div", "", "scroll"),
    t = node("table"),
    head = t.createTHead().insertRow();
  cols.forEach((c) => head.append(node("th", c)));
  const body = t.createTBody();
  values.forEach((r) => {
    let tr = body.insertRow();
    r.forEach((v) => tr.append(node("td", v)));
  });
  sc.append(t);
  return sc;
}
function rideTable() {
  const [cols, ...rows] = rides
    .trim()
    .split(/\r?\n/)
    .map((r) => r.split(","));
  return table(cols, rows);
}
function opening() {
  const a = archive.traces.V2[0],
    ref = archive.references[0];
  $("openingClaim").textContent = fmt(+archive.plans[0][4]) + " registrations";
  $("openingCount").textContent =
    a.operation.toUpperCase() + " → " + fmt(a.actual) + " rows";
  $("openingSum").textContent =
    archive.plans[0][0].toUpperCase() + " → " + fmt(ref.actual);
}
function chooseActive(box, target) {
  for (const b of box.querySelectorAll("button")) {
    b.classList.toggle("active", b === target);
    b.setAttribute("aria-pressed", b === target);
  }
}
function scrollChoice(box, b) {
  if (box.scrollWidth > box.clientWidth)
    box.scrollLeft = b.offsetLeft - box.offsetLeft - 8;
}
const stages = [
  "AI claim",
  "Source dataset",
  "Auditor’s operation",
  "Reconstruction",
  "Verdict & evidence",
];
function showStep(i) {
  clearTimeout(timer);
  step = i;
  document.dispatchEvent(new CustomEvent("camera", { detail: i }));
  const title = stages[i],
    trace = archive.traces.V2[0],
    ref = archive.references[0],
    data = rides
      .trim()
      .split(/\r?\n/)
      .slice(1)
      .map((r) => +r.split(",")[1]);
  const active = $("steps").children[i];
  chooseActive($("steps"), active);
  scrollChoice($("steps"), active);
  const panel = node("div");
  panel.append(mono("0" + (i + 1) + "   /   " + title));
  const h = (t) => node("h3", t),
    big = (t) => node("div", t, "big");
  if (i === 0)
    panel.append(
      h("“" + archive.text + "”"),
      sentence(
        "Qwen3 summarized seven days of bike rentals. The registered column counts rentals by registered riders, not unique people.",
      ),
    );
  if (i === 1)
    panel.append(
      rideTable(),
      sentence(
        "UCI Bike Sharing · April 1–7, 2011. One row represents one day.",
      ),
    );
  if (i === 2)
    panel.append(
      h(trace.semantic.canonical),
      big(fmt(trace.actual) + " rows"),
      sentence(
        "The auditor counted nonempty cells. That tells us how many days had data, not how many rentals occurred.",
      ),
    );
  if (i === 3)
    panel.append(
      h(archive.traces.oracle[0].operation + " " + archive.plans[0][1]),
      big(fmt(ref.actual)),
      sentence(data.map((x) => fmt(x)).join(" + ")),
      sentence(
        "Summing the seven daily values reconstructs the requested total.",
      ),
    );
  if (i === 4)
    panel.append(
      h("Right verdict. Wrong reason."),
      node("p", "Verdict matches · " + trace.verdict, "good"),
      node(
        "p",
        "Evidence fails · " +
          trace.operation.toUpperCase() +
          " instead of " +
          archive.plans[0][0].toUpperCase(),
        "bad",
      ),
      sentence(
        "Both results disagree with " +
          fmt(+archive.plans[0][4]) +
          ". Only the sum answers the question.",
      ),
      button(
        "Try this dataset in Audit Lab",
        () => {
          location.hash = "lab";
          loadSample("rides");
        },
        "link",
      ),
    );
  $("stage").replaceChildren(panel);
  $("back").disabled = i === 0;
  $("next").textContent = i === 4 ? "Inspect evidence →" : "Next step →";
  if (i === 4) auto = false;
  $("auto").textContent = auto
    ? "Ⅱ   Pause sequence"
    : i === 4
      ? "↻   Replay sequence"
      : "▶   Play sequence";
  if (auto) timer = setTimeout(() => showStep(i + 1), 4800);
}
function initStory() {
  stages.forEach((s, i) => {
    const b = button(s, () => {
      auto = false;
      showStep(i);
    });
    b.prepend(node("span", "0" + (i + 1)));
    $("steps").append(b);
  });
  $("next").onclick = () => {
    auto = false;
    if (step < 4) showStep(step + 1);
    else {
      archivePath = "V2";
      selected = -1;
      location.hash = "evidence";
    }
  };
  $("back").onclick = () => {
    auto = false;
    showStep(Math.max(0, step - 1));
  };
  $("auto").onclick = () => {
    auto = !auto;
    showStep(step === 4 ? 0 : step);
  };
}
function inspectNode(k, a, profile, arch) {
  const box = node("div", "", "inspection");
  const metric = (name, value) => {
    const el = node("div");
    el.append(node("small", name), node("strong", fmt(value)));
    return el;
  };
  const facts = (...items) => {
    const line = node("div", "", "facts");
    line.append(...items);
    box.append(line);
  };
  const expand = (label, value) => {
    const d = node("details");
    d.append(node("summary", label), json(value));
    box.append(d);
  };
  const col = a.variables.join(", ") || "rows";
  if (k === "Claim") {
    box.append(node("h3", a.text));
    facts(metric("Claim ID", a.id), metric("Reported", a.expected));
    if (a.dependencies.length)
      box.append(sentence("Depends on claims " + a.dependencies.join(", ")));
  } else if (k === "CSV") {
    box.append(
      arch ? rideTable() : table(Object.keys(profile.columns), profile.preview),
    );
    box.append(
      node(
        "p",
        arch
          ? "UCI Bike Sharing · Seven daily observations"
          : fmt(profile.rows) + " rows · Preview of the first five records",
        "note",
      ),
    );
  } else if (k === "Columns") {
    const all = arch
      ? rides.split("\n")[0].trim().split(",")
      : Object.keys(profile.columns);
    const used = new Set([...a.variables, ...a.filters.map((f) => f[0])]);
    box.append(
      table(
        ["Column", "Type", "Role"],
        all.map((c) => [
          c,
          arch
            ? c === "dteday"
              ? "Date"
              : "Integer"
            : profile.columns[c].dtype,
          used.has(c) ? "Selected" : "—",
        ]),
      ),
    );
    if (!arch) expand("Column statistics", profile.columns);
  } else if (k === "Subset") {
    facts(
      metric("Selected rows", a.rows.length),
      metric("Conditions", a.filters.length),
    );
    box.append(
      node(
        "p",
        a.filters.map((f) => f.join(" ")).join(" AND ") ||
          (a.rows.length ? "No row filters applied." : "No rows selected."),
        "summarytext",
      ),
    );
    expand("Zero-based row indices", a.rows);
  } else if (k === "Result") {
    facts(
      metric(
        "Reported",
        a.expected != null && Number.isFinite(+a.expected)
          ? +a.expected
          : a.expected,
      ),
      metric("Reconstructed", a.actual),
      metric("Difference", a.delta),
    );
    if (a.actual == null) box.append(node("p", a.category, "note"));
  } else if (k === "Operation") {
    box.append(
      node(
        "h3",
        a.operation
          ? a.operation.toUpperCase() + "(" + col + ")"
          : "No executable operation",
      ),
    );
    if (arch)
      box.append(
        node(
          "p",
          a.operation === "count"
            ? "Count the nonempty daily records."
            : rides
                .trim()
                .split(/\r?\n/)
                .slice(1)
                .map((r) => fmt(+r.split(",")[1]))
                .join(" + ") +
                " = " +
                fmt(a.actual),
          "summarytext",
        ),
      );
    for (const item of a.steps) {
      if (typeof item === "string") box.append(sentence(item));
      else if (item && typeof item === "object")
        box.append(
          table(
            ["Intermediate", "Value"],
            Object.entries(item)
              .filter(([, v]) => !Array.isArray(v))
              .map(([key, v]) => [key, fmt(v)]),
          ),
        );
    }
    if (a.steps.length) expand("Raw calculations", a.steps);
  } else if (k === "Interpretation") {
    box.append(
      node("h3", a.semantic.canonical || "No canonical operation"),
      node("p", a.semantic.validation || a.category, "note"),
    );
    expand("Interpretation record", a.semantic);
  } else {
    box.append(
      node("h3", a.verdict, a.verdict),
      sentence(a.category),
      node("p", a.requires, "note"),
    );
    expand("Complete claim record", a);
  }
  return box;
}
function trace(box, a, profile, arch = false) {
  const root = node("div", "", "trace");
  root.append(
    node("div", a.verdict, "tag " + a.verdict),
    node("h3", a.text),
    node("p", a.category + "  ·  " + a.severity + " severity", "note"),
  );
  const cards = [
    "CSV",
    "Columns",
    "Subset",
    ...(a.semantic ? ["Interpretation"] : []),
    "Operation",
    "Result",
    "Claim",
    "Verdict",
  ];
  const graph = node("div", "", "nodes"),
    detail = node("div", "", "nodeDetail");
  cards.forEach((k, i) => {
    let b = button("", () => {
      chooseActive(graph, b);
      detail.replaceChildren(
        node("small", k + " / " + (i + 1).toString().padStart(2, "0")),
        inspectNode(k, a, profile, arch),
      );
      if (k === "CSV")
        detail.append(node("p", "SHA-256 · " + a.source, "note"));
      if ((k === "Claim" || k === "Verdict") && !arch && a.dependencies.length)
        for (const id of a.dependencies) {
          const n = last.claims.findIndex((c) => c.id === id);
          if (n >= 0)
            detail.append(
              button(
                "Inspect claim " + id,
                () => {
                  selectClaim(n);
                  if (current === "evidence") explore();
                },
                "link",
              ),
            );
        }
    });
    const icons = {
      CSV: "db",
      Columns: "bars",
      Subset: "trace",
      Interpretation: "pulse",
      Operation: "labicon",
      Result: "bars",
      Claim: "fileicon",
      Verdict: "check",
    };
    b.innerHTML =
      '<svg aria-hidden="true"><use href="#' + icons[k] + '"/></svg>';
    b.append(node("span", k));
    if (i) graph.append(node("span", "", "wire"));
    graph.append(b);
    if (k === "Result") b.click();
  });
  root.append(graph, detail);
  box.replaceChildren(root);
}
function explore() {
  const source = $("source"),
    box = $("explorer");
  source.replaceChildren(
    new Option("E009 · Archived bike rental investigation", "-1"),
  );
  if (last)
    last.claims.forEach((a, i) =>
      source.add(new Option("Audit " + a.id + " · " + a.text.slice(0, 75), i)),
    );
  if (!last?.claims[selected]) selected = -1;
  source.value = String(selected);
  source.onchange = () => {
    selected = Number(source.value);
    explore();
  };
  box.replaceChildren();
  if (selected >= 0) {
    const area = node("div");
    box.append(
      node(
        "p",
        "Live audit · No independent reference label. Inspect the calculation before trusting the verdict.",
        "note",
      ),
      area,
    );
    trace(area, last.claims[selected], last.profile);
    return;
  }
  const choices = node("div", "", "compare"),
    area = node("div");
  for (const k of ["V2", "oracle"]) {
    const a = archive.traces[k][0],
      correct = archive.evidence[k];
    const b = button("", () => {
      archivePath = k;
      chooseActive(choices, b);
      trace(area, a, null, true);
    });
    b.append(
      mono(k === "V2" ? "Archived V2" : "Reference calculation"),
      node(
        "b",
        a.operation.toUpperCase() +
          "(" +
          a.variables.join(", ") +
          ") → " +
          fmt(a.actual),
      ),
      node(
        "div",
        a.verdict +
          " · Verdict " +
          (a.verdict === archive.gold ? "matches" : "differs"),
        "note",
      ),
      node(
        "span",
        correct ? "✓ Evidence matches" : "× Evidence fails",
        correct ? "good" : "bad",
      ),
    );
    choices.append(b);
    if (k === archivePath) b.click();
  }
  const fork = node("div", "", "fork");
  fork.append(node("span", archive.text));
  const branches = node("div", "", "branches");
  branches.innerHTML =
    '<svg viewBox="0 0 800 48" preserveAspectRatio="none" aria-hidden="true"><path d="M400 0V9Q400 24 380 24H220Q200 24 200 40V48"/><path d="M400 0V9Q400 24 420 24H580Q600 24 600 40V48"/></svg>';
  box.append(fork, branches, choices, area);
}
const samples = {
  sample:
    "Count rows is 24.\nShare region=East is 50%.\nMissing cost is 0.\nCost causes units.\nSales look healthy.",
  second:
    "Trend units by year is up.\nCount rows is 26 | chart: 30.\nMedian units is 50.",
  rides:
    "Sum registered is 12658.\nCount registered is 7.\nSum registered is 13846.",
};
function updateBuilder() {
  const op = $("op").value,
    col = $("column").value,
    filter = $("filter").value;
  const rows = op === "Count rows";
  $("measure").hidden = rows;
  $("match").hidden = !filter;
  $("condition").required = !!filter;
  const expected = $("expected").value;
  const value = $("condition").value.trim();
  const safe =
    !filter ||
    (/^[\p{L}\p{N}_ .-]+$/u.test(value) &&
      !/(?:\band\b|\bwhere\b|\bis\b|\bwas\b|\bequals\b|\.\s)/i.test(value));
  const valid = (rows || col) && safe && /^-?\d+(\.\d+)?$/.test(expected);
  $("syntax").value =
    !rows && !col
      ? "No compatible column. Use a numeric single-word header."
      : filter && value && !safe
        ? "Use a simple category name or number."
        : op +
          (rows ? "" : " " + col) +
          (filter ? " where " + filter + "=" + (value || "…") : "") +
          " is " +
          (expected || "…");
  $("construct").querySelector("button").disabled = !valid;
}
let fields = [];
function refreshFields() {
  const prev = $("column").value;
  const supported = fields.filter(([k, dtype]) =>
    $("op").value === "Count"
      ? k.toLowerCase() !== "rows"
      : $("op").value === "Missing" || !dtype || /int|float/i.test(dtype),
  );
  $("column").replaceChildren(...supported.map(([k]) => new Option(k, k)));
  if (supported.some(([k]) => k === prev)) $("column").value = prev;
  updateBuilder();
}
function loadFields(profile) {
  const prev = $("filter").value;
  fields = (
    profile
      ? Object.entries(profile.columns).map(([k, m]) => [k, m.dtype])
      : csv
          .split(/\r?\n/, 1)[0]
          .split(",")
          .map((k) => [k.replace(/^"|"$/g, ""), null])
  ).filter(([k]) => /^\w+$/.test(k));
  $("filter").replaceChildren(
    new Option("All rows", ""),
    ...fields.map(([k]) => new Option(k, k)),
  );
  if (fields.some(([k]) => k === prev)) $("filter").value = prev;
  refreshFields();
}
function initBuilder() {
  $("op").onchange = refreshFields;
  $("construct").oninput = updateBuilder;
  $("construct").onsubmit = (e) => {
    e.preventDefault();
    updateBuilder();
    if ($("construct").querySelector("button").disabled) return;
    const report = $("report"),
      next = [report.value.trimEnd(), $("syntax").value]
        .filter(Boolean)
        .join("\n");
    if (next.length > 5000) {
      $("syntax").value = "Shorten the report before adding another claim.";
      return;
    }
    report.value = next;
    report.dispatchEvent(new Event("input"));
    report.focus();
    report.scrollTop = report.scrollHeight;
    $("builder").open = false;
  };
  loadFields();
}
function resultSummary(a) {
  const reasons = {
    UNSUPPORTED:
      "The dataset cannot establish this claim. No contrary value was proved.",
    UNVERIFIABLE:
      "The check could not be completed. Check the wording, units and available rows.",
    VERIFIED: "The reconstructed value matches the claim.",
    CONTRADICTED:
      a.category === "Value mismatch"
        ? "The computed value disagrees with the claim."
        : "The declared method or related evidence conflicts with the calculation.",
  };
  const box = node("span", "", "values");
  const percent = ["share", "change"].includes(a.operation);
  for (const [name, value] of [
    ["Claimed", a.expected],
    ["Computed", a.actual],
    ["Difference", a.delta],
  ]) {
    const col = node("span");
    col.append(node("small", name));
    const v =
      typeof value === "string" &&
      value.trim() !== "" &&
      Number.isFinite(+value)
        ? Number(value)
        : value;
    col.append(
      (name === "Difference" && v > 0 ? "+" : "") +
        fmt(v) +
        (percent && typeof v === "number"
          ? name === "Difference"
            ? " pp"
            : "%"
          : ""),
    );
    box.append(col);
  }
  return [box, node("span", reasons[a.verdict], "explain")];
}
function phase(msg) {
  $("runtime").hidden = false;
  $("runtime").textContent = msg;
}
function failure(msg) {
  busy(false, msg);
  $("retry").hidden = false;
  if (inBrowser) $("runtime").hidden = true;
}
let loadingFile = false;

function selectClaim(i) {
  selected = i;
  chooseActive($("list"), $("list").children[i]);
  trace($("inline"), last.claims[i], last.profile);
}
function invalidate() {
  last = null;
  selected = -1;
  $("save").disabled = true;
  $("expand").hidden = true;
  for (const id of ["inline", "stats", "list", "schema", "data", "explorer"])
    $(id).replaceChildren();
  $("summary").textContent = "Preview data";
}
function busy(value, message) {
  $("status").textContent = message;
  $("status").classList.toggle("busy", value);
  $("retry").hidden = true;
  $("run").disabled = value;
  if (!inBrowser)
    for (const k of ["mode", "report", "file", "sample"])
      if ($(k)) $(k).disabled = value;
  $("run").firstChild.nodeValue = value ? "Auditing… " : "Run audit ";
}
async function run() {
  if (loadingFile) return;
  const id = ++seq;
  invalidate();
  error("");
  const mode = $("mode")?.value || "offline";
  busy(
    true,
    mode === "offline"
      ? "Reconstructing calculations…"
      : "Interpreting locally with Qwen3…",
  );
  const control = new AbortController(),
    timeout = setTimeout(
      () => control.abort(),
      inBrowser ? 240000 : mode === "offline" ? 35000 : 600000,
    );
  try {
    const body = JSON.stringify({ csv, report: $("report").value, mode });
    if (new Blob([body]).size > 1500000)
      throw Error("The CSV and report exceed the 1.5 MB request limit.");
    let x;
    if (inBrowser) {
      if (mode !== "offline") throw Error("V2 requires local Ollama.");
      busy(true, "Preparing your audit… You can keep editing.");
      x = await window.browserAudit(body, id, phase, () => {
        if (id !== seq) return false;
        busy(true, "Checking your data…");
        return true;
      });
    } else {
      const r = await fetch("/audit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body,
        signal: control.signal,
      });
      x = await r.json();
      if (!r.ok) throw Error(x.error || "Unable to audit this dataset.");
    }
    if (id !== seq) return;
    last = x;
    const p = x.profile;
    loadFields(p);
    $("summary").textContent =
      fmt(p.rows) +
      " rows · " +
      Object.keys(p.columns).length +
      " columns · Preview";
    $("data").append(table(Object.keys(p.columns), p.preview));
    $("schema").textContent = JSON.stringify(
      { duplicates: p.duplicates, columns: p.columns },
      null,
      2,
    );
    const counts = {};
    x.claims.forEach((a, i) => {
      const b = button("", () => {
        selectClaim(i);
        $("inline").scrollIntoView({ block: "nearest" });
      });
      b.append(node("span", a.text));
      b.append(node("span", a.verdict, "tag " + a.verdict));
      b.classList.add("claimRow");
      b.append(...resultSummary(a));
      $("list").append(b);
      counts[a.severity] = (counts[a.severity] || 0) + 1;
    });
    $("stats").textContent = Object.entries(counts)
      .map(
        ([k, v]) =>
          v +
          " " +
          (k === "none"
            ? "verified"
            : k === "review"
              ? "to review"
              : k + " severity"),
      )
      .join(" · ");
    if (x.claims.length) {
      selectClaim(0);
      $("save").disabled = false;
      $("expand").hidden = false;
    } else
      $("stats").textContent = "Dataset ready. Add claims and run the audit.";
    busy(
      false,
      x.claims.length +
        " claims reviewed" +
        (mode === "semantic" ? " · V2" : ""),
    );
    if (current === "evidence") explore();
  } catch (e) {
    if (id === seq)
      failure(
        e.name === "AbortError" ? "Timed out. Try a smaller batch." : e.message,
      );
  } finally {
    clearTimeout(timeout);
  }
}
let datasetRequest = 0;
async function loadSample(k) {
  const token = ++datasetRequest;
  ++seq;
  loadingFile = true;
  busy(true, "Loading dataset…");
  invalidate();
  $("file").value = "";
  $("sample").querySelector('[value="upload"]')?.remove();
  $("sample").value = k;
  $("report").value = samples[k];
  csv = "";
  loadFields();
  try {
    const data = await get("/" + k, true);
    if (token !== datasetRequest) return;
    csv = data;
    loadingFile = false;
    loadFields();
    await run();
  } catch (e) {
    if (token === datasetRequest) {
      loadingFile = false;
      failure("Dataset unavailable. Reconnect or choose a CSV.");
    }
  }
}
function hint() {
  const semantic = $("mode")?.value === "semantic";
  $("hint").textContent = semantic
    ? "Qwen receives your claim, schema and category examples locally. Check every interpretation."
    : "";
  $("builder").hidden = semantic;
  $("formatNote").hidden = semantic;
}
function initLab() {
  initBuilder();
  if ($("localMode")) $("localMode").hidden = !health.semantic;
  $("retry").onclick = () => {
    if (csv) run();
    else if ($("sample").value === "upload") $("file").click();
    else loadSample($("sample").value);
  };
  $("privacy").textContent =
    "1.5 MB total · UTF-8 CSV. " +
    (inBrowser
      ? "Your CSV and report stay in this tab. Python downloads on first use."
      : health.semantic
        ? "Processed on this computer."
        : "Sent to the server for processing in memory. Do not upload sensitive data.") +
    " Exports contain a data preview.";
  hint();
  $("run").onclick = () => {
    run();
    if (matchMedia("(max-width:760px)").matches)
      document.querySelector(".outputs").scrollIntoView({ block: "start" });
  };
  $("help").onclick = () => $("guide").showModal();
  $("sample").onchange = () => loadSample($("sample").value);
  $("file").onclick = () => {
    $("file").value = "";
  };
  $("file").onchange = async () => {
    const f = $("file").files[0];
    if (!f) return;
    const token = ++datasetRequest;
    ++seq;
    loadingFile = true;
    invalidate();
    busy(true, "Checking CSV…");
    $("report").value = "";
    csv = "";
    $("sample").querySelector('[value="upload"]')?.remove();
    $("sample").add(new Option(f.name, "upload"));
    $("sample").value = "upload";
    try {
      if (f.size > 1500000) throw Error("Choose a CSV under 1.5 MB.");
      const decoded = new TextDecoder("utf-8", { fatal: true }).decode(
        await f.arrayBuffer(),
      );
      if (token !== datasetRequest) return;
      csv = decoded;
      loadingFile = false;
      loadFields();
      await run();
    } catch (e) {
      if (token === datasetRequest) {
        loadingFile = false;
        failure(e.message);
      }
    }
  };
  function stale() {
    ++seq;
    if (!loadingFile) busy(false, "");
    last = null;
    selected = -1;
    $("save").disabled = true;
    $("expand").hidden = true;
    for (const id of ["inline", "stats", "list", "explorer"])
      $(id).replaceChildren();
    $("status").textContent = "Run the audit to refresh results.";
  }
  $("report").oninput = stale;
  if ($("mode"))
    $("mode").onchange = () => {
      hint();
      stale();
    };
  $("save").onclick = () => {
    if (!last) return;
    const a = node("a");
    a.download = "veritas-audit.json";
    a.href = URL.createObjectURL(
      new Blob([JSON.stringify(last, null, 2)], { type: "application/json" }),
    );
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  };
}
const experiments = [
  [
    "Synthetic pilot",
    "81 held-out claims · Three synthetic tables with shared templates.",
    "Removing method checks reduced accuracy from 92.6% to 66.7%. Shared phrasing favors the deterministic grammar.",
  ],
  [
    "Online Retail",
    "201 controlled claims · UCI invoice records grouped by country, month and cancellation status.",
    "All 40 misses were abstentions on invoice denominators and adjacent-month changes.",
  ],
  [
    "Bike Sharing",
    "135 controlled claims · 731 daily UCI observations.",
    "Supported phrasing and explicit method annotations made this a favorable test. The next experiment changes the wording.",
  ],
  [
    "Unseen wording",
    "96 variants · 12 related groups of bike statistics.",
    "V1 abstained on every paraphrase. The arithmetic could not be evaluated because parsing failed.",
  ],
  [
    "Qwen reports",
    "16 claims · Four prompted reports on small UCI windows.",
    "Only the four maxima were correct. Literal cell matching benefited because those maxima were already in the table.",
  ],
  [
    "TableBench",
    "36 converted claims · 18 manually mapped questions and their counterclaims.",
    "The mapping supplies the operation and columns. This result cannot be compared with the original question-answering leaderboard.",
  ],
  [
    "Interpretation",
    "32 statements · Same inputs as E008. Exact interpretation requires the entire ordered plan.",
    "Only one proposed plan was exact. It described incompatible units and was correctly rejected. The executor handled all 26 computable reference plans.",
  ],
  [
    "Generalization",
    "32 new statements · 16 related groups on two synthetic tables.",
    "V2 abstained 30 times. Both its binary decisions were wrong. In 17 cases the model supplied an unexpected second argument.",
  ],
  [
    "Natural reports",
    "16 claims · Four additional Qwen reports. Only two claims were correct.",
    "V2 issued nine correct contradictions and seven abstentions. Only five of those nine decisions had correct evidence. It never verified a claim, so zero false verifications does not establish reliability.",
  ],
];
const names = {
  B1: "Qwen judge",
  B2: "Cell matching",
  B3: "Qwen + summaries",
  full: "V1 · Full",
  no_method: "No method checks",
  no_adapt: "No alias retry",
  no_graph: "No consistency checks",
  VERITAS: "V1",
  Qwen: "Qwen self-check",
  judge: "Qwen judge",
  semantic: "Parser + executor",
  V1: "V1",
  V2: "Validated V2",
};
const labels = {
  accuracy: "Accuracy",
  coverage: "Decision coverage",
  selective: "Selective accuracy",
  macro_f1: "Macro F1",
  abstention: "Abstention",
  false_verification_rate: "False verification rate",
  evidence_correct: "Evidence correctness",
};
const notes = {
  accuracy: "Correct verdicts across all claims.",
  coverage: "Fraction called verified or contradicted.",
  selective: "Accuracy among verified or contradicted decisions only.",
  macro_f1:
    "Four classes weighted equally. Absent classes score zero, so binary-only tasks have a ceiling of 0.50.",
  abstention:
    "Fraction returned as unverifiable. Unsupported is a separate verdict.",
  false_verification_rate:
    "False verifications divided by all non-verified references.",
  evidence_correct:
    "Correct traces among binary decisions. A dash means no eligible decisions or no evidence trace.",
};
function plot() {
  const k = $("metric").value,
    area = $("chart");
  area.replaceChildren();
  let data = metrics[exp];
  const i = Number(exp.slice(1)) - 1;
  function bar(name, value, tip, featured) {
    const b = button(
      "",
      () => {
        const on = b.classList.contains("pinned");
        area
          .querySelectorAll("button")
          .forEach((x) => x.classList.remove("pinned"));
        if (!on) b.classList.add("pinned");
      },
      "barrow" + (featured ? " featured" : ""),
    );
    const track = node("span", "", "track"),
      meter = node("span", "", "bar");
    meter.style.width = (value || 0) * 100 + "%";
    track.append(meter);
    b.append(
      node("span", name),
      track,
      node(
        "b",
        k === "macro_f1" && value != null ? value.toFixed(3) : pct(value),
      ),
      node("span", tip, "tip"),
    );
    area.append(b);
  }
  if (exp === "E007") {
    for (const [n, a, b] of [
      ["Exact plan", data.exact, data.n],
      ["Passed validation", data.accepted, data.n],
      ["Exact and passed", data.validated_exact, data.n],
      ["Gold plan execution", data.oracle_correct, data.computable],
    ]) {
      bar(n, a / b, a + " of " + b + " statements", true);
    }
  } else {
    for (const [key, m] of Object.entries(data)) {
      const v = k === "macro_f1" ? (m.macro_f1 ?? m.macro) : m[k],
        n = m.n || 81;
      bar(
        names[key],
        v,
        n +
          " claims · " +
          Math.round(n * m.accuracy) +
          " correct · " +
          Math.round(n * m.coverage) +
          " binary decisions",
        ["V1", "V2", "VERITAS", "full"].includes(key),
      );
    }
    area.append(node("p", notes[k], "note"));
  }
  $("finding").replaceChildren(
    mono("Failure analysis"),
    sentence(experiments[i][2]),
  );
}
function sourceLink(i) {
  const sources = [
    ["Synthetic tables · Seeds 713–717", "data"],
    ["UCI Online Retail · Monthly aggregates", "expansion"],
    ["UCI Bike Sharing · Daily records", "expansion"],
    ["UCI Bike Sharing · Paired wording variants", "expansion"],
    ["UCI Retail & Bike Sharing · Qwen3 8B", "expansion"],
    ["TableBench · Selected questions", "expansion"],
    ["Synthetic lab & farm tables · Gold plans", "v2"],
    ["Synthetic lab & farm tables · Paired methods", "v2"],
    ["UCI Retail & Bike Sharing · Seven-row windows", "v2"],
  ];
  const [label, path] = sources[i];
  const a = node("a", label + " ↗", "link");
  a.href = "https://github.com/anyaa-v/veritas-ai-auditor/tree/dd5e327/" + path;
  a.target = "_blank";
  a.rel = "noopener";
  return a;
}
function selectExperiment(i) {
  exp = "E00" + (i + 1);
  $("mobileexp").value = i;
  const active = $("experiments").children[i];
  chooseActive($("experiments"), active);
  scrollChoice($("experiments"), active);
  $("context").replaceChildren(
    mono(
      exp +
        " / " +
        (i === 0
          ? "Pilot & ablations"
          : i > 5
            ? "Semantic compiler"
            : "External evaluation"),
    ),
    node("h3", experiments[i][0]),
    sentence(experiments[i][1]),
    sourceLink(i),
  );
  $("metricbar").hidden = i === 6;
  const metric = $("metric"),
    old = metric.value;
  metric.replaceChildren();
  for (const [key, label] of Object.entries(labels)) {
    if (
      Object.values(metrics[exp]).some(
        (m) =>
          typeof m === "object" &&
          (key in m || (key === "macro_f1" && "macro" in m)),
      )
    )
      metric.add(new Option(label, key));
  }
  if ([...metric.options].some((o) => o.value === old)) metric.value = old;
  plot();
}
function initResearch() {
  $("mobileexp").onchange = () => selectExperiment(+$("mobileexp").value);
  experiments.forEach(([title], i) => {
    $("mobileexp").add(new Option("E00" + (i + 1) + " · " + title, i));
    const b = button(title, () => selectExperiment(i));
    b.prepend(node("span", "E00" + (i + 1)));
    $("experiments").append(b);
  });
  $("metric").onchange = plot;
  selectExperiment(0);
}
function route() {
  const key = location.hash.slice(1);
  current = [
    "lab",
    "overview",
    "investigation",
    "evidence",
    "research",
  ].includes(key)
    ? key
    : "overview";
  document
    .querySelectorAll(".page")
    .forEach((x) => (x.hidden = x.id !== current));
  for (const a of document.querySelectorAll("nav a")) {
    if (a.hash === "#" + (current === "investigation" ? "overview" : current))
      a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  }
  clearTimeout(timer);
  error("");
  if (current === "investigation") {
    auto = !reduced.matches;
    showStep(0);
  }
  if (
    current === "lab" &&
    !csv &&
    !loadingFile &&
    !$("run").disabled &&
    $("sample").value !== "upload"
  )
    loadSample("sample");
  else if (current === "lab" && last?.claims[selected]) selectClaim(selected);
  if (current === "evidence") explore();
  if (current === "research") selectExperiment(+exp.slice(1) - 1);
  document.title =
    (current === "overview"
      ? "Evidence-Grounded AI Auditor"
      : $(current).querySelector("h2").textContent) + " · VERITAS";
  requestAnimationFrame(() => window.scrollTo({ top: 0, behavior: "instant" }));
}
async function init() {
  try {
    const [record, raw, original, expanded, v2, config] = await Promise.all([
      get("/case"),
      get("/rides", true),
      get("/metrics"),
      get("/expanded"),
      get("/semantic-results"),
      get("/health"),
    ]);
    archive = record;
    rides = raw;
    metrics = { ...expanded, ...v2, E001: original };
    health = config;
    document.querySelector(".skip").onclick = (e) => {
      e.preventDefault();
      $("main").focus();
    };
    opening();
    initStory();
    initLab();
    initResearch();
    route();
    window.addEventListener("hashchange", route);
  } catch (e) {
    error(e.message + " Reload the page to retry.");
  }
}
init();
