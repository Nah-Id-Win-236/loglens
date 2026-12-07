const $ = (selector) => document.querySelector(selector);
let current = null;
let selectedFilename = "pasted.log";
let searchVersion = 0;
let noticeTimer;

function el(tag, className = "", text = "") {
  const node = document.createElement(tag);
  node.className = className;
  node.textContent = text;
  return node;
}

function notify(message) {
  $("#notice").textContent = message;
  $("#notice").hidden = false;
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => {
    $("#notice").hidden = true;
  }, 6000);
}

async function api(path, options = {}) {
  const response = await fetch(path, options);
  if (!response.ok) {
    let message = "Request failed. Please try again.";
    const text = await response.text();
    try {
      const body = JSON.parse(text);
      message =
        typeof body.detail === "string"
          ? body.detail
          : "Check the input size and format.";
    } catch {
      if (text.length < 200) message = text;
    }
    throw new Error(message);
  }
  return response.json();
}

function jsonPost(body) {
  return {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
}

function updateInput() {
  const length = $("#log-input").value.length;
  $("#char-count").textContent =
    `${length.toLocaleString()} / 200,000 characters`;
  $("#filename").textContent = selectedFilename;
}

function activate(name) {
  for (const panel of ["workspace", "library", "history"]) {
    $(`#${panel}-panel`).hidden = panel !== name;
    $(`#${panel}-tab`).classList.toggle("active", panel === name);
    $(`#${panel}-tab`).setAttribute(
      "aria-current",
      panel === name ? "page" : "false",
    );
  }
}

function addSection(parent, label, text) {
  parent.append(el("div", "section-label", label), el("p", "", text));
}

function checkList(checks) {
  const list = el("ol");
  for (const check of checks) list.append(el("li", "", check));
  return list;
}

function incidentCard(incident) {
  const card = el("article", "incident-card");
  const top = el("div", "incident-top");
  const meta = el("div", "incident-meta");
  meta.append(
    el("span", `badge ${incident.severity}`, incident.severity.toUpperCase()),
    el(
      "span",
      "occurrences",
      `${incident.occurrences} occurrence${incident.occurrences === 1 ? "" : "s"}`,
    ),
  );
  if (incident.resolution)
    meta.append(el("span", "badge verified", "FIX SAVED"));
  top.append(meta, el("h3", "", incident.kind), el("p", "", incident.message));
  const evidence = el("div", "evidence-block");
  evidence.setAttribute("aria-label", "Source evidence");
  for (const item of incident.evidence) {
    const line = el("div", "evidence-line");
    line.append(
      el("span", "line-number", item.line),
      el("span", "evidence-code", item.text),
    );
    evidence.append(line);
  }
  const body = el("div", "incident-body");
  addSection(body, "WHAT THE LOG SHOWS", incident.observation);
  addSection(body, "POSSIBLE CAUSE · PATTERN-BASED", incident.hypothesis);
  body.append(
    el("div", "section-label", "CHECK NEXT"),
    checkList(incident.checks),
  );
  if (incident.ai) {
    const section = el("div", "ai-section");
    addSection(
      section,
      "LOCAL AI · UNVERIFIED HYPOTHESIS",
      incident.ai.hypothesis,
    );
    section.append(
      el(
        "div",
        "match-meta",
        `Cites lines ${incident.ai.evidence_lines.join(", ")}`,
      ),
      checkList(incident.ai.checks),
    );
    body.append(section);
  }
  if (incident.matches.length) {
    body.append(el("div", "section-label", "SIMILAR RESOLVED INCIDENTS"));
    for (const match of incident.matches) {
      const box = el("div", "case-match");
      box.append(
        el("b", "", match.title),
        el("p", "", match.resolution),
        el(
          "div",
          "match-meta",
          `${match.source === "demo" ? "Synthetic demo" : "User-recorded fix"} · TF-IDF similarity ${match.similarity.toFixed(2)} (not a probability)`,
        ),
      );
      body.append(box);
    }
  }
  const details = el("details");
  details.append(
    el(
      "summary",
      "",
      incident.resolution
        ? "Review or update the saved fix"
        : "Resolved it? Save what actually worked",
    ),
  );
  if (incident.resolution)
    details.append(el("p", "resolution-text", incident.resolution));
  const form = el("form");
  const field = el("textarea", "resolution-input");
  field.id = `resolution-${incident.id}`;
  field.minLength = 10;
  field.maxLength = 2000;
  field.required = true;
  field.placeholder =
    "Describe the fix you verified. This becomes searchable for future incidents.";
  field.value = incident.resolution || "";
  const label = el("label", "sr-only", "Verified resolution");
  label.htmlFor = field.id;
  const save = el("button", "save-resolution", "Save verified fix ↗");
  save.type = "submit";
  form.append(label, field, save);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    save.disabled = true;
    try {
      current = await api(
        `/api/analyses/${current.id}/incidents/${incident.id}/resolution`,
        jsonPost({ resolution: field.value }),
      );
      render(current);
      await updateLibraryCount();
      notify("Fix saved to your local incident library.");
    } catch (error) {
      notify(error.message);
    } finally {
      save.disabled = false;
    }
  });
  details.append(form);
  body.append(details);
  card.append(top, evidence, body);
  return card;
}

