/**
 * SMART HRM - Espace IA Autonome
 * Module 1 : Assistant RH (Chatbot RAG)
 */

const ChatModule = {
  chatEl: null,
  inputEl: null,
  sendBtn: null,
  sugEl: null,
  history: [],
  isWaiting: false,

  // Suggestions de démonstration pour les questions RH courantes
  suggestions: [
    "Comment consulter mon solde de congés ?",
    "Quelles sont les règles de préavis et de période d'essai ?",
    "Quels sont les horaires de travail et la politique de télétravail ?",
    "Où consulter les informations sur le matériel attribué ?"
  ],

  init() {
    this.chatEl = document.getElementById("chat");
    this.inputEl = document.getElementById("q");
    this.sendBtn = document.getElementById("send");
    this.sugEl = document.getElementById("sug");

    if (!this.chatEl || !this.inputEl || !this.sendBtn) return;

    this.renderSuggestions();
    this.bindEvents();
    this.loadHistory();
  },

  renderSuggestions() {
    if (!this.sugEl) return;
    this.sugEl.innerHTML = this.suggestions
      .map(q => `<button type="button" class="sug-btn">${this.escapeHtml(q)}</button>`)
      .join("");

    this.sugEl.querySelectorAll(".sug-btn").forEach(btn => {
      btn.onclick = () => {
        if (this.isWaiting) return;
        this.ask(btn.textContent);
      };
    });
  },

  bindEvents() {
    this.sendBtn.onclick = () => {
      if (this.isWaiting) return;
      this.ask(this.inputEl.value);
    };

    this.inputEl.onkeydown = (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        if (this.isWaiting) return;
        this.ask(this.inputEl.value);
      }
    };

    // Auto-ajustement de la hauteur du champ de saisie
    this.inputEl.oninput = () => {
      this.inputEl.style.height = "48px";
      this.inputEl.style.height = Math.min(this.inputEl.scrollHeight, 120) + "px";
    };
  },

  loadHistory() {
    try {
      const stored = sessionStorage.getItem("SMART_HRM_CHAT_HISTORY");
      if (stored) {
        this.history = JSON.parse(stored);
        if (this.history.length > 0) {
          this.chatEl.innerHTML = "";
          this.history.forEach(item => {
            this.appendMessage(item.text, item.sender, item.sources, false);
          });
          this.scrollToBottom();
          return;
        }
      }
    } catch (_) {}

    // Message d'accueil par défaut si aucun historique
    if (this.chatEl.children.length === 0) {
      this.appendMessage(
        "Bonjour, je suis l'assistant RH de démonstration SMART HRM. Les exemples affichés sont fictifs et ne décrivent aucune organisation réelle. Posez votre question ou sélectionnez une suggestion ci-dessous.",
        "a",
        null,
        false
      );
    }
  },

  saveHistory() {
    try {
      sessionStorage.setItem("SMART_HRM_CHAT_HISTORY", JSON.stringify(this.history));
    } catch (_) {}
  },

  appendMessage(text, sender = "u", sources = null, save = true) {
    const msgDiv = document.createElement("div");
    msgDiv.className = `msg ${sender}`;

    const isBot = sender === "a";
    const avatar = isBot
      ? '<div class="av">RH</div>'
      : '<div class="av user">Moi</div>';

    let sourcesHtml = "";
    if (sources && Array.isArray(sources) && sources.length > 0) {
      sourcesHtml = `
        <div class="src">
          <strong>Sources :</strong>
          ${sources.map(s => `<span>${this.escapeHtml(s)}</span>`).join("")}
        </div>
      `;
    }

    msgDiv.innerHTML = `
      ${avatar}
      <div class="bub">
        <div class="text">${this.formatMarkdown(text)}</div>
        ${sourcesHtml}
      </div>
    `;

    this.chatEl.appendChild(msgDiv);
    this.scrollToBottom();

    if (save) {
      this.history.push({ text, sender, sources });
      this.saveHistory();
    }
  },

  showTypingIndicator() {
    const typingDiv = document.createElement("div");
    typingDiv.className = "msg a typing-msg";
    typingDiv.innerHTML = `
      <div class="av">RH</div>
      <div class="bub">
        <div class="typing-indicator">
          <div class="typing-dot"></div>
          <div class="typing-dot"></div>
          <div class="typing-dot"></div>
        </div>
      </div>
    `;
    this.chatEl.appendChild(typingDiv);
    this.scrollToBottom();
  },

  removeTypingIndicator() {
    const typing = this.chatEl.querySelector(".typing-msg");
    if (typing) typing.remove();
  },

  scrollToBottom() {
    this.chatEl.scrollTop = this.chatEl.scrollHeight;
  },

  async ask(question) {
    const cleanQ = (question || "").trim();
    if (!cleanQ) return;

    this.isWaiting = true;
    this.inputEl.value = "";
    this.inputEl.style.height = "48px";
    this.sendBtn.disabled = true;

    // Affichage de la question utilisateur
    this.appendMessage(cleanQ, "u");

    // Affichage de l'indicateur de réflexion
    this.showTypingIndicator();

    try {
      const response = await API.askChatbot(cleanQ);
      this.removeTypingIndicator();

      if (response && response.final_output) {
        this.appendMessage(response.final_output, "a", response.sources || []);
      } else {
        this.appendMessage(
          "Je n'ai pas pu obtenir de réponse exploitable du service RH. Veuillez reformuler votre question.",
          "a"
        );
      }
    } catch (err) {
      this.removeTypingIndicator();
      this.appendMessage(
        `⚠️ Impossible de contacter l'assistant RH : ${err.message}. Vérifiez que le microservice IA est bien démarré sur ${CONFIG.API_BASE_URL}.`,
        "a"
      );
    } finally {
      this.isWaiting = false;
      this.sendBtn.disabled = false;
      this.inputEl.focus();
    }
  },

  clearHistory() {
    this.history = [];
    sessionStorage.removeItem("SMART_HRM_CHAT_HISTORY");
    this.chatEl.innerHTML = "";
    this.appendMessage(
      "Historique effacé. Je reste à votre écoute pour toute nouvelle question relative aux ressources humaines.",
      "a",
      null,
      false
    );
  },

  formatMarkdown(text) {
    if (!text) return "";
    // Formatage basique sécurisé : gras, listes à puces et sauts de ligne
    let safe = this.escapeHtml(text);
    safe = safe.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
    safe = safe.replace(/\*(.*?)\*/g, "<em>$1</em>");
    safe = safe.replace(/\n/g, "<br>");
    return safe;
  },

  escapeHtml(str) {
    if (!str) return "";
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
  }
};
