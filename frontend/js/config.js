/**
 * SMART HRM - Espace IA Autonome
 * Centralisation de la configuration de l'API Microservice IA
 *
 * Permet une intégration ultérieure instantanée par l'autre stagiaire
 * en modifiant simplement `API_BASE_URL` ou via localStorage.
 */
const CONFIG = {
  // URL de base du microservice FastAPI
  // Par défaut : utilise l'origine courante si servi par FastAPI, sinon http://localhost:8000
  API_BASE_URL: (function() {
    const stored = localStorage.getItem("SMART_HRM_AI_API_URL");
    if (stored) return stored;
    if (window.location.protocol.startsWith("http") && window.location.port === "8000") {
      return window.location.origin;
    }
    return "http://localhost:8000";
  })(),

  // Endpoints vérifiés et validés du microservice IA
  ENDPOINTS: {
    HEALTH: "/health",
    CHATBOT: "/chatbot/",
    OCR_UPLOAD: "/ocr/upload",
    OCR_LEGACY: "/ocr/",
    PREDICTIONS_DASHBOARD: "/dashboard/predictions",
    PREDICTIONS_TURNOVER: "/dashboard/predictions/turnover",
    PREDICTIONS_ABSENCES: "/dashboard/predictions/absences",
    GEN_DOC: "/gen-doc/",
  },

  // Identifiant utilisateur et rôle par défaut (simulation contexte session RH)
  DEFAULT_USER: {
    user_id: "hradmin",
    user_role: "hr_admin",
    full_name: "Administrateur RH",
  },

  // Timeouts en millisecondes
  TIMEOUT_MS: {
    STANDARD: 15000,
    OCR: 90000, // Les modèles de vision locaux (VLM) nécessitent davantage de temps
  },

  /**
   * Met à jour l'URL de l'API et rafraîchit la page si souhaité
   */
  setApiUrl(url) {
    if (!url) return;
    const cleanUrl = url.replace(/\/+$/, "");
    localStorage.setItem("SMART_HRM_AI_API_URL", cleanUrl);
    this.API_BASE_URL = cleanUrl;
    console.info(`[CONFIG] SMART HRM AI API URL configurée sur : ${cleanUrl}`);
  },

  /**
   * Réinitialise l'URL de l'API à sa valeur par défaut
   */
  resetApiUrl() {
    localStorage.removeItem("SMART_HRM_AI_API_URL");
    console.info("[CONFIG] URL de l'API réinitialisée aux paramètres par défaut.");
  }
};
