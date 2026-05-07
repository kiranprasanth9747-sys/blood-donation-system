function toast(title, msg) {
  const t = document.getElementById("toast");
  document.getElementById("toastTitle").textContent = title;
  document.getElementById("toastMsg").textContent = msg;
  t.classList.add("show");
  setTimeout(() => t.classList.remove("show"), 2500);
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function setButtonBusy(button, busy, busyText = "Please wait...") {
  if (!button) return;
  if (busy) {
    button.dataset.originalText = button.textContent;
    button.textContent = busyText;
    button.disabled = true;
    return;
  }
  if (button.dataset.originalText) {
    button.textContent = button.dataset.originalText;
  }
  button.disabled = false;
}

async function api(path, options = {}) {
  const res = await fetch(path, {
    credentials: "same-origin",
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || "Request failed");
  }
  return data;
}

function statusBadge(status) {
  const s = String(status || "").toLowerCase();
  if (s === "approved") return '<span class="badge good">Approved</span>';
  if (s === "rejected") return '<span class="badge bad">Rejected</span>';
  if (s === "completed") return '<span class="badge good">Completed</span>';
  return '<span class="badge warn">Pending</span>';
}

async function getSession() {
  const data = await api("/api/auth/me", { method: "GET" });
  return data.user;
}

async function refreshNav() {
  try {
    const user = await getSession();
    const badge = document.getElementById("sessionBadge");
    const navLogin = document.getElementById("navLogin");
    const navRegister = document.getElementById("navRegister");
    const navLogout = document.getElementById("navLogout");
    const navDashboard = document.getElementById("navDashboard");
    const navAdmin = document.getElementById("navAdmin");

    if (!user) {
      if (badge) badge.textContent = "Guest";
      navLogin.classList.remove("hidden");
      navRegister.classList.remove("hidden");
      navLogout.classList.add("hidden");
      navDashboard.classList.add("hidden");
      navAdmin.classList.add("hidden");
      return null;
    }

    if (badge) badge.textContent = user.role.toUpperCase();
    navLogin.classList.add("hidden");
    navRegister.classList.add("hidden");
    navLogout.classList.remove("hidden");
    navDashboard.classList.remove("hidden");
    if (user.role === "admin") navAdmin.classList.remove("hidden");
    else navAdmin.classList.add("hidden");
    return user;
  } catch {
    return null;
  }
}

async function logout(evt) {
  if (evt) evt.preventDefault();
  try {
    await api("/api/auth/logout", { method: "POST" });
    window.location.href = "/home";
  } catch (err) {
    toast("Error", err.message);
  }
}

window.BloodApp = {
  api,
  toast,
  getSession,
  refreshNav,
  statusBadge,
  escapeHtml,
  setButtonBusy,
};
