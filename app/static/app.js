let sessionId = null;

const $ = (selector) => document.querySelector(selector);

async function createSession() {
  const response = await fetch("/api/session", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title: "Interactive theatre session" }),
  });
  const data = await response.json();
  sessionId = data.id;
  $("#status-text").textContent = `Session ${sessionId}`;
  $("#messages").innerHTML = '<div class="message assistant"><strong>Assistant</strong>Try generating an OSC fader command, an MSC cue, or a feedback notch.</div>';
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;",
  }[character]));
}

function renderProtocol(data) {
  const target = $("#protocol");
  target.className = "protocol";
  target.innerHTML = `
    <div class="protocol-grid">
      ${data.error ? `<div class="error">${escapeHtml(data.error)}</div>` : ""}
      ${data.address ? `<div><span class="eyebrow">OSC address</span><pre>${escapeHtml(data.address)}</pre></div>` : ""}
      ${data.hex ? `<div><span class="eyebrow">Exact hex frame</span><pre>${escapeHtml(data.hex)}</pre></div>` : ""}
      ${data.args ? `<div><span class="eyebrow">Decoded arguments</span><pre>${escapeHtml(JSON.stringify(data.args, null, 2))}</pre></div>` : ""}
      ${data.command ? `<div><span class="eyebrow">MSC command</span><pre>${escapeHtml(JSON.stringify(data, null, 2))}</pre></div>` : ""}
      ${data.cuts ? `<div><span class="eyebrow">Guardrailed notch set</span><pre>${escapeHtml(JSON.stringify(data, null, 2))}</pre></div>` : ""}
    </div>`;
}

function appendMessage(role, content) {
  const element = document.createElement("div");
  element.className = `message ${role}`;
  element.innerHTML = `<strong>${role === "user" ? "Operator" : "Assistant"}</strong>${escapeHtml(
    typeof content === "string" ? content : JSON.stringify(content, null, 2)
  )}`;
  $("#messages").appendChild(element);
  $("#messages").scrollTop = $("#messages").scrollHeight;
}

$("#chat-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const input = $("#chat-input");
  const message = input.value.trim();
  if (!message || !sessionId) return;
  appendMessage("user", message);
  input.value = "";
  const response = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, message }),
  });
  const data = await response.json();
  if (!response.ok) {
    appendMessage("assistant", data.detail || "Request failed");
    return;
  }
  appendMessage("assistant", data.message || data);
  if (data.address || data.hex || data.command || data.cuts) renderProtocol(data);
});

function renderAnalysis(data) {
  const target = $("#analysis");
  target.className = "analysis";
  const metrics = [
    ["RT60", data.rt60_s == null ? "N/A" : `${data.rt60_s} s`],
    ["STI estimate", data.sti_estimate ?? "N/A"],
    ["Gain before feedback", data.gain_before_feedback_db == null ? "N/A" : `${data.gain_before_feedback_db} dB`],
    ["Ring frequency", data.ring_hz == null ? "N/A" : `${data.ring_hz} Hz`],
  ];
  target.innerHTML = `
    <div class="metric-grid">
      ${metrics.map(([name, value]) => `<div class="metric"><span>${escapeHtml(name)}</span><strong>${escapeHtml(value)}</strong></div>`).join("")}
    </div>
    ${data.filename ? `<p class="limitations">Source: ${escapeHtml(data.filename)} (${data.duration_s}s at ${data.sample_rate_hz} Hz)</p>` : ""}
    ${data.limitations ? `<p class="limitations">${data.limitations.map(escapeHtml).join("<br>")}</p>` : ""}`;
}

$("#synthetic").addEventListener("click", async () => {
  const response = await fetch("/api/synthetic/scenario?rt60=1.2&seed=1", { method: "POST" });
  const data = await response.json();
  renderAnalysis(data);
});

$("#wav").addEventListener("change", async (event) => {
  const file = event.target.files[0];
  if (!file) return;
  $("#status-text").textContent = `Analyzing ${file.name}`;
  const form = new FormData();
  form.append("file", file);
  const response = await fetch("/api/acoustics/analyze", { method: "POST", body: form });
  const data = await response.json();
  if (!response.ok) {
    $("#analysis").className = "analysis";
    $("#analysis").innerHTML = `<p class="error">${escapeHtml(data.detail || "Analysis failed")}</p>`;
  } else {
    renderAnalysis(data);
  }
  $("#status-text").textContent = sessionId ? `Session ${sessionId}` : "Ready";
});

$("#new-session").addEventListener("click", createSession);
$("#export").addEventListener("click", () => {
  if (sessionId) window.location.href = `/api/session/${sessionId}/export`;
});

async function loadDataset() {
  try {
    const [summaryResponse, rowsResponse] = await Promise.all([
      fetch("/api/dataset/summary"),
      fetch("/api/dataset/rows?limit=5"),
    ]);
    const summary = await summaryResponse.json();
    const sample = await rowsResponse.json();
    const distributions = Object.entries(summary.categorical_distributions).map(([name, counts]) => `
      <div class="distribution">
        <strong>${escapeHtml(name)}</strong>
        <p class="limitations">${Object.entries(counts).map(([label, count]) => `${escapeHtml(label)}: ${count}`).join("<br>")}</p>
      </div>`).join("");
    const columns = sample.rows.length ? Object.keys(sample.rows[0]) : [];
    const table = `
      <div class="dataset-table-wrap">
        <table>
          <thead><tr>${columns.map((column) => `<th>${escapeHtml(column)}</th>`).join("")}</tr></thead>
          <tbody>${sample.rows.map((row) => `<tr>${columns.map((column) => `<td>${escapeHtml(row[column])}</td>`).join("")}</tr>`).join("")}</tbody>
        </table>
      </div>`;
    $("#dataset").className = "dataset";
    $("#dataset").innerHTML = `
      <p><strong>${summary.rows.toLocaleString()}</strong> rows across <strong>${summary.columns.length}</strong> columns</p>
      <p class="limitations">${escapeHtml(summary.modeling_warning)}</p>
      <div class="distribution-grid">${distributions}</div>
      <div class="eyebrow">First five rows</div>${table}`;
  } catch (error) {
    $("#dataset").innerHTML = `<p class="error">Dataset summary unavailable.</p>`;
  }
}

createSession();
loadDataset();