function render(analysis) {
  $("#results-empty").hidden = true;
  $("#results-content").hidden = false;
  $("#export-button").hidden = false;
  const stats = [
    [analysis.incidents.length, "Signal groups"],
    [
      analysis.incidents.reduce((sum, i) => sum + i.occurrences, 0),
      "Occurrences",
    ],
    [analysis.redactions, "Redaction matches"],
  ];
  $("#summary").replaceChildren(
    ...stats.map(([value, label]) => {
      const stat = el("div", "stat");
      stat.append(el("b", "", value), el("span", "", label));
      return stat;
    }),
  );
  $("#analysis-status").textContent =
    `${analysis.lines.toLocaleString()} lines · ${analysis.duration_ms.toLocaleString()} ms · ${analysis.ai_status}`;
  const cards = analysis.incidents.map(incidentCard);
  if (!cards.length)
    cards.push(
      el(
        "p",
        "",
        "No supported error or warning signatures were detected. This does not establish that the application is healthy. Try a complete Python traceback or a log with explicit ERROR / WARNING levels.",
      ),
    );
  $("#incidents").replaceChildren(...cards);
  $("#sanitized-log").textContent = analysis.sanitized_text
    .split("\n")
    .map((line, index) => `${String(index + 1).padStart(4)}  ${line}`)
    .join("\n");
}

async function updateLibraryCount() {
  const cases = await api("/api/cases");
  $("#library-count").textContent = cases.length;
}

async function loadLibrary() {
  const version = ++searchVersion;
  const q = $("#case-search").value;
  try {
    const cases = await api(`/api/cases?q=${encodeURIComponent(q)}`);
    if (version !== searchVersion) return;
    const cards = cases.map((item) => {
      const card = el("article", "library-card");
      card.append(
        el(
          "span",
          `badge ${item.source === "demo" ? "demo" : "verified"}`,
          item.source === "demo" ? "SYNTHETIC DEMO" : "USER-RECORDED FIX",
        ),
        el("h3", "", item.title),
        el("p", "", item.resolution),
      );
      return card;
    });
    $("#case-list").replaceChildren(
      ...(cards.length
        ? cards
        : [
            el(
              "p",
              "",
              "No matching incidents. Try a different search or save a fix from an investigation.",
            ),
          ]),
    );
  } catch (error) {
    notify(error.message);
  }
}

async function loadHistory() {
  try {
    const history = await api("/api/analyses");
    const rows = history.map((item) => {
      const row = el("button", "history-row");
      const title = el("div", "", item.filename);
      title.append(el("small", "", new Date(item.created_at).toLocaleString()));
      row.append(
        title,
        el(
          "span",
          "",
          `${item.incidents} groups · ${item.occurrences} occurrences ↗`,
        ),
      );
      row.addEventListener("click", async () => {
        try {
          current = await api(`/api/analyses/${item.id}`);
          selectedFilename = current.filename;
          $("#log-input").value = current.sanitized_text;
          updateInput();
          render(current);
          activate("workspace");
        } catch (error) {
          notify(error.message);
        }
      });
      return row;
    });
    $("#history-list").replaceChildren(
      ...(rows.length
        ? rows
        : [
            el("p", "", "No investigations yet. Analyse a log to get started."),
          ]),
    );
  } catch (error) {
    notify(error.message);
  }
}

