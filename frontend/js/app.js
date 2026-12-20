/**
 * SMART HRM - Espace IA Autonome
 * Orchestrateur principal de l'application Front-end IA
 */

document.addEventListener("DOMContentLoaded", () => {
  App.init();
});

const App = {
  // Arborescence complète de navigation SMART HRM (identique à la maquette de référence)
  navSections: {
    "MON DOSSIER": [
      "Tableau de bord",
      "Mon profil",
      "Mes congés",
      "Mes documents",
      "Mes sorties",
      "Mon pointage",
      "Mon matériel",
      "Horaires de référence"
    ],
    "MON ÉQUIPE": [
      "Mon équipe",
      "Demandes en attente",
      "Congés de l’organisation",
      "Sorties à décider",
      "Toutes les sorties",
      "Pointage (entreprise)",
      "Inventaire complet"
    ],
    "ADMINISTRATION RH": [
      "Collaborateurs",
      "Organisation",
      "Types de congé",
      "Intelligence artificielle"
    ]
  },

  currentTab: "t1",

  init() {
    this.renderNavigation();
    this.bindTabs();
    this.checkApiConnectivity();

    // Initialisation des sous-modules
    ChatModule.init();
    OcrModule.init();
    PredictModule.init();
    GenDocModule.init();

    // Vérification périodique de l'état de l'API (toutes les 30s)
    setInterval(() => this.checkApiConnectivity(), 30000);
  },

  renderNavigation() {
    const navEl = document.getElementById("nav");
    if (!navEl) return;

    const iconSvg = '<svg viewBox="0 0 24 24"><rect x="4" y="4" width="16" height="16" rx="4"/></svg>';

    navEl.innerHTML = Object.entries(this.navSections).map(([sectionTitle, items]) => {
      const itemsHtml = items.map(itemName => {
        const isAi = itemName === "Intelligence artificielle";
        return `
          <a class="${isAi ? 'on' : 'disabled'}" title="${isAi ? 'Module IA actif' : 'Module de l\'application principale SMART HRM'}">
            ${iconSvg}
            <span>${itemName}</span>
          </a>
        `;
      }).join("");

      return `<h6>${sectionTitle}</h6>${itemsHtml}`;
    }).join("");
  },

  bindTabs() {
    const tabButtons = document.querySelectorAll(".tabs button");
    tabButtons.forEach(btn => {
      btn.addEventListener("click", (e) => {
        const button = e.target.closest("button");
        if (!button) return;
        const targetId = button.dataset.t;
        if (!targetId || targetId === this.currentTab) return;

        this.switchTab(targetId, button);
      });
    });
  },

  switchTab(targetId, activeBtn) {
    this.currentTab = targetId;

    // Mise à jour de la classe active des onglets
    document.querySelectorAll(".tabs button").forEach(b => {
      b.classList.toggle("on", b === activeBtn);
    });

    // Affichage de la section cible
    ["t1", "t2", "t3", "t4"].forEach(tabId => {
      const sec = document.getElementById(tabId);
      if (sec) {
        sec.classList.toggle("hide", tabId !== targetId);
      }
    });

    // Actions spécifiques au changement d'onglet
    if (targetId === "t1") {
      ChatModule.scrollToBottom();
    } else if (targetId === "t3") {
      PredictModule.render();
    }
  },

  async checkApiConnectivity() {
    const statusDot = document.getElementById("api_dot");
    const statusText = document.getElementById("api_text");

    if (!statusDot || !statusText) return;

    const result = await API.checkHealth();

    if (result.online) {
      statusDot.className = "status-dot online";
      statusText.textContent = "Microservice IA connecté (Port 8000)";
      statusText.title = `Connecté à ${CONFIG.API_BASE_URL}`;
    } else {
      statusDot.className = "status-dot offline";
      statusText.textContent = "Microservice hors ligne";
      statusText.title = `Impossible de contacter ${CONFIG.API_BASE_URL} (${result.error})`;
    }
  },

  /**
   * Permet à l'utilisateur de configurer dynamiquement l'adresse de l'API
   */
  configureApiUrl() {
    const current = CONFIG.API_BASE_URL;
    const newUrl = prompt("Configurer l'URL de base du microservice IA FastAPI :", current);
    if (newUrl && newUrl.trim() !== "" && newUrl !== current) {
      CONFIG.setApiUrl(newUrl.trim());
      this.checkApiConnectivity();
      PredictModule.loadData(true);
      alert(`Nouvelle adresse configurée : ${CONFIG.API_BASE_URL}`);
    }
  }
};
