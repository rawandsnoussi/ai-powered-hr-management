/**
 * SMART HRM - Espace IA Autonome
 * Client API HTTP pour le microservice IA FastAPI
 */

const API = {
  /**
   * Effectue un appel fetch avec gestion du timeout et des erreurs HTTP
   */
  async request(endpoint, options = {}, timeoutMs = CONFIG.TIMEOUT_MS.STANDARD) {
    const url = `${CONFIG.API_BASE_URL}${endpoint}`;
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);

    try {
      const response = await fetch(url, {
        ...options,
        signal: controller.signal,
      });

      clearTimeout(timer);

      // Traitement des erreurs HTTP
      if (!response.ok) {
        let errorDetail = `Erreur HTTP ${response.status} (${response.statusText})`;
        try {
          const errorData = await response.json();
          if (errorData && errorData.detail) {
            errorDetail = typeof errorData.detail === "string"
              ? errorData.detail
              : JSON.stringify(errorData.detail);
          }
        } catch (_) {
          // Erreur non-JSON
        }
        throw new Error(errorDetail);
      }

      return await response.json();
    } catch (err) {
      clearTimeout(timer);
      if (err.name === "AbortError") {
        throw new Error(`Le serveur IA n'a pas répondu dans le délai imparti (${Math.round(timeoutMs / 1000)}s).`);
      }
      throw err;
    }
  },

  /**
   * Vérifie la disponibilité du microservice
   */
  async checkHealth() {
    try {
      const res = await this.request(CONFIG.ENDPOINTS.HEALTH, { method: "GET" }, 4000);
      return { online: true, data: res };
    } catch (err) {
      return { online: false, error: err.message };
    }
  },

  /**
   * Assistant RH : Envoi d'une question au chatbot
   * @param {string} message - Question RH posée
   * @param {string} userId - Identifiant employé
   * @param {string} userRole - Rôle (hr_admin, manager, employee)
   */
  async askChatbot(message, userId = CONFIG.DEFAULT_USER.user_id, userRole = CONFIG.DEFAULT_USER.user_role) {
    const payload = {
      user_id: userId,
      user_role: userRole,
      request_type: "chatbot_question",
      message: message,
    };

    return await this.request(CONFIG.ENDPOINTS.CHATBOT, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    }, 45000);
  },

  /**
   * OCR : Téléversement d'un document (image ou PDF) et extraction des champs
   * @param {File} file - Fichier téléversé
   * @param {string} documentType - 'cin', 'passport' ou 'contract'
   */
  async uploadOcrDocument(file, documentType) {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("document_type", documentType);

    return await this.request(CONFIG.ENDPOINTS.OCR_UPLOAD, {
      method: "POST",
      body: formData,
    }, CONFIG.TIMEOUT_MS.OCR);
  },

  /**
   * Analyse prédictive : Vue combinée (turnover + absences + départements)
   */
  async getDashboardPredictions() {
    return await this.request(CONFIG.ENDPOINTS.PREDICTIONS_DASHBOARD, { method: "GET" }, 15000);
  },

  /**
   * Analyse prédictive : Vue turnover seule
   */
  async getTurnoverPredictions() {
    return await this.request(CONFIG.ENDPOINTS.PREDICTIONS_TURNOVER, { method: "GET" }, 10000);
  },

  /**
   * Analyse prédictive : Vue absences seule
   */
  async getAbsencePredictions() {
    return await this.request(CONFIG.ENDPOINTS.PREDICTIONS_ABSENCES, { method: "GET" }, 10000);
  },

  /**
   * Génération de documents administratifs RH : Attestations de travail, stage, salaire, congé
   * @param {string} attestationType - 'attestation_travail', 'attestation_stage', 'attestation_salaire', 'attestation_conge'
   * @param {Object} metadata - Informations collaborateur (nom_prenom, cin, poste, dates, salaire)
   */
  async generateDocument(attestationType, metadata = {}) {
    const payload = {
      user_id: CONFIG.DEFAULT_USER.user_id,
      user_role: CONFIG.DEFAULT_USER.user_role,
      request_type: "document_generation",
      attestation_type: attestationType,
      metadata: metadata,
    };

    return await this.request(CONFIG.ENDPOINTS.GEN_DOC, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    }, 25000);
  }
};