$("#workspace-tab").addEventListener("click", () => activate("workspace"));
$("#library-tab").addEventListener("click", () => {
  activate("library");
  loadLibrary();
});
$("#history-tab").addEventListener("click", () => {
  activate("history");
  loadHistory();
});
let debounce;
$("#case-search").addEventListener("input", () => {
  clearTimeout(debounce);
  debounce = setTimeout(loadLibrary, 200);
});
$("#log-input").addEventListener("input", () => {
  selectedFilename = "pasted.log";
  updateInput();
});
$("#file-input").addEventListener("change", async (event) => {
  const file = event.target.files[0];
  if (!file) return;
  if (file.size > 800_000) {
    notify("Choose a text log smaller than 800 KB.");
    event.target.value = "";
    return;
  }
  const text = await file.text();
  if (text.length > 200_000 || text.includes("\0")) {
    notify("Use a plain text log of at most 200,000 characters.");
    event.target.value = "";
    return;
  }
  selectedFilename = file.name;
  $("#log-input").value = text;
  updateInput();
  event.target.value = "";
});

$("#analyze-button").addEventListener("click", async () => {
  const text = $("#log-input").value;
  if (!text.trim()) {
    notify("Paste a log or choose a sample first.");
    $("#log-input").focus();
    return;
  }
  if (text.length > 200_000) {
    notify("Please shorten the log to 200,000 characters.");
    return;
  }
  const button = $("#analyze-button");
  button.disabled = true;
  button.textContent = $("#use-ai").checked
    ? "Analysing with local AI…"
    : "Analysing…";
  $("#workspace-panel").setAttribute("aria-busy", "true");
  try {
    current = await api(
      "/api/analyses",
      jsonPost({
        text,
        filename: selectedFilename,
        use_ai: $("#use-ai").checked,
      }),
    );
    render(current);
    if (window.innerWidth < 901)
      $("#results-title").scrollIntoView({
        behavior: "smooth",
        block: "start",
      });
  } catch (error) {
    notify(error.message);
  } finally {
    button.disabled = false;
    button.replaceChildren(
      document.createTextNode("Analyse log "),
      el("span", "", "↗"),
    );
    $("#workspace-panel").setAttribute("aria-busy", "false");
  }
});

$("#export-button").addEventListener("click", () => {
  if (!current) return;
  const report = [
    `LOGLENS INVESTIGATION`,
    `File: ${current.filename}`,
    `Created: ${current.created_at}`,
    `Mode: ${current.ai_status}`,
    `Redaction matches: ${current.redactions}`,
    "",
    "Hypotheses are unverified. Similarity scores are not probabilities. Demo cases are synthetic.",
    "",
  ];
  for (const i of current.incidents) {
    report.push(
      `${i.kind} (${i.occurrences} occurrences)`,
      i.message,
      "",
      "EVIDENCE",
      ...i.evidence.map((e) => `L${e.line}: ${e.text}`),
      "",
      "OBSERVATION",
      i.observation,
      "POSSIBLE CAUSE",
      i.hypothesis,
      "CHECK NEXT",
      ...i.checks.map((c) => `- ${c}`),
    );
    if (i.ai)
      report.push(
        "LOCAL AI HYPOTHESIS",
        i.ai.hypothesis,
        `Evidence: ${i.ai.evidence_lines.join(", ")}`,
        ...i.ai.checks.map((c) => `- ${c}`),
      );
    if (i.resolution) report.push("USER-RECORDED RESOLUTION", i.resolution);
    report.push("", "---", "");
  }
  const url = URL.createObjectURL(
    new Blob([report.join("\n")], { type: "text/plain;charset=utf-8" }),
  );
  const link = el("a");
  link.href = url;
  link.download = `loglens-${current.id.slice(0, 8)}.txt`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

async function init() {
  try {
    const [samples, health] = await Promise.all([
      api("/api/samples"),
      api("/api/health"),
    ]);
    for (const sample of samples) {
      const button = el("button", "sample-button", sample.name);
      button.title = sample.description;
      button.addEventListener("click", () => {
        $("#log-input").value = sample.text;
        selectedFilename = sample.filename;
        updateInput();
      });
      $("#sample-buttons").append(button);
    }
    $("#ai-state").textContent = health.ai_configured
      ? "Configured model runs through local Ollama."
      : "Optional: configure Ollama to enable. Standard analysis works now.";
    $("#use-ai").disabled = !health.ai_configured;
    await updateLibraryCount();
  } catch (error) {
    $("#ai-state").textContent = "Unable to reach the backend.";
    notify(error.message);
  }
}
init();
