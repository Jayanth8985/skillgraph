const app = document.getElementById("app");
const emptyState = document.getElementById("empty-state");
const errorState = document.getElementById("error-state");
const errorMessage = document.getElementById("error-message");
const candidateSelect = document.getElementById("candidate-select");
const jobSelect = document.getElementById("job-select");

let currentCandidateId = null;

async function getJSON(url) {
  const res = await fetch(url);
  if (res.status === 503) {
    const body = await res.json();
    const err = new Error(body.message || "database unavailable");
    err.isDbError = true;
    throw err;
  }
  if (!res.ok) {
    throw new Error("request failed: " + url);
  }
  return res.json();
}

function showError(msg) {
  app.hidden = true;
  emptyState.hidden = true;
  errorState.hidden = false;
  errorMessage.textContent = msg;
}

function showEmpty() {
  app.hidden = true;
  errorState.hidden = true;
  emptyState.hidden = false;
}

function showApp() {
  errorState.hidden = true;
  emptyState.hidden = true;
  app.hidden = false;
}

async function init() {
  try {
    const candidates = await getJSON("/api/candidates");
    const jobs = await getJSON("/api/jobs");

    if (candidates.length === 0) {
      showEmpty();
      return;
    }

    candidateSelect.innerHTML = candidates
      .map((c) => `<option value="${c.id}">${c.name} - ${c.location}</option>`)
      .join("");
    jobSelect.innerHTML = jobs
      .map((j) => `<option value="${j.id}">${j.title} @ ${j.company}</option>`)
      .join("");

    showApp();
    currentCandidateId = candidates[0].id;
    loadCandidate(currentCandidateId);
  } catch (err) {
    showError(err.isDbError ? err.message : "something went wrong loading the app");
  }
}

candidateSelect.addEventListener("change", (e) => {
  currentCandidateId = e.target.value;
  loadCandidate(currentCandidateId);
});

jobSelect.addEventListener("change", () => {
  loadSkillGap(currentCandidateId, jobSelect.value);
});

document.getElementById("retry-button").addEventListener("click", init);

async function loadCandidate(candidateId) {
  try {
    const profile = await getJSON(`/api/candidates/${candidateId}`);
    const matches = await getJSON(`/api/candidates/${candidateId}/recommendations`);
    const peers = await getJSON(`/api/candidates/${candidateId}/peer-recommendations`);
    const graph = await getJSON(`/api/candidates/${candidateId}/graph`);

    renderProfile(profile);
    renderMatches(matches);
    renderPeers(peers);
    renderGraph(graph);

    if (jobSelect.value) {
      loadSkillGap(candidateId, jobSelect.value);
    }
  } catch (err) {
    showError(err.isDbError ? err.message : "couldn't load this candidate");
  }
}

async function loadSkillGap(candidateId, jobId) {
  try {
    const gap = await getJSON(`/api/candidates/${candidateId}/skill-gap/${jobId}`);
    renderGap(gap);
  } catch (err) {
    showError(err.isDbError ? err.message : "couldn't load skill gap");
  }
}

function renderProfile(profile) {
  const skills = (profile.skills || [])
    .filter((s) => s.name)
    .map((s) => `<span class="skill-tag">${s.name}</span>`)
    .join("");
  const certs = (profile.certifications || [])
    .filter(Boolean)
    .map((c) => `<span class="cert-tag">${c}</span>`)
    .join("");

  document.getElementById("profile-body").innerHTML = `
    <div class="name">${profile.name}</div>
    <div class="meta">${profile.location} - ${profile.experience_years} yr(s) experience</div>
    <div>${skills || '<span class="muted">no skills recorded</span>'}</div>
    ${certs ? `<div style="margin-top:8px">${certs}</div>` : ""}
  `;
}

function renderMatches(rows) {
  const body = document.getElementById("matches-body");
  if (rows.length === 0) {
    body.innerHTML = '<p class="muted">no matches yet</p>';
    return;
  }
  let html = "<table><thead><tr><th>Job</th><th>Company</th><th>Match</th></tr></thead><tbody>";
  for (const r of rows) {
    html += `<tr>
      <td>${r.title}<div class="muted">${r.location} - ${r.seniority}</div></td>
      <td>${r.company}</td>
      <td>
        <div>${r.matched}/${r.total} skills</div>
        <div class="bar-track"><div class="bar-fill" style="width:${r.match_percent}%"></div></div>
      </td>
    </tr>`;
  }
  html += "</tbody></table>";
  body.innerHTML = html;
}

