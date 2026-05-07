(async function initAdmin() {
  const user = await BloodApp.refreshNav();
  const roleText = document.getElementById("adminRoleText");
  const adminWrap = document.getElementById("adminWrap");
  const adminBlocked = document.getElementById("adminBlocked");
  const filterBG = document.getElementById("adminFilterBG");
  const clearFilterBtn = document.getElementById("clearAdminFilter");
  const tabBtnRequests = document.getElementById("tabBtnRequests");
  const tabBtnInventory = document.getElementById("tabBtnInventory");
  const tabBtnDonors = document.getElementById("tabBtnDonors");
  const tabPanelRequests = document.getElementById("tabPanelRequests");
  const tabPanelInventory = document.getElementById("tabPanelInventory");
  const tabPanelDonors = document.getElementById("tabPanelDonors");
  let allRequests = [];
  let allDonors = [];
  let allInventory = [];

  if (!user || user.role !== "admin") {
    roleText.textContent = "Access denied";
    adminBlocked.classList.remove("hidden");
    return;
  }

  roleText.textContent = `ADMIN • ${user.email}`;
  adminWrap.classList.remove("hidden");
  activateTab("requests");

  document.getElementById("refreshAdmin").addEventListener("click", async (e) => {
    e.preventDefault();
    await loadAdminData();
  });
  tabBtnRequests.addEventListener("click", () => activateTab("requests"));
  tabBtnInventory.addEventListener("click", () => activateTab("inventory"));
  tabBtnDonors.addEventListener("click", () => activateTab("donors"));
  filterBG.addEventListener("change", renderFilteredViews);
  clearFilterBtn.addEventListener("click", () => {
    filterBG.value = "";
    renderFilteredViews();
  });

  document.getElementById("inventoryForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = document.getElementById("invBtn");
    const payload = {
      blood_group: document.getElementById("invBG").value,
      quantity: Number(document.getElementById("invQty").value),
      status: document.getElementById("invStatus").value,
    };

    try {
      BloodApp.setButtonBusy(btn, true, "Saving...");
      await BloodApp.api("/api/admin/inventory", {
        method: "PUT",
        body: JSON.stringify(payload),
      });
      BloodApp.toast("Saved", "Inventory updated");
      await loadAdminData();
    } catch (err) {
      BloodApp.toast("Error", err.message);
    } finally {
      BloodApp.setButtonBusy(btn, false);
    }
  });

  await loadAdminData();

  function activateTab(tab) {
    const isRequests = tab === "requests";
    const isInventory = tab === "inventory";
    const isDonors = tab === "donors";

    tabPanelRequests.classList.toggle("hidden", !isRequests);
    tabPanelInventory.classList.toggle("hidden", !isInventory);
    tabPanelDonors.classList.toggle("hidden", !isDonors);

    tabBtnRequests.classList.toggle("primary", isRequests);
    tabBtnInventory.classList.toggle("primary", isInventory);
    tabBtnDonors.classList.toggle("primary", isDonors);
  }

  async function loadAdminData() {
    await Promise.allSettled([
      loadAdminOverview(),
      loadAllRequests(),
      loadAdminDonors(),
      loadInventory(),
      loadReport(),
    ]);
  }

  async function loadAdminOverview() {
    try {
      const data = await BloodApp.api("/api/admin/overview");
      const stats = data.stats || {};
      document.getElementById("statTotalReq").textContent = stats.total_requests || 0;
      document.getElementById("statPendingReq").textContent = stats.pending_requests || 0;
      document.getElementById("statAvailableDonors").textContent = stats.available_donors || 0;
      document.getElementById("statInventoryUnits").textContent = stats.inventory_units || 0;
    } catch (err) {
      BloodApp.toast("Overview Error", err.message);
    }
  }

  async function loadInventory() {
    try {
      const data = await BloodApp.api("/api/admin/inventory");
      allInventory = data.inventory || [];
      renderInventory();
    } catch (err) {
      const tbody = document.getElementById("adminInventory");
      tbody.innerHTML = `<tr><td colspan="3" class="empty-row">${BloodApp.escapeHtml(err.message)}</td></tr>`;
    }
  }

  async function loadReport() {
    const panel = document.getElementById("adminReport");
    try {
      const data = await BloodApp.api("/api/admin/reports");
      const r = data.report || {};
      panel.innerHTML = `
        <div><b>Generated:</b> ${BloodApp.escapeHtml(r.generated_at || "-")}</div>
        <div><b>Approved:</b> ${Number(r.approved_requests || 0)} | <b>Rejected:</b> ${Number(r.rejected_requests || 0)} | <b>Completed:</b> ${Number(r.completed_requests || 0)}</div>
        <div><b>Total Hospitals:</b> ${Number(r.total_hospitals || 0)} | <b>Available Donors:</b> ${Number(r.available_donors || 0)}</div>
      `;
    } catch (err) {
      panel.textContent = err.message;
    }
  }

  async function loadAdminDonors() {
    try {
      const data = await BloodApp.api("/api/admin/donors");
      allDonors = data.donors || [];
      renderDonors();
    } catch (err) {
      const tbody = document.getElementById("adminDonors");
      tbody.innerHTML = `<tr><td colspan="6" class="empty-row">${BloodApp.escapeHtml(err.message)}</td></tr>`;
    }
  }

  async function loadAllRequests() {
    try {
      const data = await BloodApp.api("/api/admin/requests");
      allRequests = data.requests || [];
      renderRequests();
    } catch (err) {
      const tbody = document.getElementById("adminRequests");
      tbody.innerHTML = `<tr><td colspan="7" class="empty-row">${BloodApp.escapeHtml(err.message)}</td></tr>`;
    }
  }

  function selectedBloodGroup() {
    return String(filterBG.value || "").trim().toUpperCase();
  }

  function filteredRows(rows, key) {
    const bg = selectedBloodGroup();
    if (!bg) return rows;
    return rows.filter((row) => String(row[key] || "").toUpperCase() === bg);
  }

  function renderFilteredViews() {
    renderRequests();
    renderDonors();
    renderInventory();
  }

  function renderInventory() {
    const tbody = document.getElementById("adminInventory");
    const list = filteredRows(allInventory, "blood_group");
    if (!list.length) {
      tbody.innerHTML = '<tr><td colspan="3" class="empty-row">No inventory rows for selected filter.</td></tr>';
      return;
    }

    tbody.innerHTML = list
      .map(
        (r) => `
      <tr>
        <td><b>${BloodApp.escapeHtml(r.blood_group)}</b></td>
        <td>${Number(r.quantity || 0)}</td>
        <td>${BloodApp.escapeHtml(r.status || "-")}</td>
      </tr>`
      )
      .join("");
  }

  function renderDonors() {
    const tbody = document.getElementById("adminDonors");
    const list = filteredRows(allDonors, "blood_group");
    if (!list.length) {
      tbody.innerHTML = '<tr><td colspan="6" class="empty-row">No donor data for selected filter.</td></tr>';
      return;
    }

    tbody.innerHTML = list
      .map(
        (d) => `
      <tr>
        <td><b>${BloodApp.escapeHtml(d.name)}</b></td>
        <td>${BloodApp.escapeHtml(d.blood_group)}</td>
        <td>${BloodApp.escapeHtml(d.city)}</td>
        <td>${BloodApp.escapeHtml(d.phone || "-")}</td>
        <td>${BloodApp.escapeHtml(d.email || "-")}</td>
        <td>${d.available ? '<span class="badge good">Available</span>' : '<span class="badge bad">Not Available</span>'}</td>
      </tr>
    `
      )
      .join("");
  }

  function renderRequests() {
    const tbody = document.getElementById("adminRequests");
    const list = filteredRows(allRequests, "bg");
    if (!list.length) {
      tbody.innerHTML = '<tr><td colspan="7" class="empty-row">No requests for selected filter.</td></tr>';
      return;
    }

    tbody.innerHTML = list
      .map(
        (r) => `
      <tr>
        <td><b>${r.id}</b></td>
        <td>${BloodApp.escapeHtml(r.hospital_name || r.requester || "-")}</td>
        <td>${BloodApp.escapeHtml(r.bg)}</td>
        <td>${BloodApp.escapeHtml(r.city)}</td>
        <td>${r.units}</td>
        <td>${BloodApp.statusBadge(r.status)}</td>
        <td style="display:flex; gap:8px; flex-wrap:wrap;">
          <button class="btn small good" data-id="${r.id}" data-status="approved">Approve</button>
          <button class="btn small danger" data-id="${r.id}" data-status="rejected">Reject</button>
          <button class="btn small warn" data-id="${r.id}" data-status="completed">Complete</button>
        </td>
      </tr>
    `
      )
      .join("");

    tbody.querySelectorAll("button[data-id]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = Number(btn.dataset.id);
        const status = btn.dataset.status;
        try {
          BloodApp.setButtonBusy(btn, true, "Updating...");
          await BloodApp.api(`/api/admin/requests/${id}/status`, {
            method: "PATCH",
            body: JSON.stringify({ status }),
          });
          await loadAdminData();
          BloodApp.toast("Updated", `Request #${id} set to ${status}`);
        } catch (err) {
          BloodApp.toast("Error", err.message);
        } finally {
          BloodApp.setButtonBusy(btn, false);
        }
      });
    });
  }
})();
