const formatNumber = new Intl.NumberFormat("en-US");
const formatPct = new Intl.NumberFormat("en-US", {
  style: "percent",
  maximumFractionDigits: 1
});

const state = {
  payload: null,
  reportFilter: "All"
};

const readinessTone = (score) => {
  if (score < 62) return "risk";
  if (score < 78) return "watch";
  return "ready";
};

const setText = (id, value) => {
  document.getElementById(id).textContent = value;
};

const renderSummary = ({ summary, certificationQueue }) => {
  const lowest = certificationQueue[0];
  setText("avg-readiness", `${summary.avg_readiness}`);
  setText("metric-extracts", formatNumber.format(summary.total_extracts));
  setText("metric-checks", formatNumber.format(summary.total_checks));
  setText("metric-failures", formatNumber.format(summary.failed_checks));
  setText("metric-requests", formatNumber.format(summary.open_requests));
  setText(
    "hero-summary",
    `${lowest.report_name} needs review first, with ${lowest.failed_checks} failed checks and ${lowest.critical_checks} critical checks.`
  );
};

const renderQueue = () => {
  const queue = document.getElementById("certification-queue");
  const rows = state.payload.certificationQueue.filter((row) => {
    return state.reportFilter === "All" || row.reporting_tool === state.reportFilter;
  });

  queue.innerHTML = rows
    .map((row) => {
      const tone = readinessTone(Number(row.readiness_score));
      return `
        <article class="queue-card ${tone}">
          <div class="queue-score">
            <span>${row.reporting_tool}</span>
            <strong>${row.readiness_score}</strong>
          </div>
          <div>
            <h3>${row.report_name}</h3>
            <p>${row.business_question}</p>
            <dl>
              <div><dt>Failed checks</dt><dd>${row.failed_checks}</dd></div>
              <div><dt>Critical</dt><dd>${row.critical_checks}</dd></div>
              <div><dt>Open pressure</dt><dd>${row.request_pressure}</dd></div>
            </dl>
            <b>${row.recommendation}</b>
          </div>
        </article>
      `;
    })
    .join("");
};

const renderQuality = ({ qualityQueue }) => {
  document.getElementById("quality-list").innerHTML = qualityQueue
    .slice(0, 8)
    .map((row) => {
      return `
        <div class="quality-row">
          <div>
            <span>${row.extract_id} · ${row.source_system}</span>
            <strong>${row.dimensions_impacted}</strong>
          </div>
          <div class="quality-metrics">
            <b>${row.qa_risk_score}</b>
            <small>${row.observed_exceptions} exceptions</small>
          </div>
        </div>
      `;
    })
    .join("");
};

const renderSql = ({ sqlTests }) => {
  const grouped = sqlTests.reduce((acc, row) => {
    if (!acc[row.dimension]) acc[row.dimension] = [];
    acc[row.dimension].push(row);
    return acc;
  }, {});

  document.getElementById("sql-list").innerHTML = Object.entries(grouped)
    .map(([dimension, rows]) => {
      const avgPassRate = rows.reduce((sum, row) => sum + Number(row.pass_rate), 0) / rows.length;
      return `
        <article>
          <span>${dimension}</span>
          <strong>${formatPct.format(avgPassRate)}</strong>
          <code>${rows[0].sql_pattern}</code>
        </article>
      `;
    })
    .join("");
};

const renderHandoff = ({ pivotSummary, requests, summary }) => {
  setText("confidence-pill", `Confidence ${summary.avg_confidence}`);
  document.getElementById("pivot-body").innerHTML = pivotSummary
    .sort((a, b) => Number(a.reporting_confidence) - Number(b.reporting_confidence))
    .map((row) => {
      const varianceClass = Number(row.variance) < 0 ? "negative" : "positive";
      return `
        <tr>
          <td>${row.business_unit}</td>
          <td>${row.source_system}</td>
          <td class="${varianceClass}">${row.variance}</td>
          <td>${row.reporting_confidence}</td>
        </tr>
      `;
    })
    .join("");

  document.getElementById("request-list").innerHTML = requests
    .slice(0, 7)
    .map((row) => {
      return `
        <div class="request-row">
          <span>${row.priority}</span>
          <div>
            <strong>${row.report_name}</strong>
            <small>${row.request_type} · due in ${row.days_until_due} days</small>
          </div>
        </div>
      `;
    })
    .join("");
};

const renderDigest = ({ stakeholderDigest }) => {
  document.getElementById("digest-grid").innerHTML = stakeholderDigest
    .map((row, index) => {
      return `
        <article>
          <span>${String(index + 1).padStart(2, "0")}</span>
          <h3>${row.section}</h3>
          <p>${row.message}</p>
          <b>${row.owner_action}</b>
        </article>
      `;
    })
    .join("");
};

const render = () => {
  renderSummary(state.payload);
  renderQueue();
  renderQuality(state.payload);
  renderSql(state.payload);
  renderHandoff(state.payload);
  renderDigest(state.payload);
};

const bindFilters = () => {
  document.querySelectorAll(".filter-chip").forEach((button) => {
    button.addEventListener("click", () => {
      state.reportFilter = button.dataset.filter;
      document.querySelectorAll(".filter-chip").forEach((chip) => chip.classList.remove("is-active"));
      button.classList.add("is-active");
      renderQueue();
    });
  });
};

const init = async () => {
  const response = await fetch("analysis/outputs/app_payload.json");
  state.payload = await response.json();
  bindFilters();
  render();
};

init();
