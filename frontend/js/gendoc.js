/**
 * SMART HRM - Espace IA Autonome
 * Module 4 : Génération de documents administratifs RH (GenDoc)
 * Rendu visuel de maquettes RH fictives (sans identité ni signature réelle)
 */

const GenDocModule = {
  currentType: "attestation_travail",
  isGenerating: false,
  lastDocData: null,   // Objet JSON renvoyé par le backend
  lastRawText: "",     // Texte brut pour copie / download fallback

  types: {
    attestation_travail: {
      label: "Attestation de travail",
      subtitle: "Justificatif d'emploi en cours",
      badge: "Exemple fictif",
      fields: [
        { id: "nom_prenom",   label: "Nom et Prénom du collaborateur",  value: "", placeholder: "Exemple fictif" },
        { id: "cin",          label: "Numéro de CIN",                   value: "", placeholder: "8 chiffres (démo)" },
        { id: "poste",        label: "Intitulé du poste",               value: "", placeholder: "Poste fictif" },
        { id: "department",   label: "Département", type: "select",     value: "Engineering", options: [
          { value: "Engineering",        text: "Engineering" },
          { value: "Operations",         text: "Operations" },
          { value: "Data",               text: "Data" },
          { value: "Infrastructure",     text: "Infrastructure" },
          { value: "Project Management", text: "Project Management" },
          { value: "People",             text: "People" },
          { value: "Sales",              text: "Sales" },
          { value: "Management",         text: "Management" }
        ]},
        { id: "date_debut",   label: "Date d'embauche",  value: "", placeholder: "JJ/MM/AAAA" },
        { id: "type_contrat", label: "Type de contrat",  value: "CDI",        placeholder: "Ex: CDI, CDD, SIVP" },
      ]
    },

    attestation_stage: {
      label: "Attestation de stage",
      subtitle: "Fin de stage ou PFE",
      badge: "Stagiaire",
      fields: [
        { id: "nom_prenom",          label: "Nom et Prénom de l'étudiant(e)", value: "",                                             placeholder: "Exemple fictif" },
        { id: "cin",                 label: "Numéro de CIN",                  value: "",                                             placeholder: "8 chiffres (démo)" },
        { id: "nationalite",         label: "Nationalité (selon CIN)",         value: "",                                             placeholder: "Facultatif" },
        { id: "date_delivrance_cin", label: "Date de délivrance de la CIN",    value: "",                                             placeholder: "JJ/MM/AAAA (facultatif)" },
        { id: "sujet_stage",         label: "Sujet ou mission de stage",       value: "",                                             placeholder: "Sujet fictif" },
        { id: "department",          label: "Département d'accueil", type: "select", value: "Data", options: [
          { value: "Data",           text: "Data" },
          { value: "Engineering",    text: "Engineering" },
          { value: "Operations",     text: "Operations" },
          { value: "Infrastructure", text: "Infrastructure" }
        ]},
        { id: "date_debut", label: "Date de début de stage", value: "", placeholder: "JJ/MM/AAAA" },
        { id: "date_fin",   label: "Date de fin de stage",   value: "", placeholder: "JJ/MM/AAAA" }
      ]
    },

    attestation_salaire: {
      label: "Attestation de salaire",
      subtitle: "Pour démarches bancaires ou consulaires",
      badge: "Finances & RH",
      fields: [
        { id: "nom_prenom",  label: "Nom et Prénom",          value: "", placeholder: "Exemple fictif" },
        { id: "cin",         label: "Numéro de CIN",          value: "", placeholder: "8 chiffres (démo)" },
        { id: "poste",       label: "Poste occupé",           value: "", placeholder: "Poste fictif" },
        { id: "date_debut",  label: "Date d'embauche",        value: "", placeholder: "JJ/MM/AAAA" },
        { id: "salaire",     label: "Salaire mensuel brut (TND)", value: "", placeholder: "Valeur fictive" }
      ]
    },

    attestation_conge: {
      label: "Attestation de congé",
      subtitle: "Autorisation de départ en congé payé",
      badge: "Congés",
      fields: [
        { id: "nom_prenom",   label: "Nom et Prénom",               value: "", placeholder: "Exemple fictif" },
        { id: "cin",          label: "Numéro de CIN",               value: "", placeholder: "8 chiffres (démo)" },
        { id: "poste",        label: "Poste",                       value: "", placeholder: "Poste fictif" },
        { id: "date_debut",   label: "Date de départ en congé",     value: "", placeholder: "JJ/MM/AAAA" },
        { id: "date_fin",     label: "Date de reprise",             value: "", placeholder: "JJ/MM/AAAA" },
        { id: "duree_jours",  label: "Durée (jours ouvrables)",     value: "", placeholder: "Valeur fictive" }
      ]
    }
  },

  /* ------------------------------------------------------------------ */
  /* Initialisation                                                        */
  /* ------------------------------------------------------------------ */
  init() {
    this.renderTypeButtons();
    this.renderFormFields();
    this.bindEvents();
    this.renderPlaceholderPreview();
    // Génération automatique au démarrage
    this.generate();
  },

  /* ------------------------------------------------------------------ */
  /* Boutons de type                                                       */
  /* ------------------------------------------------------------------ */
  renderTypeButtons() {
    const container = document.getElementById("gendoc_types");
    if (!container) return;

    container.innerHTML = Object.entries(this.types).map(([key, def]) => `
      <button type="button" data-type="${key}" class="${key === this.currentType ? 'on' : ''}">
        <b>${def.label}</b>
        <small>${def.subtitle}</small>
      </button>
    `).join("");

    container.querySelectorAll("button").forEach(btn => {
      btn.onclick = () => {
        const typeKey = btn.dataset.type;
        if (typeKey && typeKey !== this.currentType) {
          this.switchType(typeKey);
        }
      };
    });
  },

  switchType(typeKey) {
    this.currentType = typeKey;
    document.querySelectorAll("#gendoc_types button").forEach(b => {
      b.classList.toggle("on", b.dataset.type === typeKey);
    });
    this.renderFormFields();
    this.generate();
  },

  /* ------------------------------------------------------------------ */
  /* Champs du formulaire                                                  */
  /* ------------------------------------------------------------------ */
  renderFormFields() {
    const container = document.getElementById("gendoc_fields");
    if (!container) return;

    const def = this.types[this.currentType];
    container.innerHTML = def.fields.map(f => {
      if (f.type === "select") {
        return `
          <div>
            <label for="g_${f.id}">${f.label}</label>
            <select id="g_${f.id}" name="${f.id}">
              ${f.options.map(opt => `
                <option value="${opt.value}" ${opt.value === f.value ? 'selected' : ''}>${opt.text}</option>
              `).join("")}
            </select>
          </div>
        `;
      }
      return `
        <div>
          <label for="g_${f.id}">${f.label}</label>
          <input type="text" id="g_${f.id}" name="${f.id}" value="${this.escapeHtml(f.value || '')}" placeholder="${f.placeholder || ''}" />
        </div>
      `;
    }).join("");
  },

  /* ------------------------------------------------------------------ */
  /* Événements                                                            */
  /* ------------------------------------------------------------------ */
  bindEvents() {
    const genBtn = document.getElementById("gendoc_submit_btn");
    if (genBtn) genBtn.onclick = () => this.generate();

    const copyBtn = document.getElementById("gendoc_copy_btn");
    if (copyBtn) copyBtn.onclick = () => this.copyToClipboard();

    const printBtn = document.getElementById("gendoc_print_btn");
    if (printBtn) printBtn.onclick = () => this.printDocument();

    const dlBtn = document.getElementById("gendoc_dl_btn");
    if (dlBtn) dlBtn.onclick = () => this.downloadDocument();
  },

  /* ------------------------------------------------------------------ */
  /* Lecture du formulaire                                                 */
  /* ------------------------------------------------------------------ */
  getFormData() {
    const data = {};
    document.querySelectorAll("#gendoc_fields input, #gendoc_fields select").forEach(inp => {
      data[inp.name] = inp.value;
    });
    return data;
  },

  /* ------------------------------------------------------------------ */
  /* Génération via API                                                    */
  /* ------------------------------------------------------------------ */
  async generate() {
    if (this.isGenerating) return;
    this.isGenerating = true;

    const btn        = document.getElementById("gendoc_submit_btn");
    const statusMsg  = document.getElementById("gendoc_status_msg");

    if (btn) {
      btn.disabled = true;
      btn.innerHTML = '<span class="spinner"></span> Génération en cours…';
    }

    const formData = this.getFormData();

    try {
      const response = await API.generateDocument(this.currentType, formData);
      const rawOutput = response.final_output || "";

      // Tenter de parser le JSON retourné par le backend
      let doc = null;
      try { doc = JSON.parse(rawOutput); } catch (_) { /* ancien format texte */ }

      if (doc && doc.paragraphe) {
        this.lastDocData = doc;
        this.lastRawText = rawOutput;
        this.renderOfficialAttestation(doc);
      } else {
        // Fallback texte brut (ancien format)
        this.lastDocData = null;
        this.lastRawText = rawOutput;
        this.renderTextFallback(rawOutput);
      }

      if (statusMsg) {
        statusMsg.style.color = "#047857";
        statusMsg.innerHTML = "✓ Document généré. <strong>Vérification RH requise avant émission.</strong>";
      }
    } catch (err) {
      console.error("Erreur de génération de document:", err);
      if (statusMsg) {
        statusMsg.style.color = "#dc2626";
        statusMsg.textContent = `⚠️ Erreur : ${err.message}`;
      }
    } finally {
      this.isGenerating = false;
      if (btn) {
        btn.disabled = false;
        btn.innerHTML = "Générer l'attestation";
      }
    }
  },

  /* ------------------------------------------------------------------ */
  /* Rendu HTML de démonstration */
  /* ------------------------------------------------------------------ */
  renderOfficialAttestation(doc) {
    const previewEl = document.getElementById("gendoc_preview_content");
    if (!previewEl) return;

    const paragrapheHtml = (doc.paragraphe || "")
      .replace(/\n\n/g, "</p><p>")
      .replace(/\n/g, "<br>");

    previewEl.innerHTML = `
      <div class="attest-doc">

        <div class="attest-demo-label">Maquette fictive — sans valeur officielle</div>

        <div class="attest-header">
          <div class="attest-type-label">${doc.doc_type}</div>
        </div>

        <!-- Ligne séparatrice bleue -->
        <hr class="attest-hr">

        <!-- Date sous l'en-tête, côté gauche -->
        <div class="attest-date-line">Tunis, le ${doc.date}</div>
        <div class="attest-ref-line">Réf.&nbsp;: ${doc.ref}</div>

        <!-- ═══ CORPS DU DOCUMENT ═══ -->
        <div class="attest-body">
          <p>${paragrapheHtml}</p>
        </div>

        <!-- Formule de clôture -->
        <div class="attest-closing">
          La présente attestation est délivrée à l'intéressé(e), sur sa demande,
          pour servir et valoir ce que de droit.
        </div>

        <!-- ═══ BLOC RH DE DÉMONSTRATION ═══ -->
        <div class="attest-sign-block">
          <div class="attest-sign-name">Alex Exemple</div>
          <div class="attest-sign-title">Responsable RH — exemple</div>
        </div>

        <!-- ═══ PIED DE PAGE ═══ -->
        <div class="attest-footer">
          <span>Organisation de démonstration — données fictives</span>
          <span>example.invalid</span>
        </div>

      </div>
    `;
  },

  /* Rendu placeholder avant la première génération */
  renderPlaceholderPreview() {
    const previewEl = document.getElementById("gendoc_preview_content");
    if (!previewEl) return;
    previewEl.innerHTML = `
      <div class="attest-placeholder">
        <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="#94a3b8" stroke-width="1.5">
          <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/>
          <polyline points="14 2 14 8 20 8"/>
          <line x1="16" y1="13" x2="8" y2="13"/>
          <line x1="16" y1="17" x2="8" y2="17"/>
          <polyline points="10 9 9 9 8 9"/>
        </svg>
        <p>L'aperçu du document apparaîtra ici.</p>
      </div>
    `;
  },

  /* Fallback si le backend renvoie l'ancien format texte */
  renderTextFallback(text) {
    const previewEl = document.getElementById("gendoc_preview_content");
    if (!previewEl) return;
    previewEl.innerHTML = `<pre class="attestation-text">${this.escapeHtml(text)}</pre>`;
  },

  /* ------------------------------------------------------------------ */
  /* Copie / Impression / Téléchargement                                  */
  /* ------------------------------------------------------------------ */
  copyToClipboard() {
    const text = this.lastRawText || "";
    if (!text) return;
    navigator.clipboard.writeText(text)
      .then(() => alert("Contenu de l'attestation copié dans le presse-papiers !"))
      .catch(() => alert("Impossible de copier dans le presse-papiers."));
  },

  printDocument() {
    const previewEl = document.getElementById("gendoc_preview_content");
    if (!previewEl) return;

    const printWindow = window.open("", "_blank");
    printWindow.document.write(`
      <!DOCTYPE html>
      <html lang="fr">
        <head>
          <meta charset="utf-8">
          <title>${this.types[this.currentType].label} - Maquette fictive (non officielle)</title>
          <style>
            * { box-sizing: border-box; margin: 0; padding: 0; }
            body {
              font-family: "Arial", "Helvetica Neue", sans-serif;
              font-size: 13px;
              color: #000;
              background: #fff;
              padding: 40px 60px;
            }
            .attest-doc { max-width: 720px; margin: 0 auto; }
            .attest-header {
              display: flex;
              justify-content: space-between;
              align-items: center;
              margin-bottom: 10px;
            }
            .attest-demo-label {
              border: 1px solid #a33;
              color: #a33;
              font-size: 10px;
              font-weight: 700;
              letter-spacing: 0.5px;
              margin-bottom: 12px;
              padding: 6px;
              text-align: center;
            }
            .attest-type-label {
              font-size: 18px;
              font-weight: 800;
              text-transform: uppercase;
              letter-spacing: 1.5px;
              text-align: right;
            }
            .attest-hr {
              border: none;
              border-top: 2.5px solid #1a5fa8;
              margin: 10px 0 18px;
            }
            .attest-date-line { font-size: 12.5px; margin-bottom: 2px; margin-top: 4px; }
            .attest-ref-line  { font-size: 11px; color: #555; margin-bottom: 24px; }
            .attest-body { font-size: 13px; line-height: 1.9; text-align: justify; margin-bottom: 20px; }
            .attest-body p { margin: 0 0 14px; }
            .attest-body strong { font-weight: 700; }
            .attest-closing { font-style: italic; font-size: 12.5px; color: #333; margin-bottom: 28px; line-height: 1.7; }
            .attest-sign-block { display: flex; flex-direction: column; align-items: flex-end; }
            .attest-sign-name  { font-size: 13px; font-weight: 700; margin-bottom: 1px; }
            .attest-sign-title { font-size: 11.5px; color: #444; font-style: italic; margin-bottom: 6px; }
            .attest-footer {
              display: flex;
              justify-content: space-between;
              margin-top: 28px;
              padding-top: 10px;
              border-top: 1px solid #ddd;
              font-size: 10.5px;
              color: #888;
            }
          </style>
        </head>
        <body>
          ${previewEl.innerHTML}
          <script>window.onload = function() { window.print(); }<\/script>
        </body>
      </html>
    `);
    printWindow.document.close();
  },

  downloadDocument() {
    const text = this.lastRawText || "";
    if (!text) return;
    const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement("a");
    a.href     = url;
    a.download = `${this.currentType}_DEMO_${Date.now()}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  },

  /* ------------------------------------------------------------------ */
  /* Utilitaires                                                           */
  /* ------------------------------------------------------------------ */
  escapeHtml(str) {
    if (!str) return "";
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
  }
};
