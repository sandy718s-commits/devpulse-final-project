const TOKEN_KEY = "devpulse_jwt_token";

const apiBadge = document.getElementById("api-badge");
const navAuthBtn = document.getElementById("nav-auth-btn");
const projectsGrid = document.getElementById("projects-grid");
const refreshProjectsBtn = document.getElementById("refresh-projects-btn");
const projectSearch = document.getElementById("project-search");
const categoryPills = document.getElementById("category-pills");

let allProjects = [];
let activeCategory = "全部";

const analyzeTextBtn = document.getElementById("analyze-text-btn");
const textInput = document.getElementById("text-input");
const textResult = document.getElementById("text-result");

const checkPwBtn = document.getElementById("check-pw-btn");
const passwordInput = document.getElementById("password-input");
const pwResult = document.getElementById("pw-result");

const hashInput = document.getElementById("hash-input");
const hashEncodeBtn = document.getElementById("hash-encode-btn");
const hashDecodeBtn = document.getElementById("hash-decode-btn");
const hashResult = document.getElementById("hash-result");

const loginPanel = document.getElementById("login-panel");
const adminPanel = document.getElementById("admin-panel");
const loginForm = document.getElementById("login-form");
const fillDemoBtn = document.getElementById("fill-demo-btn");
const loginMsg = document.getElementById("login-msg");
const logoutBtn = document.getElementById("logout-btn");
const adminUserInfo = document.getElementById("admin-user-info");
const adminOverviewBox = document.getElementById("admin-overview-box");
const createProjectForm = document.getElementById("create-project-form");
const adminMsg = document.getElementById("admin-msg");

function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

function setToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function apiFetch(url, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  const token = getToken();
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  const res = await fetch(url, { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `HTTP ${res.status}`);
  }
  return data;
}

function escapeHtml(str) {
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

async function checkHealth() {
  try {
    const data = await apiFetch("/api/health");
    apiBadge.textContent = `Python ${data.python_version} 已連線`;
    apiBadge.className = "badge badge-ok";
  } catch {
    apiBadge.textContent = "API 離線";
    apiBadge.className = "badge badge-err";
  }
}

function renderCategoryPills() {
  const categories = ["全部", ...new Set(allProjects.map((p) => p.category))];
  if (!categories.includes(activeCategory)) activeCategory = "全部";
  categoryPills.innerHTML = categories
    .map(
      (cat) =>
        `<button type="button" class="pill ${cat === activeCategory ? "active" : ""}" data-cat="${escapeHtml(cat)}">${escapeHtml(cat)}</button>`
    )
    .join("");

  categoryPills.querySelectorAll(".pill").forEach((btn) => {
    btn.addEventListener("click", () => {
      activeCategory = btn.dataset.cat;
      renderCategoryPills();
      renderProjects();
    });
  });
}

function renderProjects() {
  const q = projectSearch.value.trim().toLowerCase();
  const isLoggedIn = Boolean(getToken());
  const filtered = allProjects.filter((p) => {
    const matchCat = activeCategory === "全部" || p.category === activeCategory;
    const matchQ =
      !q ||
      p.title.toLowerCase().includes(q) ||
      p.summary.toLowerCase().includes(q) ||
      (p.tags || []).some((t) => t.toLowerCase().includes(q));
    return matchCat && matchQ;
  });

  if (!filtered.length) {
    projectsGrid.innerHTML = `<p style="color: var(--muted);">沒有符合條件的作品項目。</p>`;
    return;
  }

  projectsGrid.innerHTML = filtered
    .map(
      (p) => `
    <article class="card">
      <span class="card-cat">${escapeHtml(p.category)}</span>
      <h3>${escapeHtml(p.title)}</h3>
      <p>${escapeHtml(p.summary)}</p>
      <div class="tags">
        ${(p.tags || []).map((t) => `<span class="tag">${escapeHtml(t)}</span>`).join("")}
      </div>
      <div class="card-footer">
        <a class="card-link" href="${escapeHtml(p.link || "#projects")}">查看項目 &rarr;</a>
        ${
          isLoggedIn
            ? `<button class="btn btn-sm btn-danger" onclick="deleteProject(${p.id})">刪除</button>`
            : ""
        }
      </div>
    </article>`
    )
    .join("");
}

async function loadProjects() {
  try {
    const data = await apiFetch("/api/projects");
    allProjects = data.projects || [];
    renderCategoryPills();
    renderProjects();
  } catch (err) {
    projectsGrid.innerHTML = `<p class="msg-err">無法載入作品集：${escapeHtml(err.message)}</p>`;
  }
}

projectSearch.addEventListener("input", renderProjects);

window.deleteProject = async function (id) {
  try {
    await apiFetch(`/api/projects/${id}`, { method: "DELETE" });
    await loadProjects();
    await refreshAdminState();
  } catch (err) {
    alert(`刪除失敗：${err.message}`);
  }
};

analyzeTextBtn.addEventListener("click", async () => {
  const text = textInput.value.trim();
  if (!text) return;
  try {
    const res = await apiFetch("/api/tools/text-analyze", {
      method: "POST",
      body: JSON.stringify({ text }),
    });
    const topWordsHtml = res.top_english_words.length
      ? res.top_english_words.map((w) => `<code>${escapeHtml(w.word)} (${w.count})</code>`).join(" ")
      : "無英文詞彙";

    textResult.innerHTML = `
      <div class="metric-grid">
        <div class="metric"><small>總字元數</small><strong>${res.characters}</strong></div>
        <div class="metric"><small>字詞數</small><strong>${res.words}</strong></div>
        <div class="metric"><small>有效行數</small><strong>${res.lines}</strong></div>
        <div class="metric"><small>預估閱讀</small><strong>${res.estimated_reading_seconds} 秒</strong></div>
      </div>
      <div>高頻英文關鍵詞：${topWordsHtml}</div>
    `;
    textResult.classList.remove("hidden");
  } catch (err) {
    textResult.innerHTML = `<span class="msg-err">${escapeHtml(err.message)}</span>`;
    textResult.classList.remove("hidden");
  }
});

checkPwBtn.addEventListener("click", async () => {
  const password = passwordInput.value;
  if (!password) return;
  try {
    const res = await apiFetch("/api/tools/password-check", {
      method: "POST",
      body: JSON.stringify({ password }),
    });
    pwResult.innerHTML = `
      <div class="metric-grid">
        <div class="metric"><small>強度等級</small><strong>${escapeHtml(res.strength)}</strong></div>
        <div class="metric"><small>資訊熵 (Entropy)</small><strong>${res.entropy_bits} bits</strong></div>
      </div>
      <ul style="padding-left:1.2rem; color: var(--muted);">
        ${res.suggestions.map((s) => `<li>${escapeHtml(s)}</li>`).join("")}
      </ul>
    `;
    pwResult.classList.remove("hidden");
  } catch (err) {
    pwResult.innerHTML = `<span class="msg-err">${escapeHtml(err.message)}</span>`;
    pwResult.classList.remove("hidden");
  }
});

fillDemoBtn.addEventListener("click", () => {
  document.getElementById("login-username").value = "admin";
  document.getElementById("login-password").value = "demo1234";
});

navAuthBtn.addEventListener("click", () => {
  document.getElementById("admin").scrollIntoView({ behavior: "smooth" });
});

async function refreshAdminState() {
  const token = getToken();
  if (!token) {
    loginPanel.classList.remove("hidden");
    adminPanel.classList.add("hidden");
    navAuthBtn.textContent = "管理員登入";
    return;
  }

  try {
    const [me, overview] = await Promise.all([
      apiFetch("/api/auth/me"),
      apiFetch("/api/admin/overview"),
    ]);
    loginPanel.classList.add("hidden");
    adminPanel.classList.remove("hidden");
    navAuthBtn.textContent = `已登入：${me.username}`;

    const expDate = new Date(me.expires_at * 1000).toLocaleTimeString();
    adminUserInfo.textContent = `目前身分：${me.username} (${me.role}) · Token 有效至 ${expDate}`;
    adminOverviewBox.innerHTML = `
      <div class="metric"><small>Python 版本</small><strong>${escapeHtml(overview.python_version)}</strong></div>
      <div class="metric"><small>作品數量</small><strong>${overview.project_count}</strong></div>
      <div class="metric"><small>儲存模式</small><strong>Stateless</strong></div>
    `;
  } catch {
    setToken(null);
    loginPanel.classList.remove("hidden");
    adminPanel.classList.add("hidden");
    navAuthBtn.textContent = "管理員登入";
  }
}

loginForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  loginMsg.textContent = "";
  const username = document.getElementById("login-username").value.trim();
  const password = document.getElementById("login-password").value;

  try {
    const data = await apiFetch("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
    setToken(data.access_token);
    loginMsg.textContent = "登入成功！";
    loginMsg.className = "feedback-msg msg-ok";
    await refreshAdminState();
    await loadProjects();
  } catch (err) {
    loginMsg.textContent = `登入失敗：${err.message}`;
    loginMsg.className = "feedback-msg msg-err";
  }
});

