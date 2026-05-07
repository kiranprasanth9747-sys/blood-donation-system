(async function initLogin() {
  await BloodApp.refreshNav();
  const params = new URLSearchParams(window.location.search);
  const expectedRole = (params.get("role") || "").trim().toLowerCase();
  const roleHint = document.getElementById("loginRoleHint");
  const roleNote = document.getElementById("loginRoleNote");

  const validRole = ["donor", "requester", "admin"].includes(expectedRole);
  if (validRole) {
    roleHint.textContent = `${expectedRole.toUpperCase()} login`;
    roleNote.textContent = `Only ${expectedRole} accounts can login from this page.`;
  }

  const form = document.getElementById("loginForm");
  const loginBtn = document.getElementById("loginBtn");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const email = document.getElementById("loginEmail").value.trim().toLowerCase();
    const password = document.getElementById("loginPassword").value.trim();

    try {
      BloodApp.setButtonBusy(loginBtn, true, "Logging in...");
      await BloodApp.api("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({
          email,
          password,
          expected_role: validRole ? expectedRole : undefined,
        }),
      });
      const me = await BloodApp.getSession();
      window.location.href = me?.role === "admin" ? "/admin" : "/dashboard";
    } catch (err) {
      BloodApp.toast("Login failed", err.message);
    } finally {
      BloodApp.setButtonBusy(loginBtn, false);
    }
  });
})();
