async function loadSummary() {
  const res = await fetch("/api/summary");
  const data = await res.json();
  renderStatCards(data);
  renderStageChart(data.by_stage);
  renderIndustryChart(data.by_industry_value);
  renderTopLeads(data.top_leads);
}

function renderStatCards(data) {
  const container = document.getElementById("statCards");
  container.innerHTML = `
    <div class="stat-card">
      <div class="label">Total Leads</div>
      <div class="value">${data.total_leads}</div>
    </div>
    <div class="stat-card">
      <div class="label">Open Pipeline Value</div>
      <div class="value">$${Number(data.total_pipeline_value).toLocaleString()}</div>
    </div>
    <div class="stat-card">
      <div class="label">Average Lead Score</div>
      <div class="value">${data.avg_score}</div>
    </div>
  `;
}

let stageChartInstance = null;
function renderStageChart(byStage) {
  const ctx = document.getElementById("stageChart");
  const labels = Object.keys(byStage);
  const values = Object.values(byStage);

  if (stageChartInstance) stageChartInstance.destroy();
  stageChartInstance = new Chart(ctx, {
    type: "bar",
    data: {
      labels,
      datasets: [{
        label: "Leads",
        data: values,
        backgroundColor: "#14213d",
        borderRadius: 4,
      }],
    },
    options: {
      responsive: true,
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
    },
  });
}

let industryChartInstance = null;
function renderIndustryChart(byIndustryValue) {
  const ctx = document.getElementById("industryChart");
  const labels = Object.keys(byIndustryValue);
  const values = Object.values(byIndustryValue);
  const palette = ["#fca311", "#14213d", "#00b4d8", "#8338ec", "#ef476f", "#06d6a0"];

  if (industryChartInstance) industryChartInstance.destroy();
  industryChartInstance = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels,
      datasets: [{
        data: values,
        backgroundColor: labels.map((_, i) => palette[i % palette.length]),
      }],
    },
    options: { responsive: true },
  });
}

function renderTopLeads(topLeads) {
  const tbody = document.querySelector("#topLeadsTable tbody");
  tbody.innerHTML = topLeads.map(l => `
    <tr>
      <td>${l.contact_name}</td>
      <td>${l.company_name}</td>
      <td>${l.stage}</td>
      <td>${l.score}</td>
      <td>$${Number(l.deal_value).toLocaleString()}</td>
    </tr>
  `).join("");
}

document.getElementById("refreshBtn").addEventListener("click", async () => {
  const btn = document.getElementById("refreshBtn");
  btn.disabled = true;
  btn.textContent = "Refreshing...";
  await fetch("/api/refresh", { method: "POST" });
  await loadSummary();
  btn.disabled = false;
  btn.textContent = "Refresh Scores";
});

loadSummary();