logoutBtn.addEventListener("click", async () => {
  setToken(null);
  await refreshAdminState();
  await loadProjects();
});

createProjectForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  adminMsg.textContent = "";
  const title = document.getElementById("proj-title").value.trim();
  const category = document.getElementById("proj-category").value.trim();
  const summary = document.getElementById("proj-summary").value.trim();
  const tags = document
    .getElementById("proj-tags")
    .value.split(",")
    .map((t) => t.trim())
    .filter(Boolean);
  const link = document.getElementById("proj-link").value.trim();

  try {
    await apiFetch("/api/projects", {
      method: "POST",
      body: JSON.stringify({ title, category, summary, tags, link }),
    });
    adminMsg.textContent = "已新增作品項目！";
    adminMsg.className = "feedback-msg msg-ok";
    createProjectForm.reset();
    document.getElementById("proj-category").value = "Final Project";
    document.getElementById("proj-tags").value = "Python, FastAPI, Vercel";
    document.getElementById("proj-link").value = "#projects";
    await loadProjects();
    await refreshAdminState();
  } catch (err) {
    adminMsg.textContent = `新增失敗：${err.message}`;
    adminMsg.className = "feedback-msg msg-err";
  }
});

refreshProjectsBtn.addEventListener("click", loadProjects);

async function runHashTool(mode) {
  const text = hashInput.value;
  if (!text.trim()) return;
  try {
    const res = await apiFetch("/api/tools/hash-encode", {
      method: "POST",
      body: JSON.stringify({ text, mode }),
    });
    hashResult.innerHTML = `
      <div style="word-break: break-all; display: grid; gap: 0.5rem;">
        <div><small style="color: var(--muted);">Base64 (${escapeHtml(res.mode)})</small><br/><code>${escapeHtml(res.base64_result)}</code></div>
        <div><small style="color: var(--muted);">SHA-256</small><br/><code>${escapeHtml(res.sha256)}</code></div>
      </div>
    `;
    hashResult.classList.remove("hidden");
  } catch (err) {
    hashResult.innerHTML = `<span class="msg-err">${escapeHtml(err.message)}</span>`;
    hashResult.classList.remove("hidden");
  }
}

hashEncodeBtn.addEventListener("click", () => runHashTool("encode"));
hashDecodeBtn.addEventListener("click", () => runHashTool("decode"));

// Initialize
checkHealth();
loadProjects();
refreshAdminState();
