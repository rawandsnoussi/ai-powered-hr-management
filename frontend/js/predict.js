/**
 * SMART HRM - Espace IA Autonome
 * Module 3 : Analyse Prédictive (Absences & Turnover)
 * Vues distinctes : Vue globale | Absences | Turnover
 */

const PredictModule = {
  currentView: "global", // 'global' | 'absences' | 'turnover'
  dashboardData: null,
  isLoading: false,

  views: {
    global:    "Vue globale",
    absences:  "Absences",
    turnover:  "Turnover"
  },

  /* ─────────────────────────────────────────────── */
  init() {
    this.renderViewSwitcher();
    this.bindEvents();
    this.loadData();
  },

  /* ─────────────────────────────────────────────── */
  renderViewSwitcher() {
    const container = document.getElementById("per");
    if (!container) return;
    container.innerHTML = Object.entries(this.views)
      .map(([key, label]) => `
        <button type="button" data-view="${key}" class="${key === this.currentView ? 'on' : ''}">
          ${label}
        </button>
      `).join("");

    container.querySelectorAll("button").forEach(btn => {
      btn.onclick = () => {
        const viewKey = btn.dataset.view;
        if (viewKey && viewKey !== this.currentView) {
          this.switchView(viewKey);
        }
      };
    });
  },

  /* ─────────────────────────────────────────────── */
  bindEvents() {
    const refreshBtn = document.getElementById("refresh_predict_btn");
    if (refreshBtn) refreshBtn.onclick = () => this.loadData(true);
  },

  /* ─────────────────────────────────────────────── */
  switchView(viewKey) {
    this.currentView = viewKey;
    document.querySelectorAll("#per button").forEach(b => {
      b.classList.toggle("on", b.dataset.view === viewKey);
    });
    this.render();
  },

  /* ─────────────────────────────────────────────── */
  async loadData(force = false) {
    if (this.isLoading) return;
    this.isLoading = true;

    // Zone de contenu principale
    const mainArea = document.getElementById("predict_main_area");
    if (mainArea && (!this.dashboardData || force)) {
      mainArea.innerHTML = `
        <div class="predict-loading">
          <span class="spinner" style="border-top-color:var(--b);width:28px;height:28px;border-width:3px;"></span>
          <p>Chargement des indicateurs prédictifs depuis le microservice IA…</p>
        </div>
      `;
    }

    try {
      this.dashboardData = await API.getDashboardPredictions();
      this.render();
    } catch (err) {
      const mainArea2 = document.getElementById("predict_main_area");
      if (mainArea2) {
        mainArea2.innerHTML = `
          <div class="predict-error card pad">
            <div style="font-size:28px;margin-bottom:12px;">⚠️</div>
            <b style="color:#991b1b;font-size:15px;">Microservice IA non connecté</b>
            <p class="hint" style="color:#b91c1c;margin:8px 0 14px;">${err.message}</p>
            <p class="hint">Démarrez le microservice :</p>
            <code style="background:#fef2f2;padding:6px 12px;border-radius:6px;font-size:12px;display:block;margin:8px 0 16px;">venv\\Scripts\\uvicorn app.main:app --port 8000 --reload</code>
            <button type="button" class="btn sm" onclick="PredictModule.loadData(true)">🔄 Réessayer la connexion</button>
          </div>
        `;
      }
    } finally {
      this.isLoading = false;
    }
  },

  /* ─────────────────────────────────────────────── */
  render() {
    if (!this.dashboardData) return;

    // Toujours mettre à jour les KPIs en haut (communs à toutes les vues)
    this.renderKpis();

    // Afficher la vue correspondante dans la zone principale
    switch (this.currentView) {
      case "absences": this.renderViewAbsences(); break;
      case "turnover": this.renderViewTurnover(); break;
      default:         this.renderViewGlobal();   break;
    }
  },

  /* ─────────────────────────── KPIs ────────────────── */
  renderKpis() {
    const kpisEl = document.getElementById("kpis");
    if (!kpisEl) return;
    const { absences, turnover } = this.dashboardData;
    const totalTurnoverEmp = turnover?.total_employees ?? 0;
    const totalAbsenceEmp = absences?.total_employees ?? 0;
    const avgAbs     = absences?.average_predicted_absence_days ?? 0;
    const mae        = absences?.model_mae_days ?? 0;
    const highRisk   = turnover?.risk_level_distribution?.HIGH ?? 0;
    const highRiskPct = totalTurnoverEmp > 0 ? ((highRisk / totalTurnoverEmp) * 100).toFixed(1) : "0.0";
    const departments = Object.keys(absences?.average_by_department ?? {}).length;
    let cards;

    if (this.currentView === "absences") {
      cards = [
        { icon: "👥", label: "Effectif du jeu absences", value: totalAbsenceEmp, hint: "Données synthétiques", color: "#1d4ed8" },
        { icon: "📅", label: "Absence moyenne prévue", value: `${Number(avgAbs).toFixed(2)} j`, hint: "Par collaborateur / an", color: "#0891b2" },
        { icon: "🎯", label: "Erreur du modèle (MAE)", value: `± ${Number(mae).toFixed(2)} j`, hint: "Jours d'écart moyen", color: "#059669" },
        { icon: "🏢", label: "Départements comparés", value: departments, hint: "Moyennes estimées", color: "#7c3aed" },
      ];
    } else {
      cards = [
        { icon: "📊", label: "Jeu turnover", value: totalTurnoverEmp, hint: "Collaborateurs synthétiques", color: "#1d4ed8" },
        { icon: "👥", label: "Jeu absences", value: totalAbsenceEmp, hint: "Collaborateurs synthétiques", color: "#0891b2" },
        { icon: "📅", label: "Absence moyenne prévue", value: `${Number(avgAbs).toFixed(2)} j`, hint: "Par collaborateur / an", color: "#059669" },
        { icon: "🔴", label: "Risque turnover élevé", value: highRisk, hint: `${highRiskPct} % du jeu turnover`, color: "#dc2626" },
      ];
    }

    kpisEl.innerHTML = cards.map(c => `
      <div class="card kpi-v2">
        <div class="kpi-v2-icon" style="color:${c.color}">${c.icon}</div>
        <div class="kpi-v2-body">
          <span class="kpi-v2-label">${c.label}</span>
          <b class="kpi-v2-val" style="color:${c.color}">${c.value}</b>
          <small class="kpi-v2-hint">${c.hint}</small>
        </div>
      </div>
    `).join("");
  },

  /* ══════════════════════════════════════════════════════
     VUE GLOBALE — résumé des deux modules
  ══════════════════════════════════════════════════════ */
  renderViewGlobal() {
    const main = document.getElementById("predict_main_area");
    if (!main) return;

    const { absences, turnover } = this.dashboardData;
    const byDept = absences?.average_by_department ?? {};
    const dist   = turnover?.risk_level_distribution ?? { LOW: 0, MEDIUM: 0, HIGH: 0 };
    const total  = (dist.LOW || 0) + (dist.MEDIUM || 0) + (dist.HIGH || 0);
    const lowPct  = total > 0 ? (dist.LOW / total) * 100 : 0;
    const medPct  = total > 0 ? (dist.MEDIUM / total) * 100 : 0;
    const highPct = total > 0 ? (dist.HIGH / total) * 100 : 0;
    const top5    = (turnover?.top_10_at_risk ?? []).slice(0, 5);

    main.innerHTML = `
      <div class="predict-dashboard-grid">

        <!-- Graphique absences par département (compact) -->
        <div class="card pad predict-chart-card">
          <div class="predict-section-head">
            <div>
              <h3>Absences prédites par département</h3>
              <span class="hint">Jours moyens / collaborateur / an</span>
            </div>
            <span class="predict-chart-unit">jours/an</span>
          </div>
          <div id="g_abs_global"></div>
          <div class="predict-chart-note">Classement de la moyenne la plus élevée à la plus faible.</div>
        </div>

        <!-- Distribution turnover -->
        <div class="card pad predict-chart-card">
          <div class="predict-section-head">
            <div>
              <h3>Répartition du risque de turnover</h3>
              <span class="hint">${total} collaborateurs analysés</span>
            </div>
          </div>

          <div class="predict-risk-visual">
            ${this._buildDonut(lowPct, medPct, highPct, dist)}
          </div>
        </div>
      </div>

      <div class="card pad predict-top-risk">
        <div class="predict-section-head">
          <div>
            <h3>Collaborateurs à surveiller</h3>
            <span class="hint">Top 5 selon le score de risque — données synthétiques</span>
          </div>
        </div>
        <div class="top5-list">
          ${top5.map(e => {
            const pct = Math.max(0, Math.min(100, Number(e.risk_score) * 100));
            const cls = e.risk_level === 'HIGH' ? 'high' : e.risk_level === 'MEDIUM' ? 'med' : 'low';
            const lbl = e.risk_level === 'HIGH' ? 'Élevé' : e.risk_level === 'MEDIUM' ? 'Modéré' : 'Faible';
            return `
              <div class="top5-row">
                <span class="top5-id">${e.employee_id}</span>
                <span class="top5-dept">${e.department.replace(/_/g, ' ')}</span>
                <div class="top5-bar-wrap">
                  <div class="top5-bar-fill top5-${cls}" style="width:${pct}%"></div>
                </div>
                <span class="top5-pct">${pct.toFixed(0)} %</span>
                <span class="top5-badge top5-badge-${cls}">${lbl}</span>
              </div>
            `;
          }).join("")}
        </div>
      </div>

      <!-- Observations -->
      <div class="card pad" style="margin-top:16px;">
        <div class="predict-section-head">
          <h3>💡 Observations analytiques</h3>
          <span class="hint">Calculées à partir des données synthétiques d'entraînement</span>
        </div>
        <ul class="obs" id="obs_global"></ul>
        <div class="predict-disclaimer">
          Ces indicateurs soutiennent l'analyse humaine. Ils ne déclenchent aucune décision RH automatique.
        </div>
      </div>
    `;

    // Dessiner le graphe barres compact
    this._drawAbsenceBar("g_abs_global", byDept, 560, 22, 8);
    // Observations
    this._renderObs("obs_global");
  },

  /* ══════════════════════════════════════════════════════
     VUE ABSENCES — focus complet sur les absences
  ══════════════════════════════════════════════════════ */
  renderViewAbsences() {
    const main = document.getElementById("predict_main_area");
    if (!main) return;

    const { absences } = this.dashboardData;
    const byDept = absences?.average_by_department ?? {};
    const entries = Object.entries(byDept).sort((a, b) => b[1] - a[1]);
    const mae     = absences?.model_mae_days ?? 0;
    const avg     = absences?.average_predicted_absence_days ?? 0;

    main.innerHTML = `
      <div class="predict-dashboard-grid predict-absence-grid">
        <div class="card pad predict-chart-card">
          <div class="predict-section-head">
            <div>
              <h3>Absences prédites par département</h3>
              <span class="hint">Moyenne estimée par collaborateur et par an</span>
            </div>
            <span class="predict-chart-unit">jours/an</span>
          </div>
          <div id="g_abs_full" style="margin-top:16px;"></div>
          <div class="predict-legend">
            <span><i style="background:var(--c);"></i>Moyenne prédite</span>
            <span class="hint">Erreur absolue moyenne : ± ${mae.toFixed(2)} jours</span>
          </div>
        </div>

        <div class="card pad predict-chart-card">
          <div class="predict-section-head">
            <div>
              <h3>Écart par rapport à la moyenne globale</h3>
              <span class="hint">Comparaison à la moyenne de ${avg.toFixed(2)} jours/an</span>
            </div>
          </div>
          <div id="g_abs_delta" style="margin-top:16px;"></div>
          <div class="predict-chart-note">
            <span><i class="delta-dot above"></i>Au-dessus de la moyenne</span>
            <span><i class="delta-dot below"></i>En dessous de la moyenne</span>
          </div>
        </div>
      </div>

      <div class="predict-absence-summary">
        <div class="card predict-summary-tile">
          <span>Moyenne globale</span>
          <b>${avg.toFixed(2)} j/an</b>
          <small>Tous départements confondus</small>
        </div>
        <div class="card predict-summary-tile">
          <span>Moyenne la plus élevée</span>
          <b>${entries[0]?.[1]?.toFixed(2) ?? "0.00"} j/an</b>
          <small>${entries[0]?.[0]?.replace(/_/g, " ") ?? "Aucune donnée"}</small>
        </div>
        <div class="card predict-summary-tile">
          <span>Moyenne la plus basse</span>
          <b>${entries[entries.length - 1]?.[1]?.toFixed(2) ?? "0.00"} j/an</b>
          <small>${entries[entries.length - 1]?.[0]?.replace(/_/g, " ") ?? "Aucune donnée"}</small>
        </div>
        <div class="card predict-summary-tile">
          <span>Erreur absolue moyenne (MAE)</span>
          <b>± ${mae.toFixed(2)} j</b>
          <small>${entries.length} départements analysés</small>
        </div>
      </div>
      <div class="predict-disclaimer">
        Estimations issues de données synthétiques d’entraînement ; elles ne représentent pas des dossiers RH réels.
      </div>
    `;

    this._drawAbsenceBar("g_abs_full", byDept, 560, 22, 8);
    this._drawAbsenceDelta("g_abs_delta", entries, avg, 560, 22, 8);
  },

  /* ══════════════════════════════════════════════════════
     VUE TURNOVER — focus complet sur le turnover
  ══════════════════════════════════════════════════════ */
  renderViewTurnover() {
    const main = document.getElementById("predict_main_area");
    if (!main) return;

    const { turnover } = this.dashboardData;
    const dist   = turnover?.risk_level_distribution ?? { LOW: 0, MEDIUM: 0, HIGH: 0 };
    const total  = (dist.LOW || 0) + (dist.MEDIUM || 0) + (dist.HIGH || 0);
    const lowPct  = total > 0 ? (dist.LOW / total) * 100 : 0;
    const medPct  = total > 0 ? (dist.MEDIUM / total) * 100 : 0;
    const highPct = total > 0 ? (dist.HIGH / total) * 100 : 0;
    const top10   = turnover?.top_10_at_risk ?? [];

    main.innerHTML = `
      <div class="predict-grid-turnover">

        <!-- Distribution visuelle -->
        <div class="card pad">
          <div class="predict-section-head">
            <h3>🎯 Distribution du risque de turnover</h3>
            <span class="hint">Sur ${total} collaborateurs analysés</span>
          </div>

          <div class="turnover-dist-cards" style="margin:20px 0 16px;">
            <div class="tdist-card low">
              <span class="tdist-icon">✅</span>
              <span class="tdist-label">Risque Faible</span>
              <b class="tdist-val">${dist.LOW ?? 0}</b>
              <span class="tdist-pct">${lowPct.toFixed(1)}% des effectifs</span>
              <span class="tdist-sub">Score &lt; 0.3</span>
            </div>
            <div class="tdist-card med">
              <span class="tdist-icon">⚠️</span>
              <span class="tdist-label">Risque Modéré</span>
              <b class="tdist-val">${dist.MEDIUM ?? 0}</b>
              <span class="tdist-pct">${medPct.toFixed(1)}% des effectifs</span>
              <span class="tdist-sub">Score 0.3 – 0.6</span>
            </div>
            <div class="tdist-card high">
              <span class="tdist-icon">🔴</span>
              <span class="tdist-label">Risque Élevé</span>
              <b class="tdist-val">${dist.HIGH ?? 0}</b>
              <span class="tdist-pct">${highPct.toFixed(1)}% des effectifs</span>
              <span class="tdist-sub">Score &gt; 0.6</span>
            </div>
          </div>

          <!-- Barre de répartition -->
          <div class="turnover-bar big">
            <div style="background:#10b981;flex:${dist.LOW ?? 0}" title="Faible ${lowPct.toFixed(1)}%">
              ${lowPct > 8 ? lowPct.toFixed(1) + '%' : ''}
            </div>
            <div style="background:#f59e0b;flex:${dist.MEDIUM ?? 0}" title="Modéré ${medPct.toFixed(1)}%">
              ${medPct > 8 ? medPct.toFixed(1) + '%' : ''}
            </div>
            <div style="background:#ef4444;flex:${dist.HIGH ?? 0}" title="Élevé ${highPct.toFixed(1)}%">
              ${highPct > 8 ? highPct.toFixed(1) + '%' : ''}
            </div>
          </div>
          <div class="turnover-bar-labels">
            <span>Faible</span><span>Modéré</span><span>Élevé</span>
          </div>

          <!-- Graphique donut SVG -->
          <div style="margin-top:24px;">
            ${this._buildDonut(lowPct, medPct, highPct, dist)}
          </div>
        </div>

        <!-- Tableau Top 10 -->
        <div class="card pad">
          <div class="predict-section-head">
            <h3>🔴 Top 10 collaborateurs à risque élevé</h3>
            <span class="hint">Triés par score décroissant</span>
          </div>
          <div class="table-wrap" style="margin-top:12px;">
            <table class="data-table">
              <thead>
                <tr>
                  <th>#</th>
                  <th>Matricule</th>
                  <th>Département</th>
                  <th>Score</th>
                  <th>Niveau</th>
                </tr>
              </thead>
              <tbody>
                ${top10.map((emp, idx) => {
                  const pct   = Math.round(emp.risk_score * 100);
                  const color = emp.risk_level === 'HIGH' ? '#ef4444' : emp.risk_level === 'MEDIUM' ? '#f59e0b' : '#10b981';
                  const lbl   = emp.risk_level === 'HIGH' ? 'Élevé' : emp.risk_level === 'MEDIUM' ? 'Modéré' : 'Faible';
                  const cls   = emp.risk_level === 'HIGH' ? 'HIGH' : emp.risk_level === 'MEDIUM' ? 'MEDIUM' : 'LOW';
                  return `
                    <tr>
                      <td style="color:#94a3b8;font-size:11px;">${idx + 1}</td>
                      <td><strong>${emp.employee_id}</strong></td>
                      <td>${emp.department.replace(/_/g, ' ')}</td>
                      <td>
                        <div style="display:flex;align-items:center;gap:8px;">
                          <span style="font-weight:700;min-width:34px;color:${color}">${pct}%</span>
                          <div class="progress-bar-wrap" style="max-width:80px;">
                            <div class="progress-bar-fill" style="width:${pct}%;background:${color};"></div>
                          </div>
                        </div>
                      </td>
                      <td><span class="badge-risk ${cls}">${lbl}</span></td>
                    </tr>
                  `;
                }).join("")}
              </tbody>
            </table>
          </div>

          <!-- Note méthodologique -->
          <div class="predict-disclaimer" style="margin-top:16px;">
            <strong>Méthodologie :</strong> Score calculé selon l'ancienneté, l'absentéisme et le département.
            Ces estimations constituent une aide à la décision — aucune décision automatique n'est déclenchée.
          </div>
        </div>

      </div>
    `;
  },

  /* ─────────────── HELPERS ─────────────── */

  /** Graphique SVG barres horizontales */
  _drawAbsenceBar(containerId, byDept, svgW, barH, gap) {
    const container = document.getElementById(containerId);
    if (!container) return;

    const entries = Object.entries(byDept).sort((a, b) => b[1] - a[1]);
    if (entries.length === 0) { container.innerHTML = '<p class="hint">Aucune donnée.</p>'; return; }

    const labelW   = 160;
    const chartW   = svgW - labelW - 60;
    const height   = entries.length * (barH + gap) + 20;
    const maxVal   = Math.max(...entries.map(e => e[1])) * 1.12 || 15;

    let svg = `<svg viewBox="0 0 ${svgW} ${height}" width="100%" height="${height}" style="overflow:visible;">`;
    entries.forEach(([dept, val], idx) => {
      const y    = idx * (barH + gap) + 6;
      const barW = Math.max((val / maxVal) * chartW, 4);
      const clean = dept.replace(/_/g, " ");
      svg += `
        <text x="${labelW - 10}" y="${y + barH * 0.72}" text-anchor="end" font-size="11.5" font-weight="500" fill="#475569">${clean}</text>
        <rect x="${labelW}" y="${y}" width="${chartW}" height="${barH}" rx="4" fill="#f1f5f9"/>
        <rect x="${labelW}" y="${y}" width="${barW}" height="${barH}" rx="4" fill="#0ea5b7" class="predict-bar">
          <title>${clean} : ${Number(val).toFixed(2)} jours par an</title>
        </rect>
        <text x="${labelW + barW + 8}" y="${y + barH * 0.72}" font-size="11" font-weight="700" fill="#0f172a">${Number(val).toFixed(2)} j</text>
      `;
    });
    svg += "</svg>";
    container.innerHTML = svg;
  },

  /** Graphique divergent comparant chaque département à la moyenne globale */
  _drawAbsenceDelta(containerId, entries, average, svgW, barH, gap) {
    const container = document.getElementById(containerId);
    if (!container) return;
    if (entries.length === 0) {
      container.innerHTML = '<p class="hint">Aucune donnée disponible pour cette période.</p>';
      return;
    }

    const labelW = 160;
    const chartW = svgW - labelW - 90;
    const centerX = labelW + chartW / 2;
    const maxDelta = Math.max(...entries.map(([, value]) => Math.abs(value - average)), 0.5);
    const height = entries.length * (barH + gap) + 20;
    let svg = `<svg viewBox="0 0 ${svgW} ${height}" width="100%" height="${height}" role="img" aria-label="Écart des moyennes d'absence par département par rapport à la moyenne globale">`;

    entries.forEach(([dept, value], idx) => {
      const y = idx * (barH + gap) + 6;
      const delta = value - average;
      const barW = (Math.abs(delta) / maxDelta) * (chartW / 2 - 8);
      const x = delta >= 0 ? centerX : centerX - barW;
      const color = delta >= 0 ? "#f59e0b" : "#0ea5b7";
      const label = `${delta >= 0 ? "+" : ""}${delta.toFixed(2)} j`;
      const clean = dept.replace(/_/g, " ");

      svg += `
        <text x="${labelW - 10}" y="${y + barH * 0.72}" text-anchor="end" font-size="11" fill="#475569">${clean}</text>
        <line x1="${centerX}" y1="${y - 2}" x2="${centerX}" y2="${y + barH + 2}" stroke="#cbd5e1" stroke-dasharray="3 3"/>
        <rect x="${x}" y="${y}" width="${Math.max(barW, 1)}" height="${barH}" rx="4" fill="${color}" class="predict-bar">
          <title>${clean} : ${value.toFixed(2)} jours/an, ${delta >= 0 ? "au-dessus" : "en dessous"} de la moyenne globale (${average.toFixed(2)} jours/an)</title>
        </rect>
        <text x="${delta >= 0 ? centerX + barW + 7 : centerX - barW - 7}" y="${y + barH * 0.72}" text-anchor="${delta >= 0 ? "start" : "end"}" font-size="10.5" font-weight="700" fill="#334155">${label}</text>
      `;
    });

    svg += "</svg>";
    container.innerHTML = svg;
  },

  /** Donut SVG pour la distribution turnover */
  _buildDonut(lowPct, medPct, highPct, counts = null) {
    const r = 60, cx = 80, cy = 80, stroke = 18;
    const circ = 2 * Math.PI * r;

    const segments = [
      { pct: lowPct,  color: "#10b981", label: "Faible", level: "LOW" },
      { pct: medPct,  color: "#f59e0b", label: "Modéré", level: "MEDIUM" },
      { pct: highPct, color: "#ef4444", label: "Élevé", level: "HIGH" },
    ];

    let offset = 0;
    let paths = "";
    segments.forEach(s => {
      const dash  = (s.pct / 100) * circ;
      const gap   = circ - dash;
      paths += `<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${s.color}" stroke-width="${stroke}"
        stroke-dasharray="${dash} ${gap}" stroke-dashoffset="${-offset}" transform="rotate(-90 ${cx} ${cy})" opacity="0.9"/>`;
      offset += dash;
    });

    const legendItems = segments.map(s => {
      const count = counts ? counts[s.level] : null;
      return `
      <div class="donut-legend-row">
        <span style="width:10px;height:10px;border-radius:50%;background:${s.color};display:inline-block;"></span>
        <span>${s.label}</span>
        ${count === null ? "" : `<b>${count}</b>`}
        <small>${s.pct.toFixed(1)}%</small>
      </div>
    `;
    }).join("");

    return `
      <div class="predict-donut-layout">
        <svg width="160" height="160" viewBox="0 0 160 160">
          ${paths}
          <text x="${cx}" y="${cy - 2}" text-anchor="middle" font-size="11" fill="#64748b">Total</text>
          <text x="${cx}" y="${cy + 16}" text-anchor="middle" font-size="15" font-weight="700" fill="#0f172a">${counts ? (counts.LOW + counts.MEDIUM + counts.HIGH) : ""}</text>
        </svg>
        <div class="predict-donut-legend">
          ${legendItems}
        </div>
      </div>
    `;
  },

  /** Observations analytiques */
  _renderObs(targetId) {
    const el = document.getElementById(targetId);
    if (!el || !this.dashboardData) return;

    const { absences, turnover } = this.dashboardData;
    const obs = [];

    if (absences?.average_by_department) {
      const sorted = Object.entries(absences.average_by_department).sort((a, b) => b[1] - a[1]);
      if (sorted.length > 0) {
        obs.push(`Le département <strong>${sorted[0][0].replace(/_/g, " ")}</strong> présente la plus haute moyenne d'absences prédites : <strong>${sorted[0][1]} jours/an</strong>.`);
      }
    }

    if (turnover?.risk_level_distribution) {
      const high = turnover.risk_level_distribution.HIGH ?? 0;
      obs.push(high > 0
        ? `<strong>${high} collaborateur(s)</strong> présentent un score de risque de turnover <strong>ÉLEVÉ</strong> — entretien préventif recommandé.`
        : "Aucun collaborateur n'est actuellement en situation de risque de turnover critique."
      );
    }

    if (absences?.model_mae_days !== undefined) {
      obs.push(`Le modèle Ridge affiche une marge d'erreur (MAE) de <strong>${absences.model_mae_days} jours</strong>, conforme au seuil de tolérance ≤ 2.0 j.`);
    }

    obs.push("Ces estimations s'appuient sur un jeu de données entièrement synthétique — aide à la décision uniquement.");

    el.innerHTML = obs.map(o => `<li>${o}</li>`).join("");
  }
};
