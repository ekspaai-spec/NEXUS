const API = "/api/v1";
const state = {
  token: sessionStorage.getItem("nexus-token") || "",
  role: sessionStorage.getItem("nexus-role") || "",
};

function showError(element, message) {
  element.textContent = message;
  element.hidden = false;
}

function hideError(element) {
  element.hidden = true;
}

async function api(path, options = {}) {
  const headers = Object.assign({}, options.headers);
  if (state.token) headers["Authorization"] = "Bearer " + state.token;
  return fetch(API + path, Object.assign({}, options, { headers: headers }));
}

function showApp() {
  document.getElementById("login-section").hidden = true;
  document.getElementById("app-section").hidden = false;
  document.getElementById("logout-btn").hidden = false;
  const badge = document.getElementById("role-badge");
  badge.textContent = "Rol: " + state.role;
  badge.hidden = false;
  document.getElementById("upload-section").hidden = state.role !== "admin";
}

function showLogin() {
  document.getElementById("login-section").hidden = false;
  document.getElementById("app-section").hidden = true;
  document.getElementById("logout-btn").hidden = true;
  document.getElementById("role-badge").hidden = true;
  document.getElementById("answer-section").hidden = true;
  document.getElementById("chunk-section").hidden = true;
}

function renderCitations(citations) {
  const list = document.getElementById("citation-list");
  list.textContent = "";
  for (const citation of citations) {
    const item = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = citation.title + " (s. " + citation.page_start + "-" + citation.page_end + ")";
    button.addEventListener("click", async () => {
      const response = await api("/chunks/" + citation.chunk_id);
      if (response.status === 403) {
        showError(document.getElementById("query-error"), "Bu belgeye erişiminiz yok.");
        return;
      }
      if (!response.ok) return;
      const chunk = await response.json();
      document.getElementById("chunk-section").hidden = false;
      document.getElementById("chunk-title").textContent = chunk.title;
      document.getElementById("chunk-meta").textContent =
        "Sayfa " + chunk.page_start + "-" + chunk.page_end + " · Parça #" + chunk.seq;
      document.getElementById("chunk-text").textContent = chunk.text;
      document.getElementById("chunk-section").scrollIntoView({ behavior: "smooth" });
    });
    item.appendChild(button);
    list.appendChild(item);
  }
}

document.getElementById("login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const error = document.getElementById("login-error");
  hideError(error);
  const username = document.getElementById("username").value;
  const password = document.getElementById("password").value;
  const response = await fetch(API + "/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username: username, password: password }),
  });
  if (response.status === 401) {
    showError(error, "Kullanıcı adı veya parola hatalı.");
    return;
  }
  if (response.status === 423) {
    showError(error, "Hesap kilitli; yöneticinize başvurun.");
    return;
  }
  if (!response.ok) {
    showError(error, "Oturum açılamadı.");
    return;
  }
  const data = await response.json();
  state.token = data.access_token;
  state.role = data.role;
  sessionStorage.setItem("nexus-token", state.token);
  sessionStorage.setItem("nexus-role", state.role);
  showApp();
});

document.getElementById("query-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const error = document.getElementById("query-error");
  hideError(error);
  const query = document.getElementById("query-input").value;
  const response = await api("/query", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query: query, top_k: 5 }),
  });
  if (response.status === 403) {
    showError(error, "Bu belgeye erişiminiz yok.");
    return;
  }
  if (response.status === 401) {
    showLogin();
    return;
  }
  if (!response.ok) {
    showError(error, "Sorgu başarısız oldu.");
    return;
  }
  const data = await response.json();
  document.getElementById("answer-section").hidden = false;
  document.getElementById("answer-text").textContent = data.answer || "Eşleşen belge bulunamadı.";
  renderCitations(data.citations);
});

document.getElementById("upload-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = document.getElementById("upload-message");
  const file = document.getElementById("upload-file").files[0];
  const classification = document.getElementById("upload-classification").value;
  const form = new FormData();
  form.append("file", file);
  form.append("classification", classification);
  const response = await api("/documents", { method: "POST", body: form });
  if (response.status === 202) {
    message.textContent = "Belge yüklendi ve indekslendi.";
    return;
  }
  const data = await response.json().catch(() => null);
  message.textContent = (data && data.error && data.error.message) || "Yükleme başarısız.";
});

document.getElementById("logout-btn").addEventListener("click", () => {
  sessionStorage.removeItem("nexus-token");
  sessionStorage.removeItem("nexus-role");
  state.token = "";
  state.role = "";
  showLogin();
});

if (state.token) {
  showApp();
} else {
  showLogin();
}
