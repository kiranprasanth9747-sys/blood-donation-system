(async function initDashboard() {
  const user = await BloodApp.refreshNav();

  const roleText = document.getElementById("dashboardRoleText");
  const donorDash = document.getElementById("dash-donor");
  const requesterDash = document.getElementById("dash-requester");
  const guestDash = document.getElementById("dash-guest");

  function show(section) {
    donorDash.classList.add("hidden");
    requesterDash.classList.add("hidden");
    guestDash.classList.add("hidden");
    section.classList.remove("hidden");
  }

  if (!user) {
    roleText.textContent = "Guest (not logged in)";
    show(guestDash);
    return;
  }

  roleText.textContent = `${user.role.toUpperCase()} • ${user.email}`;

  if (user.role === "donor") {
    show(donorDash);
    await loadDonorProfile();
    await loadDonorNotifications();
    bindDonorForm();
    return;
  }

  if (user.role === "requester") {
    show(requesterDash);
    await loadRequesterProfile();
    bindRequesterProfileForm();
    bindRequesterForm();
    await loadMyRequests();
    return;
  }

  if (user.role === "admin") {
    window.location.href = "/admin";
    return;
  }

  show(guestDash);

  async function loadDonorProfile() {
    try {
      const data = await BloodApp.api("/api/donor/profile");
      const donor = data.donor;
      const normalizedPhone = String(donor.phone || "")
        .replace(/\D/g, "")
        .slice(0, 10);
      document.getElementById("donorBG").value = donor.blood_group || "";
      document.getElementById("donorCity").value = donor.city || "";
      document.getElementById("donorAge").value = donor.age || "";
      document.getElementById("donorPhone").value = normalizedPhone;
      document.getElementById("donorAvailable").value = donor.available ? "1" : "0";
    } catch {
      // donor profile can be new and not yet created
    }
  }

  function bindDonorForm() {
    document.getElementById("donorForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = e.target.querySelector("button[type='submit']");
      const payload = {
        blood_group: document.getElementById("donorBG").value,
        city: document.getElementById("donorCity").value.trim(),
        age: Number(document.getElementById("donorAge").value),
        phone: document.getElementById("donorPhone").value.replace(/\D/g, ""),
        available: document.getElementById("donorAvailable").value === "1",
      };

      try {
        BloodApp.setButtonBusy(btn, true, "Saving...");
        await BloodApp.api("/api/donor/profile", {
          method: "PUT",
          body: JSON.stringify(payload),
        });
        BloodApp.toast("Saved", "Donor profile saved");
        await loadDonorNotifications();
      } catch (err) {
        BloodApp.toast("Error", err.message);
      } finally {
        BloodApp.setButtonBusy(btn, false);
      }
    });
  }

  async function loadDonorNotifications() {
    const panel = document.getElementById("donorNotifications");
    panel.innerHTML = '<span class="muted">Loading notifications...</span>';
    try {
      const data = await BloodApp.api("/api/donor/notifications");
      const list = data.notifications || [];
      if (!list.length) {
        panel.innerHTML = '<span class="muted">No notifications yet.</span>';
        return;
      }

      panel.innerHTML = list
        .map(
          (n) => `
        <div class="match-card">
          <div><b>${BloodApp.escapeHtml(n.title || "Notification")}</b></div>
          <div class="muted">${BloodApp.escapeHtml(n.message || "")}</div>
          <div class="muted">${BloodApp.escapeHtml(n.created_at || "")}</div>
        </div>
      `
        )
        .join("");
    } catch (err) {
      panel.innerHTML = `<span class="empty-row">${BloodApp.escapeHtml(err.message)}</span>`;
    }
  }

  function bindRequesterForm() {
    document.getElementById("requestForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = e.target.querySelector("button[type='submit']");
      const payload = {
        bg: document.getElementById("reqBG").value,
        city: document.getElementById("reqCity").value.trim(),
        units: Number(document.getElementById("reqUnits").value),
        reason: document.getElementById("reqReason").value.trim(),
      };

      try {
        BloodApp.setButtonBusy(btn, true, "Submitting...");
        const data = await BloodApp.api("/api/requests", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        const count = data.matches_count || 0;
        BloodApp.toast("Success", `Request created. ${count} donor matches found.`);
        await loadMyRequests();
      } catch (err) {
        BloodApp.toast("Error", err.message);
      } finally {
        BloodApp.setButtonBusy(btn, false);
      }
    });
  }

  async function loadRequesterProfile() {
    try {
      const data = await BloodApp.api("/api/requester/profile");
      const p = data.profile || {};
      const normalizedPhone = String(p.phone || "").replace(/\D/g, "").slice(0, 10);
      document.getElementById("requesterName").value = p.name || "";
      document.getElementById("requesterPhone").value = normalizedPhone;
      document.getElementById("requesterCity").value = p.city || "";
      document.getElementById("requesterAddress").value = p.address || "";
    } catch (err) {
      BloodApp.toast("Profile", err.message);
    }
  }

  function bindRequesterProfileForm() {
    document.getElementById("requesterProfileForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = e.target.querySelector("button[type='submit']");
      const payload = {
        name: document.getElementById("requesterName").value.trim(),
        phone: document.getElementById("requesterPhone").value.replace(/\D/g, ""),
        city: document.getElementById("requesterCity").value.trim(),
        address: document.getElementById("requesterAddress").value.trim(),
      };

      try {
        BloodApp.setButtonBusy(btn, true, "Saving...");
        await BloodApp.api("/api/requester/profile", {
          method: "PUT",
          body: JSON.stringify(payload),
        });
        BloodApp.toast("Saved", "Requester profile updated");
      } catch (err) {
        BloodApp.toast("Error", err.message);
      } finally {
        BloodApp.setButtonBusy(btn, false);
      }
    });
  }

  async function loadMyRequests() {
    const tbody = document.getElementById("myRequests");
    try {
      const data = await BloodApp.api("/api/requests/mine");
      const list = data.requests || [];
      if (!list.length) {
        tbody.innerHTML = '<tr><td colspan="7" class="empty-row">No requests yet.</td></tr>';
        return;
      }

      tbody.innerHTML = list
        .map(
          (r) => `
        <tr>
          <td><b>${r.id}</b></td>
          <td>${BloodApp.escapeHtml(r.bg)}</td>
          <td>${BloodApp.escapeHtml(r.city)}</td>
          <td>${r.units}</td>
          <td>${BloodApp.statusBadge(r.status)}</td>
          <td>${(r.matched_donor_ids || []).length}</td>
          <td><button class="btn small" data-match-id="${r.id}">View Matches</button></td>
        </tr>
      `
        )
        .join("");

      tbody.querySelectorAll("button[data-match-id]").forEach((btn) => {
        btn.addEventListener("click", async () => {
          const reqId = Number(btn.dataset.matchId);
          await loadRequestMatches(reqId);
        });
      });
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="7" class="empty-row">${BloodApp.escapeHtml(err.message)}</td></tr>`;
    }
  }

  async function loadRequestMatches(requestId) {
    const panel = document.getElementById("requestMatches");
    panel.innerHTML = '<span class="muted">Loading matches...</span>';
    try {
      const data = await BloodApp.api(`/api/requests/${requestId}/matches`);
      const donors = data.donors || [];
      if (!donors.length) {
        panel.innerHTML = `<span class="muted">No donor matches found for request #${requestId}.</span>`;
        return;
      }

      panel.innerHTML = donors
        .map(
          (d) => `
        <div class="match-card">
          <div><b>${BloodApp.escapeHtml(d.name)}</b> (${BloodApp.escapeHtml(d.blood_group)})</div>
          <div class="muted">${BloodApp.escapeHtml(d.city)} | ${BloodApp.escapeHtml(d.phone || "No phone")}</div>
          <div class="muted">${BloodApp.escapeHtml(d.email || "No email")}</div>
        </div>
      `
        )
        .join("");
    } catch (err) {
      panel.innerHTML = `<span class="empty-row">${BloodApp.escapeHtml(err.message)}</span>`;
    }
  }

})();
