(async function initSearch() {
  await BloodApp.refreshNav();

  document.getElementById("searchForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const bg = document.getElementById("searchBloodGroup").value;
    const city = document.getElementById("searchCity").value.trim();
    const submitBtn = e.target.querySelector("button[type='submit']");

    try {
      BloodApp.setButtonBusy(submitBtn, true, "Searching...");
      const params = new URLSearchParams({ blood_group: bg, city });
      const data = await BloodApp.api(`/api/donors/search?${params.toString()}`);
      render(data.donors || []);
    } catch (err) {
      BloodApp.toast("Search failed", err.message);
    } finally {
      BloodApp.setButtonBusy(submitBtn, false);
    }
  });

  function render(donors) {
    const tbody = document.getElementById("searchResults");
    document.getElementById("searchCount").textContent = `${donors.length} donors`;

    if (!donors.length) {
      tbody.innerHTML = '<tr><td colspan="6" class="empty-row">No donors found.</td></tr>';
      return;
    }

    tbody.innerHTML = donors
      .map(
        (d) => `
      <tr>
        <td><b>${BloodApp.escapeHtml(d.name)}</b></td>
        <td>${BloodApp.escapeHtml(d.blood_group)}</td>
        <td>${BloodApp.escapeHtml(d.city)}</td>
        <td>${d.phone ? BloodApp.escapeHtml(d.phone) : '<span class="muted">Login as requester</span>'}</td>
        <td>${d.email ? BloodApp.escapeHtml(d.email) : '<span class="muted">Login as requester</span>'}</td>
        <td>${d.available ? '<span class="badge good">Available</span>' : '<span class="badge bad">Not Available</span>'}</td>
      </tr>
    `
      )
      .join("");
  }
})();