function renderPeers(rows) {
  const body = document.getElementById("peers-body");
  if (rows.length === 0) {
    body.innerHTML = '<p class="muted">no overlapping applications yet</p>';
    return;
  }
  let html = "<table><thead><tr><th>Job</th><th>Company</th><th>Applied by</th></tr></thead><tbody>";
  for (const r of rows) {
    html += `<tr><td>${r.title}</td><td>${r.company}</td><td>${r.peer_count} peer(s)</td></tr>`;
  }
  html += "</tbody></table>";
  body.innerHTML = html;
}

function renderGap(rows) {
  const body = document.getElementById("gap-body");
  if (rows.length === 0) {
    body.innerHTML = '<p class="muted">no requirements recorded for this job</p>';
    return;
  }
  let html = "<table><thead><tr><th>Skill</th><th>Status</th><th>Bridge</th></tr></thead><tbody>";
  for (const r of rows) {
    const status = r.has_skill
      ? '<span class="status-yes">have it</span>'
      : '<span class="status-no">missing</span>';
    const bridge = r.bridge_path
      ? r.bridge_path.join(" -> ")
      : r.has_skill ? "-" : "no bridge found";
    html += `<tr><td>${r.skill}</td><td>${status}</td><td class="bridge">${bridge}</td></tr>`;
  }
  html += "</tbody></table>";
  body.innerHTML = html;
}

// draws a simple circle layout: candidate in the middle, skills in a ring
// around it, related skills a bit further out, jobs/companies on the edge.
// not a real force simulation, just fixed angles - good enough to show
// the connections without pulling in a charting library.
function renderGraph(graph) {
  const canvas = document.getElementById("graph-canvas");
  const w = canvas.clientWidth || 500;
  const h = canvas.clientHeight || 300;
  const cx = w / 2;
  const cy = h / 2;

  const groups = { candidate: [], skill: [], "skill-related": [], job: [], company: [] };
  for (const n of graph.nodes) {
    if (groups[n.group]) groups[n.group].push(n);
  }

  const ringRadius = { candidate: 0, skill: 80, "skill-related": 120, job: 160, company: 160 };
  const pos = {};

  for (const group in groups) {
    const nodes = groups[group];
    const r = ringRadius[group];
    nodes.forEach((n, i) => {
      if (group === "candidate") {
        pos[n.id] = { x: cx, y: cy };
        return;
      }
      const angle = (2 * Math.PI * i) / Math.max(nodes.length, 1);
      pos[n.id] = { x: cx + r * Math.cos(angle), y: cy + r * Math.sin(angle) };
    });
  }

  const colors = {
    candidate: "#222",
    skill: "#f4a63d",
    "skill-related": "#f4a63d",
    job: "#3b6fd6",
    company: "#999",
  };

  let lines = "";
  for (const e of graph.edges) {
    const s = pos[e.source];
    const t = pos[e.target];
    if (!s || !t) continue;
    const dash = e.dashed ? 'stroke-dasharray="3,3"' : "";
    lines += `<line x1="${s.x}" y1="${s.y}" x2="${t.x}" y2="${t.y}" stroke="#ddd" stroke-width="1" ${dash} />`;
  }

  let circles = "";
  for (const n of graph.nodes) {
    const p = pos[n.id];
    if (!p) continue;
    const r = n.group === "candidate" ? 10 : n.group === "job" ? 7 : 5;
    const opacity = n.group === "skill-related" ? 0.5 : 1;
    circles += `<circle cx="${p.x}" cy="${p.y}" r="${r}" fill="${colors[n.group]}" opacity="${opacity}"><title>${n.label}</title></circle>`;
  }

  canvas.innerHTML = `<svg width="100%" height="100%" viewBox="0 0 ${w} ${h}">${lines}${circles}</svg>`;
}

init();
