(async function initRegister() {
  const user = await BloodApp.refreshNav();
  if (user) {
    BloodApp.toast("Session active", "Registering will switch your session to the new account.");
  }

  const roleEl = document.getElementById("regRole");
  const donorFields = document.getElementById("donorFields");
  const form = document.getElementById("registerForm");
  const btn = document.getElementById("registerBtn");

  roleEl.addEventListener("change", () => {
    donorFields.classList.toggle("hidden", roleEl.value !== "donor");
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();

    const payload = {
      role: roleEl.value,
      name: document.getElementById("regName").value.trim(),
      email: document.getElementById("regEmail").value.trim().toLowerCase(),
      password: document.getElementById("regPassword").value.trim(),
      phone: document.getElementById("regPhone").value.replace(/\D/g, ""),
      city: document.getElementById("regCity").value.trim(),
      address: document.getElementById("regAddress").value.trim(),
      blood_group: document.getElementById("regBloodGroup").value,
      age: Number(document.getElementById("regAge").value),
    };

    try {
      BloodApp.setButtonBusy(btn, true, "Registering...");
      const data = await BloodApp.api("/api/auth/register", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      BloodApp.toast("Success", data.message || "Registration successful");
      const role = data.user?.role;
      window.location.href = role === "admin" ? "/admin" : "/dashboard";
    } catch (err) {
      BloodApp.toast("Registration failed", err.message);
    } finally {
      BloodApp.setButtonBusy(btn, false);
    }
  });
})();
