/**
 * SMART HRM - Espace IA Autonome
 * Module 2 : OCR de documents RH (CIN, Passeport, Contrat de travail)
 */

const OcrModule = {
  currentType: "cin",
  currentFile: null,
  isExtracting: false,
  extractedData: null,

  // Définition exacte des schémas réels de l'API FastAPI (app/schemas/shared.py)
  docDefinitions: {
    cin: {
      label: "CIN",
      subtitle: "Carte nationale d’identité",
      badge: "Identité",
      expectedFormat: "Image (JPG, PNG) ou PDF",
      fields: [
        { id: "nom", label: "Nom de famille (اللقب)", placeholder: "Ex: Ben Salem" },
        { id: "prenom", label: "Prénom (الاسم)", placeholder: "Ex: Mohamed" },
        { id: "numero_cin", label: "Numéro CIN (8 chiffres)", placeholder: "Exemple fictif" },
        { id: "date_naissance", label: "Date de naissance (JJ/MM/AAAA)", placeholder: "Ex: 14/05/1992" },
        { id: "sexe", label: "Sexe (M / F)", placeholder: "Ex: M" },
        { id: "nationalite", label: "Nationalité", placeholder: "Ex: Tunisienne" },
        { id: "raw_confidence_score", label: "Score de confiance IA", placeholder: "Ex: 0.95", readonly: true }
      ]
    },
    passport: {
      label: "Passeport",
      subtitle: "Identité et voyage",
      badge: "Passeport / MRZ",
      expectedFormat: "Image (JPG, PNG) ou PDF",
      fields: [
        { id: "nom", label: "Nom (Surname Latin)", placeholder: "Ex: TRABELSI" },
        { id: "prenom", label: "Prénom (Given names)", placeholder: "Ex: AMINE" },
        { id: "numero_passeport", label: "Numéro de passeport", placeholder: "Ex: B1234567" },
        { id: "nationalite", label: "Nationalité", placeholder: "Ex: Tunisienne" },
        { id: "date_naissance", label: "Date de naissance", placeholder: "Ex: 22/08/1988" },
        { id: "date_expiration", label: "Date d’expiration", placeholder: "Ex: 10/11/2028" },
        { id: "raw_confidence_score", label: "Score de confiance IA", placeholder: "Ex: 0.92", readonly: true }
      ]
    },
    contract: {
      label: "Contrat de travail",
      subtitle: "Dossier administratif",
      badge: "Contrat RH",
      expectedFormat: "Document PDF ou Image",
      fields: [
        { id: "nom_employe", label: "Nom de l’employé", placeholder: "Ex: Bouazizi" },
        { id: "prenom_employe", label: "Prénom de l’employé", placeholder: "Ex: Yassine" },
        { id: "entreprise", label: "Entreprise / Employeur", placeholder: "Organisation de démonstration" },
        { id: "poste", label: "Poste occupé", placeholder: "Ex: Ingénieur Full Stack" },
        { id: "type_contrat", label: "Type de contrat", placeholder: "Ex: CDI, CDD, SIVP" },
        { id: "salaire", label: "Salaire mensuel brut (TND)", placeholder: "Ex: 2400.0" },
        { id: "date_debut", label: "Date de début", placeholder: "Ex: 01/02/2024" },
        { id: "date_fin", label: "Date de fin (si CDD/Stage)", placeholder: "Laisser vide si CDI" },
        { id: "raw_confidence_score", label: "Score de confiance IA", placeholder: "Ex: 0.90", readonly: true }
      ]
    }
  },

  init() {
    this.renderTypeButtons();
    this.renderFields();
    this.bindEvents();
  },

  renderTypeButtons() {
    const typesContainer = document.getElementById("types");
    if (!typesContainer) return;

    typesContainer.innerHTML = Object.entries(this.docDefinitions)
      .map(([key, def]) => `
        <button type="button" data-type="${key}" class="${key === this.currentType ? 'on' : ''}">
          <b>${def.label}</b>
          <small>${def.subtitle}</small>
        </button>
      `)
      .join("");

    typesContainer.querySelectorAll("button").forEach(btn => {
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
    document.querySelectorAll("#types button").forEach(b => {
      b.classList.toggle("on", b.dataset.type === typeKey);
    });

    const sh = document.getElementById("sh");
    if (sh) sh.textContent = this.docDefinitions[typeKey].label;

    this.renderFields();
    this.updateStep(1);
    this.resetBadge();
  },

  renderFields(data = null) {
    const container = document.getElementById("fields");
    if (!container) return;

    const def = this.docDefinitions[this.currentType];
    container.innerHTML = def.fields.map(f => {
      let val = "";
      if (data && data[f.id] !== undefined && data[f.id] !== null) {
        val = data[f.id];
      }
      return `
        <div>
          <label for="fld_${f.id}">${f.label}</label>
          <input
            type="text"
            id="fld_${f.id}"
            name="${f.id}"
            value="${this.escapeHtml(String(val))}"
            placeholder="${f.placeholder}"
            ${f.readonly ? 'readonly style="background:#f8fafc;color:#64748b;"' : ''}
          >
        </div>
      `;
    }).join("");

    // Écouteur pour notifier les modifications manuelles
    container.querySelectorAll("input:not([readonly])").forEach(inp => {
      inp.oninput = () => {
        this.resetBadge();
      };
    });
  },

  bindEvents() {
    const fileInput = document.getElementById("f");
    const browseBtn = document.getElementById("br");
    const replaceBtn = document.getElementById("rp");
    const dropZone = document.getElementById("drop_zone");
    const verifyBtn = document.getElementById("ver");
    const extractBtn = document.getElementById("extract_btn");

    if (browseBtn && fileInput) browseBtn.onclick = () => fileInput.click();
    if (replaceBtn && fileInput) replaceBtn.onclick = () => fileInput.click();

    if (dropZone && fileInput) {
      dropZone.onclick = (e) => {
        if (e.target !== browseBtn) fileInput.click();
      };

      dropZone.ondragover = (e) => {
        e.preventDefault();
        dropZone.classList.add("dragover");
      };

      dropZone.ondragleave = () => {
        dropZone.classList.remove("dragover");
      };

      dropZone.ondrop = (e) => {
        e.preventDefault();
        dropZone.classList.remove("dragover");
        if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
          this.handleFileSelect(e.dataTransfer.files[0]);
        }
      };
    }

    if (fileInput) {
      fileInput.onchange = (e) => {
        if (e.target.files && e.target.files.length > 0) {
          this.handleFileSelect(e.target.files[0]);
        }
      };
    }

    if (extractBtn) {
      extractBtn.onclick = () => this.extractDocument();
    }

    if (verifyBtn) {
      verifyBtn.onclick = () => this.validateAndConfirm();
    }
  },

  handleFileSelect(file) {
    if (!file) return;

    const allowedExtensions = ["jpg", "jpeg", "png", "pdf"];
    const ext = file.name.split(".").pop().toLowerCase();
    if (!allowedExtensions.includes(ext)) {
      alert("Format de fichier non pris en charge. Veuillez fournir une image (JPG, PNG) ou un PDF.");
      return;
    }

    this.currentFile = file;

    // Mise à jour de l'affichage du fichier sélectionné
    const fileInfo = document.getElementById("fi");
    const fileName = document.getElementById("fn");
    if (fileInfo && fileName) {
      const sizeKb = Math.round(file.size / 1024);
      fileName.textContent = `${file.name} (${sizeKb} Ko)`;
      fileInfo.classList.add("on");
    }

    // Mise à jour de l'aperçu
    this.renderPreview(file);
    this.updateStep(2);
    this.resetBadge();

    // Activation du bouton d'extraction
    const extractBtn = document.getElementById("extract_btn");
    if (extractBtn) {
      extractBtn.disabled = false;
      extractBtn.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  },

  renderPreview(file) {
    const previewContainer = document.getElementById("paper_preview");
    if (!previewContainer) return;

    if (file.type.startsWith("image/")) {
      const reader = new FileReader();
      reader.onload = (e) => {
        previewContainer.innerHTML = `
          <img src="${e.target.result}" alt="Aperçu du document" class="doc-real-preview" />
        `;
      };
      reader.readAsDataURL(file);
    } else if (file.type === "application/pdf") {
      previewContainer.innerHTML = `
        <div class="sheet" style="justify-content:center;align-items:center;text-align:center;">
          <div style="font-size:36px;color:#ef4444;">📄</div>
          <b style="font-size:13px;color:#1e293b;margin-top:8px;">${this.escapeHtml(file.name)}</b>
          <span class="hint" style="margin-top:4px;">Document PDF (${Math.round(file.size / 1024)} Ko)</span>
          <span class="badge-risk LOW" style="margin-top:10px;">Prêt pour extraction</span>
        </div>
      `;
    }
  },

  async extractDocument() {
    if (!this.currentFile) {
      alert("Veuillez d'abord sélectionner un fichier à analyser.");
      return;
    }

    const extractBtn = document.getElementById("extract_btn");
    const badge = document.getElementById("bd");
    const vm = document.getElementById("vm");

    this.isExtracting = true;
    if (extractBtn) {
      extractBtn.disabled = true;
      extractBtn.innerHTML = '<span class="spinner"></span> Extraction en cours (modèle VLM)…';
    }

    if (badge) {
      badge.textContent = "Extraction en cours…";
      badge.className = "bd";
    }
    if (vm) vm.textContent = "Le modèle de vision analyse le document. Cela peut prendre 15 à 30 secondes.";

    try {
      const result = await API.uploadOcrDocument(this.currentFile, this.currentType);

      this.extractedData = result.extracted_fields || {};
      this.renderFields(this.extractedData);
      this.updateStep(3);

      if (badge) {
        if (result.requires_human_review) {
          badge.textContent = "Attention requise";
          badge.className = "bd err";
        } else {
          badge.textContent = "À vérifier";
          badge.className = "bd";
        }
      }

      if (vm) {
        vm.style.color = "#047857";
        vm.innerHTML = `✓ ${result.final_output || "Extraction terminée avec succès."} <strong>Veuillez vérifier et corriger les champs ci-dessus si nécessaire.</strong>`;
      }
    } catch (err) {
      if (badge) {
        badge.textContent = "Échec extraction";
        badge.className = "bd err";
      }
      if (vm) {
        vm.style.color = "#dc2626";
        vm.textContent = `⚠️ Erreur : ${err.message}`;
      }
    } finally {
      this.isExtracting = false;
      if (extractBtn) {
        extractBtn.disabled = false;
        extractBtn.innerHTML = "Relancer l'extraction OCR";
      }
    }
  },

  validateAndConfirm() {
    const inputs = document.querySelectorAll("#fields input");
    const currentValues = {};
    inputs.forEach(i => {
      currentValues[i.name] = i.value;
    });

    const badge = document.getElementById("bd");
    const vm = document.getElementById("vm");

    if (badge) {
      badge.textContent = "Vérifié et validé";
      badge.className = "bd ok";
    }

    if (vm) {
      vm.style.color = "#047857";
      vm.innerHTML = `
        ✓ <strong>Données vérifiées par l'administrateur RH.</strong>
        <div style="margin-top:6px;display:flex;gap:8px;">
          <button type="button" class="btn sm o" id="copy_json_btn">Copier JSON</button>
          <button type="button" class="btn sm o" id="download_json_btn">Télécharger fiche</button>
        </div>
      `;

      // Bouton Copier JSON
      const copyBtn = document.getElementById("copy_json_btn");
      if (copyBtn) {
        copyBtn.onclick = () => {
          navigator.clipboard.writeText(JSON.stringify(currentValues, null, 2))
            .then(() => alert("Données copiées dans le presse-papiers."))
            .catch(() => alert("Impossible de copier dans le presse-papiers."));
        };
      }

      // Bouton Télécharger fiche
      const dlBtn = document.getElementById("download_json_btn");
      if (dlBtn) {
        dlBtn.onclick = () => {
          const blob = new Blob([JSON.stringify(currentValues, null, 2)], { type: "application/json" });
          const url = URL.createObjectURL(blob);
          const a = document.createElement("a");
          a.href = url;
          a.download = `fiche_${this.currentType}_${Date.now()}.json`;
          a.click();
          URL.revokeObjectURL(url);
        };
      }
    }
  },

  resetBadge() {
    const badge = document.getElementById("bd");
    const vm = document.getElementById("vm");
    if (badge && badge.textContent !== "Extraction en cours…") {
      badge.textContent = "À vérifier";
      badge.className = "bd";
    }
    if (vm && !this.isExtracting) {
      vm.textContent = "";
    }
  },

  updateStep(stepNumber) {
    const steps = document.querySelectorAll(".steps .st");
    steps.forEach((st, idx) => {
      st.classList.remove("active", "done");
      if (idx + 1 < stepNumber) {
        st.classList.add("done");
      } else if (idx + 1 === stepNumber) {
        st.classList.add("active");
      }
    });
  },

  escapeHtml(str) {
    if (!str) return "";
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
  }
};
