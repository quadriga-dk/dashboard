/**
 * @file dashboard-widgets.js
 * @description Fetches data and renders secondary dashboard UI components such as usage statistics, recommendations, badges, and region lists.
 */

/**
 * Fetches and renders the user recommendation statistics and visualizes the score distribution.
 */
export async function renderRecommendations() {
  try {
    const res = await fetch("data/feedback.json?v=" + new Date().getTime());
    if (!res.ok) return;
    const data = await res.json();

    let totalScore = 0;
    const counts = { 5: 0, 4: 0, 3: 0, 2: 0, 1: 0 };
    let validCount = 0;

    data.forEach(item => {
      const score = item["score"];
      if (score >= 1 && score <= 5) {
        counts[score]++;
        totalScore += score;
        validCount++;
      }
    });

    if (validCount === 0) return;

    const average = totalScore / validCount;
    const recAverageEl = document.getElementById("rec-average");
    const recCountEl = document.getElementById("rec-count");
    const recStarsEl = document.getElementById("rec-stars");
    const barsContainer = document.getElementById("rec-bars");

    if (!recAverageEl || !recCountEl || !recStarsEl || !barsContainer) return;

    recAverageEl.textContent = average.toLocaleString("de-DE", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
    recCountEl.textContent = validCount;

    const fullStars = Math.round(average);
    let starsHtml = "";
    for (let i = 0; i < fullStars; i++) starsHtml += "★ ";
    for (let i = fullStars; i < 5; i++) starsHtml += "☆ ";
    recStarsEl.textContent = starsHtml.trim();

    barsContainer.innerHTML = "";
    for (let i = 5; i >= 1; i--) {
      const count = counts[i];
      const percent = (count / validCount) * 100;
      barsContainer.innerHTML += `
        <div class="d-flex align-items-center mb-1 rec-bar-row">
          <div class="text-muted text-end pe-2 rec-bar-label">${i}</div>
          <div class="flex-grow-1 mx-2">
            <div class="progress rec-progress">
              <div class="progress-bar rec-progress-bar" role="progressbar" style="width: ${percent}%;"></div>
            </div>
          </div>
          <div class="text-muted text-end rec-bar-count">${count}</div>
        </div>
      `;
    }
  } catch (err) {
    console.warn("Could not fetch feedback.json", err);
  }
}

/**
 * Generates an HTML badge for the open issue count.
 * @param {number|null} count - The number of open issues.
 * @returns {string} The HTML string for the issue badge.
 */
function issueBadge(count) {
  if (count === null || count === undefined) {
    return `<span class="badge bg-secondary">n/a</span>`;
  }
  if (count === 0) return `<span class="badge bg-success">✅ 0</span>`;
  if (count <= 10) return `<span class="badge bg-warning text-dark">🟡 ${count}</span>`;
  return `<span class="badge bg-danger">🔴 ${count}</span>`;
}

/**
 * Generates an HTML span indicating the open issue count for card headers.
 * @param {number|null} count - The number of open issues.
 * @returns {string} The HTML string for the header text.
 */
function headerIssuesText(count) {
  if (count === null || count === undefined) {
    return `<span class="fst-italic text-muted">Open Issues: n/a</span>`;
  }
  return `<span class="fst-italic text-muted">Open Issues: <span class="fw-bold fst-normal text-dark">${count}</span></span>`;
}

/**
 * Simplifies a full case study label to a shorter index prefix (e.g., "FS1:").
 * @param {string} fullLabel - The full case study label.
 * @returns {string} The shortened label.
 */
function shortIndexLabel(fullLabel) {
  const match = fullLabel.match(/(\d+)$/);
  return match ? `FS${match[1]}:` : fullLabel;
}

/**
 * Generates an HTML link to a case study's Jupyter Book, using the short index label.
 * @param {string} fullLabel - The full case study label.
 * @param {string} bookUrl - The URL to the case study's Jupyter Book.
 * @returns {string} The HTML anchor tag or span for the case study.
 */
function caseStudyLink(fullLabel, bookUrl) {
  const label = shortIndexLabel(fullLabel);
  if (!bookUrl) {
    return `<span class="fst-italic">${label}</span>`;
  }
  return `<a href="${bookUrl}" target="_blank" class="fst-italic" title="Jupyter Book öffnen">📖 ${label}</a>`;
}

/**
 * Generates an HTML badge linking to the case study's DOI.
 * @param {string} doi - The Digital Object Identifier string.
 * @returns {string} The HTML string for the DOI badge.
 */
function doiBadge(doi) {
  if (!doi || doi.includes("TODO")) return "";
  const cleanDoi = doi.replace(/^https?:\/\/doi\.org\//i, "");
  return `<a href="https://doi.org/${cleanDoi}" target="_blank" class="doi-badge"><span class="doi-label">DOI</span><span class="doi-value">${cleanDoi}</span></a>`;
}

/**
 * Renders the Type Group summary cards for different case study categories (Tabelle, Text, Bild).
 * @param {Array} summaries - Array of objects containing group summary data.
 */
export function renderTypeGroupCards(summaries) {
  const container = document.getElementById("type-group-cards");
  if (!container) return;
  container.innerHTML = summaries
    .map(
      (group) => `<div class="col-md-4">
        <div class="card h-100 shadow-sm">
          <div class="card-header d-flex justify-content-between align-items-center">
            <span>${group.icon} <strong>${group.label}</strong></span>
            ${headerIssuesText(group.totalOpenIssues)}
          </div>
          <ul class="list-group list-group-flush">
            ${group.repos
          .map(
            (r) => `<li class="list-group-item d-flex justify-content-between align-items-center small">
                  <span>${caseStudyLink(r.label, r.bookUrl)} v${r.version} ${doiBadge(r.doi)}</span>
                  <span>${issueBadge(r.openIssues)}</span>
                </li>`
          )
          .join("")}
          </ul>
        </div>
      </div>`
    )
    .join("");
}


